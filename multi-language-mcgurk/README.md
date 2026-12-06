# multi-language-mcgurk

Final project for PSY 3200, The Predictive Brain (Vanderbilt, Fall 2026).

**Team:** Belinda, Amber

| Folder | What goes in it |
|---|---|
| [`app/`](app/) | All the code and files needed to run the app |
| [`data/`](data/) | Data the app collects (one CSV per participant) |

## Question

The McGurk effect: when what we hear and what we see a speaker say disagree, the
brain combines both, and what the face says can change what we hear. In
predictive-processing terms, the visual lip movements act as a prediction about
the upcoming sound. We ask whether this visual influence differs between
**English** syllables and **Mandarin Chinese** syllables.

## What a participant does

The participant watches short videos of a speaker's mouth saying a syllable and,
after each one, answers **"What sound is presented here?"** by choosing one of two
syllables (← / → keys).

There are 4 blocks, one per syllable pair:

| Block | Syllables | Language |
|---|---|---|
| ba / ga | ba, ga | English |
| la / pa | la, pa | English |
| ni / nu | ni, nu | Chinese |
| qi / qu | qi, qu | Chinese |

The block order is random for each participant, with English and Chinese blocks
alternating. Each block has 4 audiovisual trial types:

| Type | Audio | Video |
|---|---|---|
| Match | syllable 1 | syllable 1 |
| Match | syllable 2 | syllable 2 |
| Mismatch (McGurk) | syllable 1 | syllable 2 |
| Mismatch (reverse) | syllable 2 | syllable 1 |

Each type is repeated 24 times per block (96 trials per block, 384 in total,
about 25 minutes). In the mismatch videos the dubbed audio is aligned to the
moment the speaker's own voice started, so sound and lip movements are in sync.

The main measure is **visual capture**: on mismatch trials, how often the
participant reports the syllable the face said rather than the one they heard.

## How to run the app

You need Python 3 (no extra packages) and Chrome, Edge or Safari. Use headphones.

1. Open a terminal in the `app/` folder.
2. Run `py run_experiment.py` (Windows) or `python3 run_experiment.py` (macOS).
3. The experiment opens in your browser. Enter a participant code (P01, P02, …,
   never a real name), the participant's native language and Mandarin ability,
   and follow the instructions on screen.
4. Each participant's responses are saved in [`data/`](data/) as
   `McGurk_<code>_<date>_<time>.csv`, updated after every trial. **Esc** stops early
   (the file is then marked `_INCOMPLETE`).
5. When you're done, press Ctrl+C in the terminal to stop.

See [`app/README.md`](app/README.md) for the data columns and how the videos were made.
