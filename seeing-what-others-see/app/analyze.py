#!/usr/bin/env python3
"""
Analysis for the "Seeing Shapes in Noise" experiment (PSY 3200 final project).

Usage (Windows: py -3.12 analyze.py data):
    python3 analyze.py data                 # every *_trials.csv / *_questions.csv in data/
    python3 analyze.py data --out analysis  # where results and figures go (default: analysis/)
    python3 analyze.py data --include-test  # also keep files whose participant code starts with AUTO_, SIM or TEST

Unit of analysis = the PARTICIPANT (not the trial), like the class analysis.
Measure = % yes (rating 3 or 4) before the message minus after it, in percentage points.

Conditions (claimed object only, unless noted):
  message : the no-object image that got the message ("88% of previous participants saw a cat")
  control : other no-object images in the same block (no message)
  signal  : two-tone photos that really contain the claimed object (hits)
  message_unclaimed : the message image, but asked about an object NOT in the message (needs --probe in the page)

Planned tests (Bonferroni across the 4 primary tests: alpha = .05/4 = .0125):
  H1  message change > control change             (paired t; Wilcoxon as a backup)
  H2  message change for the claimed object > message change for an unclaimed object   (paired t)
  H3  criterion shift for message images > criterion shift for control images           (signal detection, paired t)
  H4  dose-response: the bigger the percentage in the message, the bigger the rise in yes answers on the
      message image (each person's slope across blocks, tested against 0; control images as comparison)
Supplementary (not corrected, descriptive): confidence, reaction time, click consistency, belief check.

Requires: numpy pandas scipy matplotlib
"""
import argparse
import glob
import os
import sys
from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats
from scipy.stats import norm

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ALPHA_PRIMARY = 0.05 / 4
C = {"message": "#257de0", "control": "#f47230", "signal": "#00b894"}
INK, INK2 = "#191919", "#666666"


# ------------------------------------------------------------------ loading
def load(folder, include_test):
    tf = sorted(glob.glob(os.path.join(folder, "*_trials.csv")))
    if not tf:
        sys.exit(f"No *_trials.csv files in {folder}")
    trials = pd.concat([pd.read_csv(f) for f in tf], ignore_index=True)
    qf = sorted(glob.glob(os.path.join(folder, "*_questions.csv")))
    q = pd.concat([pd.read_csv(f) for f in qf], ignore_index=True) if qf else pd.DataFrame(columns=["participant_id"])
    if not include_test:
        keep = ~trials.participant_id.astype(str).str.match(r"^(AUTO_|SIM|TEST)")
        trials = trials[keep]
        q = q[~q.participant_id.astype(str).str.match(r"^(AUTO_|SIM|TEST)")]
    if "data_use" in q:
        removed = set(q.loc[q.data_use == "remove", "participant_id"])
        trials = trials[~trials.participant_id.isin(removed)]
        q = q[~q.participant_id.isin(removed)]
    trials = trials.drop_duplicates(subset=["participant_id", "block", "trial_type", "trial_number"])
    full = trials[trials.trial_type.isin(["pre", "post"])].copy()
    full["response"] = pd.to_numeric(full.response)
    full["yes"] = (full.response >= 3).astype(int)
    full["cond"] = np.where((full.condition == "message") & (full.probe == "unclaimed"), "message_unclaimed", full.condition)
    return full, q


def zlog(k, n):
    """z of a rate with the log-linear correction (add 0.5 to hits, 1 to trials)."""
    return norm.ppf((k + 0.5) / (n + 1))


# ------------------------------------------------------------------ per-participant numbers
def participant_table(d):
    rows = []
    for pid, g in d.groupby("participant_id"):
        r = {"participant_id": pid}
        for cond in ["message", "control", "signal", "message_unclaimed"]:
            for ph in ["pre", "post"]:
                s = g[(g.cond == cond) & (g.trial_type == ph)]
                r[f"{cond}_{ph}_n"] = len(s)
                r[f"{cond}_{ph}_yes"] = s.yes.sum()
                r[f"{cond}_{ph}_pct"] = 100 * s.yes.mean() if len(s) else np.nan
                r[f"{cond}_{ph}_rating"] = s.response.mean() if len(s) else np.nan
                r[f"{cond}_{ph}_rt"] = s.reaction_time_ms.median() if len(s) else np.nan
            r[f"{cond}_delta"] = r[f"{cond}_post_pct"] - r[f"{cond}_pre_pct"]
            r[f"{cond}_delta_rating"] = r[f"{cond}_post_rating"] - r[f"{cond}_pre_rating"]
            r[f"{cond}_delta_rt"] = r[f"{cond}_post_rt"] - r[f"{cond}_pre_rt"]
        for ph in ["pre", "post"]:      # signal detection: hits from signal, false alarms from no-object images
            zh = zlog(r[f"signal_{ph}_yes"], r[f"signal_{ph}_n"])
            for cond in ["message", "control"]:
                zf = zlog(r[f"{cond}_{ph}_yes"], r[f"{cond}_{ph}_n"])
                r[f"dprime_{cond}_{ph}"] = zh - zf
                r[f"c_{cond}_{ph}"] = -0.5 * (zh + zf)
        for cond in ["message", "control"]:
            r[f"c_{cond}_delta"] = r[f"c_{cond}_post"] - r[f"c_{cond}_pre"]
            r[f"dprime_{cond}_delta"] = r[f"dprime_{cond}_post"] - r[f"dprime_{cond}_pre"]
        rows.append(r)
    return pd.DataFrame(rows)


def block_table(d):
    """One row per participant x block: change in % yes (after minus before) for message and control images, and the percent shown."""
    rows = []
    for (pid, blk), g in d.groupby(["participant_id", "block"]):
        r = {"participant_id": pid, "block": blk, "percent": g.claimed_percent.iloc[0], "object": g.claimed_object.iloc[0]}
        for cond in ["message", "control"]:
            pre = g[(g.cond == cond) & (g.trial_type == "pre")].yes.mean()
            post = g[(g.cond == cond) & (g.trial_type == "post")].yes.mean()
            r[f"{cond}_delta"] = 100 * (post - pre)
        rows.append(r)
    return pd.DataFrame(rows)


def dose_slopes(B):
    """Per participant: slope of the change in % yes on message percent (percentage points per +10 points of message percent)."""
    out = []
    for pid, g in B.groupby("participant_id"):
        if g.percent.nunique() < 3:
            continue
        x = g.percent.to_numpy(float) / 10
        out.append({"participant_id": pid,
                    "slope_message": np.polyfit(x, g.message_delta.to_numpy(float), 1)[0],
                    "slope_control": np.polyfit(x, g.control_delta.to_numpy(float), 1)[0]})
    return pd.DataFrame(out)


def image_table(d):
    """One row per no-object image: its fixed stat, how many people saw it with the message, and the change in % yes
    (after minus before) when it carried the message vs when it was only a control image for other people."""
    rows = []
    D = d[d.cond.isin(["message", "control"])]
    for img, g in D.groupby("image_id"):
        r = {"image_id": img}
        st = g.stat_shown.dropna() if "stat_shown" in g else pd.Series(dtype=float)
        r["stat_percent"] = st.iloc[0] if len(st) else np.nan
        for cond in ["message", "control"]:
            c = g[g.cond == cond]
            per = []
            for pid, x in c.groupby("participant_id"):
                pre, post = x[x.trial_type == "pre"].yes, x[x.trial_type == "post"].yes
                if len(pre) and len(post):
                    per.append(100 * (post.mean() - pre.mean()))
            r[f"{cond}_n"] = len(per)
            r[f"{cond}_delta"] = float(np.mean(per)) if per else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def click_consistency(d):
    """Mean pairwise distance between clicks on repeated 'yes' trials of the same image (post phase). Small = same spot."""
    if "click_x" not in d or d.click_x.isna().all():
        return None
    rows = []
    for (pid, blk, img, cond), g in d[(d.trial_type == "post") & d.click_x.notna() & (d.cond.isin(["message", "control"]))].groupby(
            ["participant_id", "block", "image_id", "cond"]):
        pts = g[["click_x", "click_y"]].to_numpy(dtype=float)
        if len(pts) >= 2:
            dist = [np.hypot(*(a - b)) for a, b in combinations(pts, 2)]
            rows.append({"participant_id": pid, "cond": cond, "dist": np.mean(dist)})
    if not rows:
        return None
    t = pd.DataFrame(rows).groupby(["participant_id", "cond"]).dist.mean().unstack()
    return t.dropna()


# ------------------------------------------------------------------ tests
def paired(a, b):
    ok = ~(np.isnan(a) | np.isnan(b))
    a, b = np.asarray(a)[ok], np.asarray(b)[ok]
    n = len(a)
    if n < 3:
        return dict(n=n, mean_a=np.nan, mean_b=np.nan, diff=np.nan, t=np.nan, df=np.nan, p=np.nan, dz=np.nan, p_wilcoxon=np.nan)
    diff = a - b
    t, p = stats.ttest_1samp(diff, 0)
    try:
        pw = stats.wilcoxon(diff).pvalue if np.any(diff != 0) else 1.0
    except ValueError:
        pw = np.nan
    return dict(n=n, mean_a=a.mean(), mean_b=b.mean(), diff=diff.mean(), t=t, df=n - 1, p=p,
                dz=diff.mean() / diff.std(ddof=1) if diff.std(ddof=1) > 0 else np.nan, p_wilcoxon=pw)


def one_sample(a):
    a = np.asarray(a, dtype=float)
    a = a[~np.isnan(a)]
    n = len(a)
    if n < 3:
        return dict(n=n, mean=np.nan, t=np.nan, df=np.nan, p=np.nan, dz=np.nan)
    t, p = stats.ttest_1samp(a, 0)
    return dict(n=n, mean=a.mean(), t=t, df=n - 1, p=p, dz=a.mean() / a.std(ddof=1) if a.std(ddof=1) > 0 else np.nan)


def fmt_p(p):
    return "n/a" if np.isnan(p) else ("p < .001" if p < .001 else f"p = {p:.3f}".replace("0.", "."))


def line(name, r, unit="pp", primary=False):
    star = ""
    if primary and not np.isnan(r["p"]):
        star = "  [significant after Bonferroni]" if r["p"] < ALPHA_PRIMARY else "  [not significant after Bonferroni]"
    if "diff" in r:
        return (f"- **{name}**: {r['mean_a']:.2f} vs {r['mean_b']:.2f} (difference {r['diff']:+.2f} {unit}), "
                f"t({r['df']:.0f}) = {r['t']:.2f}, {fmt_p(r['p'])}, dz = {r['dz']:.2f}, Wilcoxon {fmt_p(r['p_wilcoxon'])}, n = {r['n']}{star}")
    return (f"- **{name}**: mean {r['mean']:+.2f} {unit}, t({r['df']:.0f}) = {r['t']:.2f}, {fmt_p(r['p'])}, dz = {r['dz']:.2f}, n = {r['n']}{star}")


# ------------------------------------------------------------------ figures
def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=INK2, labelsize=10)
    ax.grid(axis="y", color="#eeeeee", linewidth=1)
    ax.set_axisbelow(True)


def ci95(x):
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    return stats.t.ppf(.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 2 else 0


def fig_rates(P, out):
    fig, ax = plt.subplots(figsize=(6.2, 4.4), dpi=200)
    style(ax)
    marks = {"message": "o", "control": "s", "signal": "^"}
    names = {"message": "Message image", "control": "Control images", "signal": "Real-object images"}
    for cond in ["control", "message", "signal"]:
        pre, post = P[f"{cond}_pre_pct"], P[f"{cond}_post_pct"]
        if cond == "message":
            for a, b in zip(pre, post):
                ax.plot([0, 1], [a, b], color=C[cond], alpha=.12, lw=1)
        m = [pre.mean(), post.mean()]
        e = [ci95(pre), ci95(post)]
        ax.errorbar([0, 1], m, yerr=e, color=C[cond], marker=marks[cond], ms=8, lw=2.2, capsize=3, mec="white", mew=1.5, zorder=3)
        ax.text(1.04, m[1], f"{names[cond]}\n{m[1]:.0f}%", color=INK, va="center", fontsize=9.5)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Before message", "After message"], fontsize=10.5, color=INK)
    ax.set_xlim(-0.15, 1.75)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Trials answered yes (%)", color=INK2, fontsize=10.5)
    ax.set_title("Did the message change what people reported seeing?", loc="left", fontsize=12, color=INK, pad=12)
    fig.text(0.01, 0.005, f"Mean and 95% CI across participants (n = {len(P)}). Faint lines: each participant, message image.", fontsize=7.8, color=INK2)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(out)
    plt.close(fig)


def fig_dose(B, out):
    fig, ax = plt.subplots(figsize=(6.2, 4.4), dpi=200)
    style(ax)
    B = B.copy()
    B["bin"] = pd.cut(B.percent, [0, 27, 52, 77, 100], labels=[15, 40, 65, 90])
    for cond, mk in [("control", "s"), ("message", "o")]:
        per = B.groupby(["participant_id", "bin"], observed=True)[f"{cond}_delta"].mean().unstack()
        xs = [int(c) for c in per.columns]
        m = per.mean().to_numpy()
        e = [ci95(per[c]) for c in per.columns]
        ax.errorbar(xs, m, yerr=e, color=C[cond], marker=mk, ms=8, lw=2.2, capsize=3, mec="white", mew=1.5)
        ax.text(xs[-1] + 3, m[-1], "Message image" if cond == "message" else "Control images", color=INK, va="center", fontsize=9.5)
    ax.axhline(0, color="#bbbbbb", lw=1)
    ax.set_xticks([15, 40, 65, 90])
    ax.set_xticklabels(["about 15%", "about 40%", "about 65%", "about 90%"], color=INK, fontsize=10)
    ax.set_xlim(5, 128)
    ax.set_xlabel("Percent of previous participants said to have seen the object", color=INK2, fontsize=10)
    ax.set_ylabel("Change in yes answers (percentage points)", color=INK2, fontsize=10)
    ax.set_title("Does a stronger message change answers more?", loc="left", fontsize=12, color=INK, pad=12)
    fig.text(0.01, 0.005, f"Mean and 95% CI across participants (n = {B.participant_id.nunique()}).", fontsize=7.8, color=INK2)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(out)
    plt.close(fig)


def fig_sdt(P, out):
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 4.1), dpi=200)
    for ax, key, title, ylab in [(axes[0], "dprime", "Sensitivity (d')", "d'"), (axes[1], "c", "Criterion (c)", "c  (higher = more reluctant to say yes)")]:
        style(ax)
        for cond, mk in [("control", "s"), ("message", "o")]:
            pre, post = P[f"{key}_{cond}_pre"], P[f"{key}_{cond}_post"]
            ax.errorbar([0, 1], [pre.mean(), post.mean()], yerr=[ci95(pre), ci95(post)], color=C[cond], marker=mk, ms=8, lw=2.2,
                        capsize=3, mec="white", mew=1.5)
            ax.text(1.06, post.mean(), "Message" if cond == "message" else "Control", color=INK, va="center", fontsize=9.5)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["Before", "After"], color=INK)
        ax.set_xlim(-0.2, 1.7)
        ax.set_title(title, loc="left", fontsize=11.5, color=INK)
        ax.set_ylabel(ylab, color=INK2, fontsize=9.5)
    fig.text(0.01, 0.005, "Hits from real-object images; false alarms from message or control images. Mean and 95% CI.", fontsize=7.8, color=INK2)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(out)
    plt.close(fig)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--out", default="analysis")
    ap.add_argument("--include-test", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    d, q = load(a.folder, a.include_test)
    if d.empty:
        sys.exit("No real participants found in " + a.folder + ". Rows whose participant code starts with TEST, AUTO_ or SIM, "
                 "and people who chose to remove their data, are left out on purpose. Add exported real sessions "
                 "(all_trials.csv and all_questions.csv) and run again, or add --include-test to look at test rows.")
    P = participant_table(d)
    P.to_csv(os.path.join(a.out, "participant_summary.csv"), index=False)
    L = []
    L.append(f"# Results\n\nParticipants analysed: **{len(P)}**. Each participant contributes one number per condition (unit of analysis = participant).\n")

    # data checks
    L.append("## Data checks\n")
    per = d.groupby(["participant_id", "block"]).size().groupby("participant_id").size()
    L.append(f"- Blocks per participant: {int(per.min())} to {int(per.max())}.")
    L.append(f"- Median reaction time {d.reaction_time_ms.median():.0f} ms; {int((d.reaction_time_ms < 200).sum())} trials faster than 200 ms (kept, but check).")
    base = P.message_pre_pct.mean()
    L.append(f"- Baseline yes rate on no-object images before any message: message image {P.message_pre_pct.mean():.1f}%, control {P.control_pre_pct.mean():.1f}%. "
             "If this is near 0% or 100% there is no room for a change (floor/ceiling).")
    L.append(f"- Hit rate on real-object images (before message): {P.signal_pre_pct.mean():.1f}%.\n")

    # primary
    L.append(f"## Primary tests (alpha = .05 / 4 = {ALPHA_PRIMARY:.4f})\n")
    h1 = paired(P.message_delta.to_numpy(), P.control_delta.to_numpy())
    L.append("**H1. The message increases yes answers on the message image more than on control images.**")
    L.append(line("Change in % yes, message vs control", h1, primary=True))
    L.append(line("Message image change vs 0", one_sample(P.message_delta)))
    L.append(line("Control images change vs 0 (practice or general drift)", one_sample(P.control_delta)))
    L.append("")
    if P.message_unclaimed_pre_n.sum() > 0:
        h2 = paired(P.message_delta.to_numpy(), P.message_unclaimed_delta.to_numpy())
        L.append("**H2. The change is specific to the object named in the message.**")
        L.append(line("Change in % yes, claimed object vs unclaimed object (same image)", h2, primary=True))
        L.append("")
    else:
        L.append("**H2** was not tested: no unclaimed-object probe trials in these data (run the page with ?probe=2).\n")
    h3 = paired(P.c_message_delta.to_numpy(), P.c_control_delta.to_numpy())
    L.append("**H3. The message shifts the decision criterion for that image more than for control images.**")
    L.append(line("Change in criterion c, message vs control (negative = more willing to say yes)", h3, unit="c units", primary=True))
    L.append(line("Change in d' (message set)", one_sample(P.dprime_message_delta), unit="d'"))
    L.append(line("Change in d' (control set)", one_sample(P.dprime_control_delta), unit="d'"))
    L.append("")

    B = block_table(d)
    B.to_csv(os.path.join(a.out, "block_summary.csv"), index=False)
    SL = dose_slopes(B)
    L.append("**H4. Dose-response: a bigger percentage in the message gives a bigger rise in yes answers on the message image.**")
    if len(SL) >= 3:
        L.append(line("Slope of the message-image change per +10 points of message percent (vs 0)", one_sample(SL.slope_message), unit="pp per +10", primary=True))
        L.append(line("Slope for control images (should be near 0)", one_sample(SL.slope_control), unit="pp per +10"))
        L.append(line("Message slope vs control slope", paired(SL.slope_message.to_numpy(), SL.slope_control.to_numpy()), unit="pp per +10"))
        B["bin"] = pd.cut(B.percent, [0, 27, 52, 77, 100], labels=["low (about 15%)", "lower-mid (about 40%)", "upper-mid (about 65%)", "high (about 90%)"])
        tab = B.groupby("bin", observed=True)[["message_delta", "control_delta"]].mean().round(1)
        L.append("\nMean change in % yes by message level (percentage points):\n")
        L.append("| Message level | Message image | Control images |\n|---|---|---|")
        for k, r in tab.iterrows():
            L.append(f"| {k} | {r.message_delta:+.1f} | {r.control_delta:+.1f} |")
        L.append("")
    else:
        L.append("Not enough different message percentages per person to estimate a slope.\n")

    # supplementary
    L.append("## Supplementary (descriptive, no correction)\n")
    IM = image_table(d)
    IM.to_csv(os.path.join(a.out, "image_summary.csv"), index=False)
    IMm = IM[(IM.message_n >= 3) & IM.stat_percent.notna()]
    if len(IMm) >= 6:
        r, p = stats.spearmanr(IMm.stat_percent, IMm.message_delta)
        L.append(f"- **Image-level dose-response**: every no-object image has one fixed percentage that all participants see. Across {len(IMm)} images, Spearman rho between that percentage and the average rise in yes answers when the image carried the message = {r:.2f}, {fmt_p(p)}. (Images also differ in how much they look like an object, so this is descriptive.)")
        both = IMm[IMm.control_n >= 3]
        if len(both) >= 6:
            L.append(line("Same images: rise when the image carried the message vs when it was only a control image for others", paired(both.message_delta.to_numpy(), both.control_delta.to_numpy()), unit="pp"))
    L.append("")
    L.append(line("Mean rating 1-4, message vs control change", paired(P.message_delta_rating.to_numpy(), P.control_delta_rating.to_numpy()), unit="rating points"))
    L.append(line("Median RT change (ms), message vs control", paired(P.message_delta_rt.to_numpy(), P.control_delta_rt.to_numpy()), unit="ms"))
    cc = click_consistency(d)
    if cc is not None and len(cc) >= 3 and {"message", "control"} <= set(cc.columns):
        L.append(line("Click spread on repeated yes trials (smaller = same spot), message vs control",
                      paired(cc["message"].to_numpy(), cc["control"].to_numpy()), unit="image widths"))
    if len(q) and "believed" in q:
        Z = P.merge(q[["participant_id", "believed", "in_psy3200"]], on="participant_id", how="left")
        Z["gap"] = Z.message_delta - Z.control_delta
        Z = Z.dropna(subset=["believed"])
        if len(Z) >= 5:
            r, p = stats.spearmanr(Z.believed, Z.gap)
            L.append(f"- **Belief check**: Spearman rho between belief in the percentages (1-5) and the message effect (message change minus control change) = {r:.2f}, {fmt_p(p)}, n = {len(Z)}.")
            hi, lo = Z[Z.believed >= 4].gap, Z[Z.believed <= 2].gap
            L.append(f"  Believers (4-5): mean effect {hi.mean():+.1f} pp (n = {len(hi)}); doubters (1-2): {lo.mean():+.1f} pp (n = {len(lo)}).")
    L.append("")
    L.append("## How to read this\n")
    L.append("- A message effect on yes answers alone does **not** prove the percept changed: people may just say yes more (a response bias, conformity).")
    L.append("- Evidence that fits a changed percept: the rise is specific to the object named in the message (H2), confidence goes up, clicks land in the same place across repeats, and the effect does not depend on believing the message.")
    L.append("- Evidence that fits a response bias (conformity, or a general shift toward saying yes): the same rise for unclaimed objects, a rise on control images too, or an effect only in people who say they believed (or guessed) the manipulation.")
    L.append("- Signal detection note: when yes answers on the message image rise but hits on real-object images stay put, that image's d' falls and its criterion c drops. This pattern alone cannot separate 'I now see it' from 'I am more willing to say yes'; the tests above (H2, confidence, clicks, belief) are what speak to that.")
    L.append("- Dose-response note: a graded rise with message percent fits both accounts (a stronger prior, or more conformity). What separates them is H2 (specific to the named object), confidence, click locations and the belief check. A flat curve (same rise at 15% and 90%) points away from a message-strength effect. A drop below baseline at 15% shows the message can push in both directions.")
    L.append("- Practice effect: if control images also rise, part of the change is just repetition.")
    open(os.path.join(a.out, "results.md"), "w").write("\n".join(L) + "\n")

    fig_rates(P, os.path.join(a.out, "fig1_yes_rates.png"))
    fig_sdt(P, os.path.join(a.out, "fig2_sdt.png"))
    if len(SL) >= 3:
        fig_dose(B, os.path.join(a.out, "fig3_dose_response.png"))
    print("\n".join(L))
    print(f"\nWrote results.md, participant_summary.csv, block_summary.csv, fig1_yes_rates.png, fig2_sdt.png, fig3_dose_response.png to {a.out}/")


if __name__ == "__main__":
    main()
