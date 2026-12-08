# multi-language-mcgurk

Final project for PSY 3200, The Predictive Brain (Vanderbilt, Fall 2026).

**Team:** Belinda, Amber

| Folder | What goes in it |
|---|---|
| [`app/`](app/) | All the code and files needed to run the app, including the stimulus source |
| [`data/`](data/) | Data the app collects (one CSV per participant, uploaded automatically) |

## Question

The McGurk effect: when what we hear and what we see a speaker say disagree, the
brain combines both, and what the face says can change what we hear. In
predictive-processing terms, the lip movements (which start before the voice) act
as a prediction about the upcoming sound, and the brain weighs that prediction
against the sound according to how reliable (precise) each one is. We ask whether
this visual influence differs between **English** syllables and **Mandarin Chinese**
syllables.

## Experiment design

**What participants see and do.** Short videos (1.6 s) of a speaker's mouth saying a
syllable. After each video the question **"What sound is presented here?"** appears
with the block's two syllables as options; the participant answers with ← / → (or a
click). No time limit; no feedback.

**Trial:** fixation cross (0.4–0.7 s, jittered) → video (1.6 s) → question until
response → 0.3 s blank.

**Blocks.** 4 blocks, one per syllable pair. Block order is random for each
participant, with English and Chinese blocks alternating (E-C-E-C or C-E-C-E).
The left/right position of the two options is random per block.

| Block | Syllables | Language |
|---|---|---|
| ba / ga | ba, ga | English |
| la / pa | la, pa | English |
| ni / nu | ni, nu | Chinese |
| qi / qu | qi, qu | Chinese |

**Conditions.** Each block has 4 audiovisual trial types:

| Type | Audio | Video |
|---|---|---|
| Match | syllable 1 | syllable 1 |
| Match | syllable 2 | syllable 2 |
| Mismatch (McGurk) | syllable 1 | syllable 2 |
| Mismatch (reverse) | syllable 2 | syllable 1 |

In the mismatch videos the dubbed audio is aligned to the moment the speaker's own
voice started, so sound and lip movements are in sync.

**Number of trials and duration.** Each type is repeated 24 times per block, in random
order (the same clip never twice in a row): 96 trials per block, 384 in total
(192 match, 192 mismatch; 96 mismatch trials per language). A session takes about
**25 minutes**, with a self-paced break between blocks.

**What the app records** (one row per trial; full list in [`app/README.md`](app/README.md)):
`subject`, `date`, native language and Mandarin ability, block order and position,
condition, audio and video syllable, the response and response time, and
`visual_capture` (mismatch trials: 1 = the participant chose the syllable the face
said, 0 = the syllable the voice said).

## Hypothesis

> *Draft — Belinda and Amber: check and adjust before class.*

**Prediction.** For participants whose native language is English, visual capture on
mismatch trials will be **higher in the Chinese blocks than in the English blocks**.
Reasoning: the auditory categories of non-native syllables are less precise, so the
brain gives relatively more weight to the visual prediction from the lips, and the
face more often determines what is heard.

**Measure.** From each participant's CSV, using only `condition == "AV_mismatch"`
trials:

- `capture_Chinese` = mean of `visual_capture` over trials with `block_language == "Chinese"` (96 trials)
- `capture_English` = mean of `visual_capture` over trials with `block_language == "English"` (96 trials)
- difference `D = capture_Chinese − capture_English`, one value per participant

**Participants included.** Native language "English" (the `native_language` column).
Excluded: files in `data/test/`, `autopilot == 1`, `_INCOMPLETE` sessions, and
participants who report the audio syllable on fewer than 75% of `AV_match` trials
(`response_matches_audio`), since they were probably not attending or could not hear.

**Test.** Paired t-test (two-sided, α = 0.05) comparing `capture_Chinese` with
`capture_English` across participants. Because the class sample will be small, we
also report a Wilcoxon signed-rank test on `D`.

- **Supports the hypothesis:** mean `D` > 0 and p < 0.05.
- **Contradicts it:** mean `D` < 0 and p < 0.05 (more visual capture for English).
- p ≥ 0.05: no evidence for a difference between languages.

**Exploratory (not part of the main test).** Participants who are native Mandarin
speakers may show the reverse pattern (`D` < 0); we will describe them separately.
We will also report visual capture for each syllable pair, because the pairs differ
in how visible their contrast is on the lips.

## How to run the app

You need Python 3 (no extra packages), Chrome, Edge or Safari, and the GitHub CLI
(`gh`) signed in with a class account (as for the Mooney task). Use headphones.

1. Open a terminal in the `app/` folder.
2. Once per computer, check the upload: `py run_experiment.py --check`
   (macOS: `python3 run_experiment.py --check`). It should end with **All set**.
3. Run `py run_experiment.py` (macOS: `python3 run_experiment.py`).
4. The experiment opens in your browser. Enter a participant code (P01, P02, …,
   never a real name), native language and Mandarin ability, and follow the
   instructions on screen.
5. The responses are saved in [`data/`](data/) after every trial as
   `McGurk_<code>_<YYYY-MM-DD>_<HH-MM-SS>.csv`. At the end of the session the file is
   **uploaded automatically** to `multi-language-mcgurk/data/` on this branch; the last
   screen says *Uploaded to GitHub* or *Not uploaded* with the reason. **Esc** stops
   early (the file is then marked `_INCOMPLETE` and still uploaded).
6. If an upload failed (for example, no internet), the file stays on the computer.
   Upload it later with `py run_experiment.py --upload`.
7. When you're done, press Ctrl+C in the terminal to stop.

Test runs (`index.html?auto=1&reps=1`, or any run with fewer than 24 repeats) are
uploaded to `data/test/` instead, so they never mix with real participants.
