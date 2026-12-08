# friend-or-foe

Final project for PSY 3200, The Predictive Brain (Vanderbilt, Fall 2026).

**Team:** Jade, June

| Folder | What goes in it |
|---|---|
| [`app/`](app/) | The app (`advisor_task.py`) |
| [`data/`](data/) | Data the app collects (CSV files) |

## The question

A predictive brain should learn faster from prediction errors when the world keeps changing, because old predictions go out of date quickly. Advice works like a prior, a prediction handed to us by someone else, so if it keeps producing prediction errors, a predictive brain should learn to ignore it or even reverse it. We ask two things. Do people update their beliefs about which symbol is good more quickly when the symbols are volatile than when they are stable? And do they learn to follow Sam when Sam is a friend, but go against Sam when Sam is a foe, and how quickly do they make that switch?

## Hypotheses

The unit of analysis is the student, and each comparison is a paired test across students (one-sided where a direction is predicted).

**Hypothesis 1: symbol volatility.**
- **H0:** People update their beliefs about which symbol is correct equally fast in stable and volatile blocks.
- **H1:** People update faster in volatile blocks: after the good symbol switches they recover more quickly, and their fitted learning rate is higher.
- *Test:* learning rate, or percent correct in the first 5 trials after a switch, in volatile versus stable blocks.

**Hypothesis 2: friend versus foe.**
- **H0:** The rate at which people follow Sam does not differ between friend and foe blocks.
- **H1:** People follow Sam more in friend blocks than in foe blocks, and in foe blocks they go against Sam (the percent of choices matching Sam falls below 50%).
- *Test:* percent of choices that follow Sam, friend versus foe; and the foe-block rate against 50%.

**Hypothesis 3: Sam matters more when the symbols are volatile.**
- **H0:** The effect of Sam being a friend or a foe on following Sam is the same in stable and volatile blocks (no interaction).
- **H1:** The friend-versus-foe difference in following Sam is larger in volatile blocks, because the symbols are less useful there and people rely more on the advisor.
- *Test:* the interaction of symbol volatility and Sam type on the follow rate (a difference of differences).

## What a participant does

Each trial shows a **circle** and a **square**, and one of them is correct. Sam, a simulated advisor, points to one and says "I'd pick this one". The participant picks with ← / → within 3 seconds. Then the correct symbol is outlined in green, and a tick or cross appears beside Sam's pick.

There are eight blocks of 55 trials after 20 practice trials. Each of the four conditions below runs twice, and the eight blocks come in a random order for each participant:

| | Sam is a **friend** (right 80%) | Sam is a **foe** (right 20%) |
|---|---|---|
| **Stable** symbols (the good symbol switches only 1–2 times per block) | stable-friend | stable-foe |
| **Volatile** symbols (the good symbol switches every 10–16 trials) | volatile-friend | volatile-foe |

The good symbol is correct on 80% of trials. After the practice and after each block the participant answers two questions, as percentages (0–100): "Across this whole block, how often was Sam right?" and "In the last 10 trials, how often was the CIRCLE (shown as a picture) the right answer?" The whole task takes about 30 minutes.

## How to run the app

You need Python 3 with tkinter (included with the python.org and Anaconda installers). Nothing else needs installing.

```bash
cd friend-or-foe/app
python3 advisor_task.py
```

Type your name (for example Jade Noh; a code such as P01 also works), then follow the screen. Your name is used in the data file name and in the `subject` column, and the data are uploaded to this public repository. Keys: ← / → choose, SPACE continues, ESC quits (data so far is kept).

Testing:

```bash
python3 advisor_task.py --trials 12 --practice 4     # short run
python3 advisor_task.py --autopilot --speed 40       # random answers, very fast
```

## Data

Each trial is saved to `data/AdvisorTask_<subject>_<YYYY-MM-DD>_<HH-MM-SS>.csv` as soon as it ends, and every row has a `subject` and a `date` column. At the end of every session the files are uploaded automatically to `friend-or-foe/data/` on the branch `final-friend-or-foe` (see [`app/README.md`](app/README.md)). Columns include the block condition, which symbol was good, flips, the correct symbol, where Sam pointed and whether Sam was right, the choice, whether it followed Sam, correctness, reaction time (ms) and timeouts. The belief answers go to the matching `..._probes.csv`, next to the actual values (Sam: whole block; circle: last 10 trials).
