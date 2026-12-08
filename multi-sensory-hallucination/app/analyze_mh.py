#!/usr/bin/env python3
"""
Analysis for the multisensory conditioned-hallucination task (slide 8: linear correlation).

For each participant and each sense, from the TEST trials:
  CH rate      = % "yes" on CS+ trials with NO target (the conditioned hallucination)
  CS- FA rate  = % "yes" on CS- trials with no target (saying yes to nothing without a prediction)
  CH effect    = CH rate - CS- FA rate (the part that comes from the learned prediction,
                 not from a general habit of saying yes; after Smout et al.)
  hit rates    = % "yes" on target-present trials, per cue

Main test: Pearson correlation of visual vs auditory CH rate across participants
(H1: positive). The same test on the CH effect is the stricter version. Spearman is also given.

Test sub-blocks: every target in sub-block 1/2/3/4 is +0/+3/+6/+9 dB stronger than calibrated.
For each, % yes on CS+ no-target, CS- no-target and target-present trials, and a within-subject
trend test (each person's slope across sub-blocks, one-sample t-test against 0).

Exclusions use only the staircase (before conditioning): > 50 % yes on catch trials, or
< 20 % yes on target trials.

Usage:
  python3 analyze_mh.py                                       # ../data/
  python3 analyze_mh.py --data ../data/sim --tag mh_SIM_      # simulated class
Writes ../analysis/<tag>correlation.png, <tag>conditions.png, <tag>subblocks.png, <tag>per_participant.csv,
<tag>summary.txt.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
OUT = HERE.parent / 'analysis'
BLUE, ORANGE, AQUA = '#257de0', '#f47230', '#00b894'
SUB_MEASURES = (('ch', 'CS+, no target (CH)', ORANGE), ('fa_minus', 'CS−, no target', AQUA),
                ('hit', 'Target present', BLUE))
TEXT, GRID = '#1a1a1a', '#e3e3e3'


def pct_yes(d: pd.DataFrame) -> float:
    return 100 * (d['response'] == 'yes').mean() if len(d) else np.nan


def per_participant(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (pid, sess), d in df.groupby(['subject', 'session']):
        r = dict(subject=pid, session=sess, block_order=d['block_order'].iloc[0])
        excluded = []
        for mod in ('visual', 'auditory'):
            m = d[d['modality'] == mod]
            st, te = m[m['phase'] == 'staircase'], m[m['phase'] == 'test']
            catch_fa = pct_yes(st[st['target_present'] == 0])
            stair_hits = pct_yes(st[st['target_present'] == 1])
            r[f'{mod}_ch'] = pct_yes(te[(te['cue'] == 'plus') & (te['target_present'] == 0)])
            r[f'{mod}_fa_minus'] = pct_yes(te[(te['cue'] == 'minus') & (te['target_present'] == 0)])
            r[f'{mod}_hit_plus'] = pct_yes(te[(te['cue'] == 'plus') & (te['target_present'] == 1)])
            r[f'{mod}_hit_minus'] = pct_yes(te[(te['cue'] == 'minus') & (te['target_present'] == 1)])
            r[f'{mod}_ch_effect'] = r[f'{mod}_ch'] - r[f'{mod}_fa_minus']
            r[f'{mod}_threshold_db'] = te['threshold_db'].iloc[0] if len(te) else np.nan
            r[f'{mod}_catch_fa'] = catch_fa
            r[f'{mod}_n_test'] = len(te)
            # per test sub-block (targets +0/+3/+6/+9 dB stronger than calibrated)
            if 'test_block' in te and te['test_block'].notna().any():
                for k, s in te.groupby('test_block'):
                    k = int(k)
                    r[f'{mod}_boost_b{k}'] = s['boost_db'].iloc[0]
                    r[f'{mod}_ch_b{k}'] = pct_yes(s[(s['cue'] == 'plus') & (s['target_present'] == 0)])
                    r[f'{mod}_fa_minus_b{k}'] = pct_yes(s[(s['cue'] == 'minus') & (s['target_present'] == 0)])
                    r[f'{mod}_hit_b{k}'] = pct_yes(s[s['target_present'] == 1])
            if len(te) == 0:
                excluded.append(f'{mod}: no test trials')
            elif catch_fa > 50:
                excluded.append(f'{mod}: {catch_fa:.0f}% yes on catch trials')
            elif stair_hits < 20:
                excluded.append(f'{mod}: {stair_hits:.0f}% of targets seen/heard in calibration')
        r['excluded'] = '; '.join(excluded)
        rows.append(r)
    return pd.DataFrame(rows)


def correlate(x, y):
    n = len(x)
    if n < 3:
        return dict(n=n, r=np.nan, p_two=np.nan, p_one=np.nan, rho=np.nan, p_rho=np.nan)
    r, p = stats.pearsonr(x, y)
    rho, p_rho = stats.spearmanr(x, y)
    return dict(n=n, r=r, p_two=p, p_one=p / 2 if r > 0 else 1 - p / 2, rho=rho, p_rho=p_rho)


def style(ax):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'):
        ax.spines[s].set_color('#9c9c9c')
    ax.tick_params(colors=TEXT, labelsize=10)
    ax.grid(True, color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)


def scatter(ax, x, y, res, xlabel, ylabel, title, lim=(-5, 105)):
    ax.scatter(x, y, s=60, color=BLUE, edgecolor='white', linewidth=2, zorder=3)
    if len(x) >= 3 and np.ptp(x) > 0:
        b, a = np.polyfit(x, y, 1)
        xs = np.linspace(lim[0], lim[1], 50)
        ax.plot(xs, a + b * xs, color=TEXT, lw=2, alpha=0.6, zorder=2)
    ax.set_xlim(*lim)
    ax.set_ylim(*lim)
    ax.set_xlabel(xlabel, color=TEXT, fontsize=11)
    ax.set_ylabel(ylabel, color=TEXT, fontsize=11)
    ax.set_title(title, color=TEXT, fontsize=12, loc='left')
    ax.text(0.03, 0.97, f"r = {res['r']:.2f}, " + ("p < .001" if res['p_two'] < 0.001 else f"p = {res['p_two']:.3f}") + f"\nn = {res['n']}",
            transform=ax.transAxes, va='top', fontsize=10, color=TEXT)
    style(ax)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--data', default=str(HERE.parent / 'data'), help="folder of session CSVs (default ../data)")
    p.add_argument('--tag', default='mh_', help="prefix for output files")
    p.add_argument('--include-test-runs', action='store_true',
                   help="keep autopilot sessions (subject 'Autopilot')")
    a = p.parse_args()

    files = sorted(Path(a.data).glob('MultiSensoryCH_*.csv'))
    if not files:
        raise SystemExit(f"No MultiSensoryCH_*.csv files in {a.data}")
    # files from before the 'subject' column was added call it 'participant'
    df = pd.concat([pd.read_csv(f).rename(columns={'participant': 'subject'}) for f in files],
                   ignore_index=True)
    if not a.include_test_runs:
        df = df[df['subject'] != 'Autopilot']
    pp = per_participant(df)
    ok = pp[pp['excluded'] == ''].dropna(subset=['visual_ch', 'auditory_ch'])

    raw = correlate(ok['visual_ch'], ok['auditory_ch'])
    eff = correlate(ok['visual_ch_effect'], ok['auditory_ch_effect'])

    OUT.mkdir(exist_ok=True)
    pp.to_csv(OUT / f'{a.tag}per_participant.csv', index=False)

    # ---- figure 1: the slide-8 correlation (and the stricter effect version)
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.2))
    scatter(axes[0], ok['visual_ch'], ok['auditory_ch'], raw,
            '% yes, visual (CS+, no image)', '% yes, auditory (CS+, no tone)',
            'Conditioned hallucination rate')
    scatter(axes[1], ok['visual_ch_effect'], ok['auditory_ch_effect'], eff,
            'Visual: CS+ minus CS− false alarms (%)', 'Auditory: CS+ minus CS− false alarms (%)',
            'Prediction-driven part (CS+ − CS−)', lim=(-105, 105))
    axes[1].axhline(0, color='#9c9c9c', lw=1)
    axes[1].axvline(0, color='#9c9c9c', lw=1)
    fig.tight_layout()
    fig.savefig(OUT / f'{a.tag}correlation.png', dpi=150)
    plt.close(fig)

    # ---- figure 2: % yes in the four trial types, per sense (checks the conditioning worked)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    for ax, mod in zip(axes, ('visual', 'auditory')):
        cols = [(f'{mod}_ch', f'{mod}_hit_plus'), (f'{mod}_fa_minus', f'{mod}_hit_minus')]
        xpos = np.arange(2)
        w = 0.36
        for j, (lab, color) in enumerate((('Target absent', ORANGE), ('Target present', BLUE))):
            means = [ok[c[j]].mean() for c in cols]
            sems = [ok[c[j]].sem() for c in cols]
            ax.bar(xpos + (j - 0.5) * (w + 0.02), means, w, yerr=sems, color=color, label=lab,
                   error_kw=dict(ecolor=TEXT, lw=1.2, capsize=3), zorder=3)
            for i, c in enumerate(cols):
                jit = np.random.default_rng(0).uniform(-0.07, 0.07, len(ok))
                ax.scatter(xpos[i] + (j - 0.5) * (w + 0.02) + jit, ok[c[j]], s=10, color=TEXT,
                           alpha=0.35, zorder=4, linewidth=0)
        cue_names = (('Tone (CS+)', 'Silence (CS−)') if mod == 'visual'
                     else ('Blue circle (CS+)', 'Purple square (CS−)'))
        ax.set_xticks(xpos, cue_names)
        ax.set_ylim(0, 105)
        ax.set_title(f"{mod.title()} block: % yes", color=TEXT, fontsize=12, loc='left')
        style(ax)
        ax.grid(False, axis='x')
    axes[0].set_ylabel('% yes', color=TEXT, fontsize=11)
    axes[1].legend(frameon=False, fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / f'{a.tag}conditions.png', dpi=150)
    plt.close(fig)

    # ---- figure 3: % yes per test sub-block (targets get stronger), within subject
    nsub = sorted({int(c.rsplit('_b', 1)[1]) for c in ok.columns if c.startswith('visual_ch_b')})
    sub_lines = []
    if nsub and len(ok):
        boosts = [ok[f'visual_boost_b{k}'].iloc[0] for k in nsub]
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
        for ax, mod in zip(axes, ('visual', 'auditory')):
            for key, lab, color in SUB_MEASURES:
                cols = [f'{mod}_{key}_b{k}' for k in nsub]
                m, e = ok[cols].mean().values, ok[cols].sem().values
                ax.errorbar(boosts, m, yerr=e, color=color, lw=2, marker='o', ms=8, mec='white',
                            mew=2, capsize=3, label=lab, zorder=3)
            ax.set_xticks(boosts, [f'+{b:g} dB' for b in boosts])
            ax.set_xlabel('Target strength above calibrated level (test sub-block)', color=TEXT)
            ax.set_ylim(0, 105)
            ax.set_title(f"{mod.title()} block: % yes by sub-block", color=TEXT, fontsize=12, loc='left')
            style(ax)
        axes[0].set_ylabel('% yes', color=TEXT, fontsize=11)
        axes[1].legend(frameon=False, fontsize=10)
        fig.tight_layout()
        fig.savefig(OUT / f'{a.tag}subblocks.png', dpi=150)
        plt.close(fig)

        # within-subject trend: each person's slope of % yes against boost, t-test against 0
        sub_lines = ["", "Test sub-blocks (targets stronger by " +
                     ", ".join(f"+{b:g}" for b in boosts) + " dB): mean % yes (SEM)"]
        for mod in ('visual', 'auditory'):
            for key, lab, _ in SUB_MEASURES:
                cols = [f'{mod}_{key}_b{k}' for k in nsub]
                vals = "  ".join(f"{ok[c].mean():5.1f} ({ok[c].sem():.1f})" for c in cols)
                slopes = [np.polyfit(boosts, row.values.astype(float), 1)[0] * 3
                          for _, row in ok[cols].iterrows() if row.notna().all()]
                trend = ""
                if len(slopes) > 1 and np.ptp(slopes) > 0:
                    t = stats.ttest_1samp(slopes, 0)
                    trend = (f"   change per +3 dB: {np.mean(slopes):+.1f} points, "
                             f"t({len(slopes) - 1}) = {t.statistic:.2f}, p = {t.pvalue:.4f}")
                sub_lines.append(f"  {mod:8s} {lab:20s} {vals}{trend}")

    # ---- summary
    def fmt(res):
        return (f"n = {res['n']}, Pearson r = {res['r']:.3f}, p (two-sided) = {res['p_two']:.4f}, "
                f"p (one-sided, H1: r > 0) = {res['p_one']:.4f}; Spearman rho = {res['rho']:.3f}, "
                f"p = {res['p_rho']:.4f}")

    lines = [f"Multisensory conditioned hallucination: {len(files)} file(s) in {a.data}",
             f"Participants: {len(pp)}, excluded: {len(pp) - len(ok)}"]
    for _, r in pp[pp['excluded'] != ''].iterrows():
        lines.append(f"  excluded {r['subject']}: {r['excluded']}")
    lines += ["", "Mean % yes (SEM) over included participants:"]
    for mod in ('visual', 'auditory'):
        for c, lab in (('ch', 'CS+, no target (CH rate)'), ('fa_minus', 'CS-, no target'),
                       ('hit_plus', 'CS+, target'), ('hit_minus', 'CS-, target')):
            col = ok[f'{mod}_{c}']
            lines.append(f"  {mod:8s} {lab:26s} {col.mean():5.1f} ({col.sem():.1f})")
        t = stats.ttest_rel(ok[f'{mod}_ch'], ok[f'{mod}_fa_minus']) if len(ok) > 1 else None
        if t is not None:
            lines.append(f"  {mod:8s} conditioning check, CS+ vs CS- false alarms: "
                         f"t({len(ok) - 1}) = {t.statistic:.2f}, p = {t.pvalue:.4f}")
    lines += ["", "Main test, visual vs auditory CH rate:", "  " + fmt(raw),
              "Stricter test, visual vs auditory CH effect (CS+ minus CS-):", "  " + fmt(eff)]
    lines += sub_lines
    if len(ok) >= 3:
        order = ok['block_order'].value_counts().to_dict()
        lines += ["", f"Block order: {order}"]
    text = "\n".join(lines)
    (OUT / f'{a.tag}summary.txt').write_text(text + "\n")
    print(text)
    print(f"\nSaved to {OUT}: {a.tag}correlation.png, {a.tag}conditions.png, {a.tag}subblocks.png, "
          f"{a.tag}per_participant.csv, {a.tag}summary.txt")


if __name__ == '__main__':
    main()
