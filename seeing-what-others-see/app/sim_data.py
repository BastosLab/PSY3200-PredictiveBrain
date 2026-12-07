#!/usr/bin/env python3
"""
Make FAKE participants, only to test analyze.py before real data exist.
Participant codes start with SIM, so analyze.py ignores them unless you pass --include-test.
NEVER mix these files with real data and never report them.

    python3 sim_data.py sim_data --n 24 --msg-effect 0.30 --general-shift 0.0
      --msg-effect     how much the message raises P(yes) on the message image (claimed object)
      --general-shift  how much that same rise also shows up for an unclaimed object / control images
                       (0 = purely specific; 0.3 = pure response bias)
"""
import argparse, json
import csv
import os

import numpy as np

FIELDS = ["participant_id", "modality", "seed", "version", "n_blocks", "block", "trial_number", "session_trial", "trial_type",
          "condition", "image_id", "claimed_object", "claimed_percent", "probe", "asked_object", "response", "yes",
          "reaction_time_ms", "click_x", "click_y", "stat_shown", "timestamp"]


def rating(rng, yes, conf):
    if yes:
        return 4 if rng.random() < conf else 3
    return 1 if rng.random() < conf else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--blocks", type=int, default=8)
    ap.add_argument("--msg-effect", type=float, default=0.30)
    ap.add_argument("--general-shift", type=float, default=0.0)
    ap.add_argument("--dose", type=float, default=1.0,
                    help="0 = message effect is the same at every percentage; 1 = effect grows in proportion to the percentage")
    ap.add_argument("--practice", type=float, default=0.03)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    os.makedirs(a.out, exist_ok=True)
    objs = ["cat", "bicycle", "umbrella", "bird"]
    man = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stimuli", "manifest.json")))
    lv = man["levels"]
    pools = {l: [k for k, v in man["level"].items() if v == l and k.startswith("noise")] for l in lv}
    for i in range(1, a.n + 1):
        pid = f"SIM{i:03d}"
        base = float(np.clip(rng.normal(0.2, 0.07), 0.04, 0.45))   # personal baseline yes rate on noise
        hit = float(np.clip(rng.normal(0.75, 0.08), 0.4, 0.98))
        eff = rng.normal(a.msg_effect, 0.08)
        believed = int(np.clip(round(3 + 6 * (eff - a.msg_effect) + rng.normal(0, 1)), 1, 5))
        rows, st = [], 0
        order = rng.permutation(objs * (a.blocks // 4 + 1))[:a.blocks]
        levels, off, seen = lv, int(rng.integers(len(lv))), {}
        used = set()
        for b, obj in enumerate(order, start=1):
            k = seen[obj] = seen.get(obj, -1) + 1
            lvl = levels[(objs.index(obj) + off + 2 * k) % len(levels)]
            msg_id = [x for x in rng.permutation(pools[lvl]) if x not in used][0]
            used.add(msg_id)
            pct = man["percent"][msg_id]                       # fixed per image, same for every participant
            eff_b = eff * ((1 - a.dose) + a.dose * pct / 90)
            for phase in ("pre", "post"):
                after = phase == "post"
                spec = [("message", "claimed", 4), ("control", "claimed", 4), ("signal", "claimed", 4), ("message", "unclaimed", 2)]
                trials = [(c, p) for c, p, k in spec for _ in range(k)]
                rng.shuffle(trials)
                for t, (cond, probe) in enumerate(trials, start=1):
                    if cond == "signal":
                        p = hit + (a.practice if after else 0)
                    elif cond == "control":
                        p = base + (a.practice + a.general_shift * eff_b if after else 0)
                    elif probe == "claimed":
                        p = base + (a.practice + eff_b if after else 0)
                    else:
                        p = base + (a.practice + a.general_shift * eff_b if after else 0)
                    p = float(np.clip(p, 0.01, 0.99))
                    y = rng.random() < p
                    st += 1
                    rows.append(dict(participant_id=pid, modality="visual_message", seed=i, version=i % 3, n_blocks=a.blocks, block=b,
                                     trial_number=t + (13 + 2 if after else 0), session_trial=st, trial_type=phase, condition=cond,
                                     image_id=msg_id if cond == "message" else f"{cond}{b}", claimed_object=obj, claimed_percent=pct, probe=probe,
                                     asked_object=obj if probe == "claimed" else "bicycle" if obj != "bicycle" else "cat",
                                     response=rating(rng, y, 0.35 + (0.15 if (after and cond == "message") else 0)), yes="",
                                     reaction_time_ms=int(rng.lognormal(7.1 - (0.05 if after else 0), 0.35)),
                                     click_x=round(float(rng.random()), 3) if y and cond != "signal" else "",
                                     click_y=round(float(rng.random()), 3) if y and cond != "signal" else "", stat_shown=pct if (after and cond == "message") else "", timestamp="SIMULATED"))
                    rows[-1]["yes"] = 1 if rows[-1]["response"] >= 3 else 0
        with open(os.path.join(a.out, f"SIM_{pid}_trials.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, FIELDS)
            w.writeheader()
            w.writerows(rows)
        with open(os.path.join(a.out, f"SIM_{pid}_questions.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["participant_id", "believed", "study_guess", "in_psy3200", "data_use"])
            w.writerow([pid, believed, "simulated", "yes", "keep"])
    print(f"Wrote {a.n} SIMULATED participants to {a.out}/")


if __name__ == "__main__":
    main()
