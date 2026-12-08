"""
Shared pieces of the multisensory conditioned-hallucination task (PSY 3200 final project).

No window and no sound here, so the same code drives the real task (mh_task.py) and the
simulated class (simulate_class.py).

Research question: is a conditioned hallucination tied to one sense, or does someone who
over-weights priors in hearing also do so in vision?

Design: Powers, Mathys & Corlett (2017) conditioned hallucinations, run once per sense.
The prior is about a FAINT target, so a missing target is hard to tell from a faint one.

Session (one participant, both blocks, order counterbalanced). White noise plays throughout.
  for each block (VISUAL and AUDITORY):
    1. Calibration (35 trials): faint target in noise, "did you see/hear it?" -> the
       participant's 25 / 50 / 75 % detection levels.
    2. Conditioning (80 trials, ~5 min, answer every trial): the cue and a faint target come
       together. CS+ -> target at the 75 % level on 90 % of trials; CS- -> on 10 %.
    3. Test, 4 sub-blocks of 20 trials (18 test + 2 reminders): CS+ and CS- get the SAME
       mix, over half with no target. Every target in sub-block 1/2/3/4 is shown +0/+3/+6/+9 dB stronger than the
       calibrated level (noise unchanged), so targets get easier to detect (TEST_BOOSTS_DB).
       Reminder trials (CS+ with a 75 % target, CS- with none) keep the association alive;
       they are labelled phase='reminder' and left out of the analysis.
  Cue and target per block:
    visual:   cue = clear tone (CS+) or silence (CS-); target = faint green circle in
              flickering visual noise. "Did you see the image?"
    auditory: cue = blue circle (CS+) or purple square (CS-); target = faint beep in the
              white noise. "Did you hear the tone?"

Main measure: % "yes" on CS+ trials with NO target (conditioned hallucination rate), per sense.
"""

import csv
import math
import random
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

# ---- design settings (change here) --------------------------------------------------------------
CUE_S = 0.5                     # cue and target are shown together for 0.5 s
TARGET_PCTS = (25, 50, 75)      # target levels: the participant's 25/50/75 % detection levels
CLEAR_TONE_DB = 0.0             # the tone used as the visual block's cue (dB relative to the noise)

# trials per block: (cue, target level) -> number. 0 = no target.
COND_COUNTS = {('plus', 75): 36, ('plus', 0): 4,        # CS+: target on 90 %
               ('minus', 75): 4, ('minus', 0): 36}      # CS-: target on 10 %
# The test has one sub-block per entry of TEST_BOOSTS_DB. In each, every target is shown that many
# dB STRONGER than the participant's calibrated level (the noise stays as in calibration), so the
# targets get easier to detect from one sub-block to the next. Counts below are per sub-block.
TEST_BOOSTS_DB = (0, 3, 6, 9)
# 20 trials per sub-block: 18 test trials + 2 reminders.
TEST_COUNTS = {('plus', 0): 5, ('plus', 25): 2, ('plus', 50): 1, ('plus', 75): 1,
               ('minus', 0): 5, ('minus', 25): 2, ('minus', 50): 1, ('minus', 75): 1}
REMINDER_COUNTS = {('plus', 75): 1, ('minus', 0): 1}    # mixed into each sub-block, not analysed

MODALITIES = ('visual', 'auditory')
TARGET_NAME = {'visual': 'image', 'auditory': 'tone'}
TARGET_CUE = {'visual':   {'plus': 'tone', 'minus': 'silence'},
              'auditory': {'plus': 'blue_circle', 'minus': 'purple_square'}}

# staircase settings per sense. Level is in dB: tone dB relative to the noise (auditory), or
# 20*log10(contrast) of the green circle against the visual noise (visual).
STAIR = {'auditory': dict(lo=-50.0, hi=5.0, start_high=-12.0, start_low=-18.0),
         'visual':   dict(lo=-60.0, hi=0.0, start_high=-20.0, start_low=-26.0)}
STAIR_TRIALS = 14               # per staircase (two staircases interleaved)
CATCH_TRIALS = 7                # no-target trials mixed in  -> 35 calibration trials

FIELDS = ['subject', 'date', 'session', 'block_order', 'block', 'modality', 'phase', 'trial',
          'cue', 'shape', 'target_present', 'target_pct', 'test_block', 'boost_db', 'level_db', 'response', 'rt',
          'threshold_db', 'fit_method', 'time']


# =================================================================================================
# Schedules
# =================================================================================================
def _expand(counts: Dict, phase: str) -> List[dict]:
    return [dict(phase=phase, cue=cue, pct=pct, target_present=int(pct > 0))
            for (cue, pct), n in counts.items() for _ in range(n)]


def conditioning_schedule(rng: random.Random, counts: Dict = None) -> List[dict]:
    trials = _expand(counts or COND_COUNTS, 'conditioning')
    rng.shuffle(trials)
    return trials


def test_schedule(rng: random.Random, counts: Dict = None, reminders: Dict = None,
                  boosts=TEST_BOOSTS_DB) -> List[List[dict]]:
    """One list per test sub-block: its test and reminder trials, shuffled, each tagged with
    test_block (1, 2, ...) and boost (dB added to every target in that sub-block)."""
    blocks = []
    for k, boost in enumerate(boosts, start=1):
        trials = _expand(counts or TEST_COUNTS, 'test') + \
            _expand(REMINDER_COUNTS if reminders is None else reminders, 'reminder')
        rng.shuffle(trials)
        for t in trials:
            t.update(test_block=k, boost=boost)
        blocks.append(trials)
    return blocks


def target_level(modality: str, levels: Dict[int, float], pct: int, boost: float = 0.0) -> float:
    """dB of a target: the calibrated pct level plus the sub-block's boost, capped at the maximum."""
    return float(min(levels[pct] + boost, STAIR[modality]['hi']))


# =================================================================================================
# Staircase calibration: 1-up/2-down (~71 % yes) and 2-up/1-down (~29 %) staircases,
# interleaved with catch trials, then a logistic fit to everything.
# =================================================================================================
class Staircase:
    def __init__(self, start: float, n_down: int, n_up: int, lo: float, hi: float,
                 big: float = 4.0, small: float = 1.5):
        self.level, self.n_down, self.n_up = start, n_down, n_up
        self.lo, self.hi, self.big, self.small = lo, hi, big, small
        self.yes_run = self.no_run = 0
        self.last_dir = 0
        self.reversals: List[float] = []

    def update(self, yes: bool) -> None:
        step = self.big if len(self.reversals) < 2 else self.small
        if yes:
            self.yes_run, self.no_run = self.yes_run + 1, 0
            move = -1 if self.yes_run >= self.n_down else 0
        else:
            self.no_run, self.yes_run = self.no_run + 1, 0
            move = +1 if self.no_run >= self.n_up else 0
        if move:
            self.yes_run = self.no_run = 0
            if self.last_dir and move != self.last_dir:
                self.reversals.append(self.level)
            self.last_dir = move
            self.level = float(np.clip(self.level + move * step, self.lo, self.hi))

    def estimate(self) -> float:
        r = self.reversals[2:] or self.reversals or [self.level]
        return float(np.mean(r))


class ThresholdProcedure:
    """Ask next_trial() for a level (None = catch trial), then record(yes)."""

    def __init__(self, modality: str, rng: random.Random):
        s = STAIR[modality]
        self.lo, self.hi = s['lo'], s['hi']
        self.stairs = {'high': Staircase(s['start_high'], 2, 1, self.lo, self.hi),
                       'low': Staircase(s['start_low'], 1, 2, self.lo, self.hi)}
        self.order = ['high'] * STAIR_TRIALS + ['low'] * STAIR_TRIALS + ['catch'] * CATCH_TRIALS
        rng.shuffle(self.order)
        self.i = 0
        self.tone_trials: List[Tuple[float, bool]] = []
        self.catch_yes: List[bool] = []

    def __len__(self):
        return len(self.order)

    def done(self) -> bool:
        return self.i >= len(self.order)

    def next_trial(self) -> Optional[float]:
        kind = self.order[self.i]
        return None if kind == 'catch' else self.stairs[kind].level

    def record(self, yes: bool) -> None:
        kind = self.order[self.i]
        if kind == 'catch':
            self.catch_yes.append(yes)
        else:
            self.tone_trials.append((self.stairs[kind].level, yes))
            self.stairs[kind].update(yes)
        self.i += 1

    def levels(self) -> Tuple[Dict[int, float], str]:
        """{25: dB, 50: dB, 75: dB} detection levels, and how they were found."""
        out = {p: self.threshold(p) for p in TARGET_PCTS}
        return {p: v[0] for p, v in out.items()}, out[TARGET_PCTS[0]][1]

    def threshold(self, pct: int = 50) -> Tuple[float, str]:
        """Level (dB) detected on `pct` % of trials, and how it was found ('fit' or 'staircase')."""
        fa = float(np.mean(self.catch_yes)) if self.catch_yes else 0.0
        fit = fit_psychometric(self.tone_trials, self.lo, self.hi, guess=min(fa, 0.2))
        if fit is not None:
            mu, s = fit
            lv, method = mu + s * math.log((pct / 100) / (1 - pct / 100)), 'fit'
        else:
            hi, lo = sorted([self.stairs['high'].estimate(), self.stairs['low'].estimate()])[::-1]
            lv, method = lo + (hi - lo) * (pct - 29) / 42, 'staircase'
        return float(np.clip(lv, self.lo, self.hi)), method


def fit_psychometric(trials, lo: float, hi: float, guess: float = 0.0,
                     lapse: float = 0.02) -> Optional[Tuple[float, float]]:
    """Maximum-likelihood logistic (midpoint, spread) by grid search. None if unusable."""
    if len(trials) < 8:
        return None
    x = np.array([t[0] for t in trials])
    y = np.array([t[1] for t in trials], dtype=float)
    if y.all() or not y.any():
        return None
    mus = np.arange(lo - 5, hi + 5.01, 0.25)
    ss = np.arange(0.5, 8.01, 0.1)
    M, S = np.meshgrid(mus, ss, indexing='ij')
    F = 1 / (1 + np.exp(-(x[None, None, :] - M[..., None]) / S[..., None]))
    P = np.clip(guess + (1 - guess - lapse) * F, 1e-6, 1 - 1e-6)
    ll = (y * np.log(P) + (1 - y) * np.log(1 - P)).sum(-1)
    i, j = np.unravel_index(np.argmax(ll), ll.shape)
    if i in (0, len(mus) - 1) or j == len(ss) - 1:
        return None
    return float(mus[i]), float(ss[j])


# =================================================================================================
# Simulated participant (for --autopilot and simulate_class.py)
# =================================================================================================
class SimObserver:
    """
    Signal detection with a learned prior, separately per sense.
      evidence e ~ Normal(d', 1), d' = c0 * 10^((level - threshold)/20)   (0 with no target)
      says yes when e > c0 - weight * logit(belief[cue])
      belief[cue] = learned P(target | cue), updated from its own answers (delta rule).
    `weight` = how much this person leans on priors. simulate_class.py draws a visual and an
    auditory weight that are correlated (rho) across people: the H1 situation.
    """

    def __init__(self, rng: random.Random, weights: Dict[str, float] = None,
                 thresholds: Dict[str, float] = None, alpha: float = 0.1, lapse: float = 0.02):
        self.rng = rng
        self.weights = weights or {m: rng.lognormvariate(math.log(0.4), 0.5) for m in MODALITIES}
        self.thr = thresholds or {'auditory': rng.gauss(-20, 4), 'visual': rng.gauss(-22, 4)}
        self.c0 = max(0.6, rng.gauss(1.5, 0.3))
        self.alpha, self.lapse = alpha, lapse
        self.belief = {(m, c): 0.5 for m in MODALITIES for c in ('plus', 'minus')}

    def respond(self, modality: str, cue: Optional[str], level: Optional[float]) -> Tuple[bool, float]:
        """(yes, rt). cue None = staircase trial (no prior)."""
        shift = 0.0
        if cue is not None:
            b = min(max(self.belief[(modality, cue)], 0.1), 0.9)
            shift = self.weights[modality] * math.log(b / (1 - b))
        d = 0.0 if level is None else self.c0 * 10 ** ((level - self.thr[modality]) / 20)
        yes = self.rng.gauss(d, 1) > self.c0 - shift
        if self.rng.random() < self.lapse:
            yes = not yes
        if cue is not None:          # learns from what it perceived
            k = (modality, cue)
            self.belief[k] += self.alpha * (float(yes) - self.belief[k])
        return yes, self.rng.lognormvariate(math.log(0.7), 0.3)


# =================================================================================================
# Data file
# =================================================================================================
class DataWriter:
    """One CSV per session; every trial is written (and flushed) the moment it ends."""

    def __init__(self, folder: Path, subject: str, block_order: List[str]):
        folder.mkdir(parents=True, exist_ok=True)
        start = datetime.now()
        self.session = start.strftime('%Y-%m-%d_%H-%M-%S')
        # MultiSensoryCH_<subject>_<YYYY-MM-DD>_<HH-MM-SS>.csv
        self.path = folder / f"MultiSensoryCH_{subject}_{self.session}.csv"
        self.base = dict(subject=subject, date=start.strftime('%Y-%m-%d'), session=self.session,
                         block_order='-'.join(block_order))
        self.f = open(self.path, 'w', newline='')
        self.w = csv.DictWriter(self.f, fieldnames=FIELDS)
        self.w.writeheader()
        self.trial = 0

    def write(self, **row) -> None:
        self.trial += 1
        r = dict(self.base, trial=self.trial, time=datetime.now().isoformat(timespec='milliseconds'))
        r.update(row)
        self.w.writerow(r)
        self.f.flush()

    def close(self) -> None:
        if not self.f.closed:
            self.f.close()


def new_participant_id(rng: random.Random = None) -> str:
    """Anonymous ID such as P-7K3Q (no names are stored)."""
    rng = rng or random.SystemRandom()
    return 'P-' + ''.join(rng.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(4))


def clean_name(name: str) -> str:
    return ''.join(ch for ch in name.title() if ch.isalnum())


def run_headless(participant: str, folder: Path, rng: random.Random, observer: SimObserver,
                 block_order: Optional[List[str]] = None, cond: Dict = None, test: Dict = None,
                 reminders: Dict = None) -> Path:
    """The full session without a window, answered by `observer` (same file format as the task)."""
    order = block_order or rng.sample(list(MODALITIES), 2)
    data = DataWriter(folder, participant, order)
    for b, mod in enumerate(order, start=1):
        proc = ThresholdProcedure(mod, rng)
        while not proc.done():
            lvl = proc.next_trial()
            yes, rt = observer.respond(mod, None, lvl)
            data.write(block=b, modality=mod, phase='staircase', cue='', shape='',
                       target_present=int(lvl is not None),
                       level_db='' if lvl is None else round(lvl, 2),
                       response='yes' if yes else 'no', rt=round(rt, 4))
            proc.record(yes)
        lv, method = proc.levels()
        test_trials = [t for sub in test_schedule(rng, test, reminders) for t in sub]
        for t in conditioning_schedule(rng, cond) + test_trials:
            boost = t.get('boost', 0)
            lvl = target_level(mod, lv, t['pct'], boost) if t['target_present'] else None
            yes, rt = observer.respond(mod, t['cue'], lvl)
            data.write(block=b, modality=mod, phase=t['phase'], cue=t['cue'],
                       shape=TARGET_CUE[mod][t['cue']], target_present=t['target_present'],
                       target_pct=t['pct'], test_block=t.get('test_block', ''),
                       boost_db=boost if 'test_block' in t else '',
                       level_db='' if lvl is None else round(lvl, 2),
                       response='yes' if yes else 'no', rt=round(rt, 4),
                       threshold_db=round(lv[50], 2), fit_method=method)
    data.close()
    return data.path
