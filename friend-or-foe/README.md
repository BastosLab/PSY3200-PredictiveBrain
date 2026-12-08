# friend-or-foe

Final project for PSY 3200, The Predictive Brain (Vanderbilt, Fall 2026).

**Team:** Jade, June

| Folder | What goes in it |
|---|---|
| [`app/`](app/) | The app (`advisor_task.py`) |
| [`data/`](data/) | Data the app collects (CSV files) |

## The question

A predictive brain should learn faster from prediction errors when the world keeps changing, because old predictions go out of date quickly. Advice works like a prior, a prediction handed to us by someone else, so if it keeps producing prediction errors, a predictive brain should learn to ignore it or even reverse it. We ask two things. Do people update their beliefs about which symbol is good more quickly when the symbols are volatile than when they are stable? And do they learn to follow Sam when Sam is a friend, but go against Sam when Sam is a foe, and how quickly do they make that switch?

## What a participant does

Each trial shows a **circle** and a **square**, and one of them is correct. Sam, a simulated advisor, points to one and says "I'd pick this one". The participant picks with ← / → within 3 seconds. Then the correct symbol is outlined in green, and a tick or cross appears beside Sam's pick.

There are four blocks of 80 trials, in a random order for each participant, after 20 practice trials:

| | Sam is a **friend** (right 80%) | Sam is a **foe** (right 20%) |
|---|---|---|
| **Stable** symbols (the good symbol switches only 1–2 times per block) | stable-friend | stable-foe |
| **Volatile** symbols (the good symbol switches every 10–16 trials) | volatile-friend | volatile-foe |

The good symbol is correct on 80% of trials. After the practice and after each block the participant answers two questions, as percentages (0–100): "Across this whole block, how often was Sam right?" and "In the last 10 trials, how often was the CIRCLE (shown as a picture) the right answer?" The whole task takes about 15–17 minutes.

## How to run the app

You need Python 3 with tkinter (included with the python.org and Anaconda installers). Nothing else needs installing.

```bash
cd friend-or-foe/app
python3 advisor_task.py
```

Type the participant code (P01, P02, ...; never a real name, because this repository is public), then follow the screen. Keys: ← / → choose, SPACE continues, ESC quits (data so far is kept).

Testing:

```bash
python3 advisor_task.py --trials 12 --practice 4     # short run
python3 advisor_task.py --autopilot --speed 40       # random answers, very fast
```

## Data

Each trial is saved to `data/AdvisorTask_<code>_<date>_<time>.csv` as soon as it ends. Columns include the block condition, which symbol was good, flips, the correct symbol, where Sam pointed and whether Sam was right, the choice, whether it followed Sam, correctness, reaction time (ms) and timeouts. The belief answers go to the matching `..._probes.csv`, next to the actual values (Sam: whole block; circle: last 10 trials).
