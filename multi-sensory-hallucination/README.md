# multi-sensory-hallucination

Final project for PSY 3200, The Predictive Brain (Vanderbilt, Fall 2026).

**Team:** Ingrid, Cristina

| Folder | What goes in it |
|---|---|
| [`app/`](app/) | All the code and files needed to run the app |
| [`data/`](data/) | Data the app collects (CSV files etc.) |

## Question

Is a conditioned hallucination tied to one sense, or does someone who over-weights their
expectations (priors) in hearing also do so in vision?

- **H0:** no correlation between participants' conditioned hallucination rates in the auditory and visual blocks.
- **H1:** participants with higher conditioned hallucination rates in the auditory block also have higher rates in the visual block.

## What a participant does

This is the conditioned hallucination task of Powers, Mathys & Corlett (2017), run once for each
sense. Each participant does a **visual** and an **auditory** block, in random order, with white
noise playing throughout (headphones required, about 30 minutes). Every trial: a `+`, then a cue
and a faint target together for 0.5 s, then "yes" (→) or "no" (←).

| | Cue (CS+ / CS−) | Target | Question |
|---|---|---|---|
| Visual block | beep / nothing | faint green circle in flickering visual noise | Did you see the image? |
| Auditory block | blue circle / purple square | faint beep in the white noise | Did you hear the tone? |

Each block has three parts:

1. **Calibration** (35 trials) finds the person's 25 / 50 / 75 % detection levels.
2. **Training** (80 trials) builds the expectation: CS+ comes with a target (at the 75 % level) on 90 % of trials, CS− on 10 %.
3. **Test**, in 4 sub-blocks of 20 trials each: 18 test trials and 2 reminder trials (not analysed). CS+ and CS− get the same mix: per cue, 5 trials with no target and 4 with a target at the person's 25 / 50 / 75 % level (2 / 1 / 1). Within subject, the targets get **stronger** from one sub-block to the next: **+0, +3, +6 and +9 dB** above the calibrated levels (the noise stays the same), so they get easier to detect.

A **conditioned hallucination** is a "yes" after CS+ when no target was shown. The analysis
correlates each person's visual and auditory rate (Pearson r), and also the stricter
CS+ minus CS− version that removes a general tendency to say yes. It also reports the
conditioned hallucination rate and the hit rate in each test sub-block, with a within-subject
test of how they change as the targets get stronger.

The data file records each test trial's sub-block (`test_block`, 1–4) and how much stronger its
target was (`boost_db`: 0, 3, 6 or 9); `level_db` is the strength actually shown.

## How to run the app

You need Python 3.9 or newer (the same setup as the class Mooney task). In a terminal, go to
`app/` and install the packages once:

```bash
cd multi-sensory-hallucination/app
pip3 install -r requirements.txt
```

Run a session (it gives the participant a random ID such as `P-7K3Q`, so no names are stored):

```bash
python3 mh_task.py
```

Quick demo (about 8 minutes; saved to `data/test/`):

```bash
python3 mh_task.py --short
```

Data are saved trial by trial to `data/MultiSensoryCH_<subject>_<YYYY-MM-DD>_<HH-MM-SS>.csv`
and uploaded automatically to the same path on this branch at the end of the session (with the
GitHub CLI). If the upload fails, the file is kept and `python3 mh_task.py --upload` sends it later.

Analyse everything in `data/` (writes figures and a summary to `analysis/`):

```bash
python3 analyze_mh.py
```

More options (`--order`, `--autopilot` for testing, the class simulation) are in [`app/README.md`](app/README.md).
