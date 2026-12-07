#!/usr/bin/env python3
"""
Simulated class for the multisensory conditioned-hallucination task: tests the analysis and
gives a rough idea of power. Each simulated participant has a visual and an auditory "prior
weight"; across people they correlate with `--rho` (0 = H0, > 0 = H1).

  python3 simulate_class.py --write 30 --rho 0.6        # writes ../data/sim/, then:
  python3 analyze_mh.py --data ../data/sim --tag mh_SIM_
  python3 simulate_class.py --power                     # power vs class size and rho

The simulated effect sizes are guesses: use this to check the pipeline, not to predict results.
"""

import argparse
import math
import random
import shutil
import tempfile
from pathlib import Path

import numpy as np
from scipy import stats

import mh_core as core

HERE = Path(__file__).parent


def weights(rng: random.Random, rho: float):
    z1 = rng.gauss(0, 1)
    z2 = rho * z1 + math.sqrt(1 - rho ** 2) * rng.gauss(0, 1)
    return {'visual': math.exp(math.log(0.4) + 0.5 * z1),
            'auditory': math.exp(math.log(0.4) + 0.5 * z2)}


def ch_rate(path: Path, mod: str) -> float:
    import csv
    rows = [r for r in csv.DictReader(open(path)) if r['modality'] == mod and r['phase'] == 'test'
            and r['cue'] == 'plus' and r['target_present'] == '0']
    return 100 * sum(r['response'] == 'yes' for r in rows) / len(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--write', type=int, help="write this many simulated participants to ../data/sim/")
    p.add_argument('--rho', type=float, default=0.6, help="true visual-auditory correlation of prior weight")
    p.add_argument('--power', action='store_true')
    p.add_argument('--seed', type=int, default=1)
    a = p.parse_args()
    rng = random.Random(a.seed)

    if a.write:
        out = HERE.parent / 'data' / 'sim'
        shutil.rmtree(out, ignore_errors=True)
        for i in range(a.write):
            obs = core.SimObserver(rng, weights=weights(rng, a.rho))
            core.run_headless(f'Sim{i + 1:02d}', out, rng, obs)
        print(f"Wrote {a.write} simulated participants (rho = {a.rho}) to {out}")

    if a.power:
        reps = 200
        print(f"Power (one-sided Pearson, alpha .05, {reps} classes each); conditioning shortened "
              "in the simulation for speed")
        print("  n   " + "  ".join(f"rho={r:.1f}" for r in (0.0, 0.3, 0.5, 0.7)))
        for n in (10, 20, 30, 40):
            row = []
            for rho in (0.0, 0.3, 0.5, 0.7):
                hits = 0
                for _ in range(reps):
                    tmp = Path(tempfile.mkdtemp())
                    xs, ys = [], []
                    for i in range(n):
                        f = core.run_headless(f'S{i}', tmp, rng,
                                              core.SimObserver(rng, weights=weights(rng, rho)),
                                              cond_minutes=1.0)
                        xs.append(ch_rate(f, 'visual'))
                        ys.append(ch_rate(f, 'auditory'))
                        f.unlink()
                    shutil.rmtree(tmp, ignore_errors=True)
                    if np.ptp(xs) and np.ptp(ys):
                        r, pv = stats.pearsonr(xs, ys)
                        hits += r > 0 and pv / 2 < 0.05
                row.append(f"{hits / reps:8.2f}")
            print(f"  {n:<3d} " + "  ".join(row))


if __name__ == '__main__':
    main()
