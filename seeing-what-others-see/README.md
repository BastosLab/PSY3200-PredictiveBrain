# Seeing What Others See: Can Social Consensus Create a Percept?

PSY 3200, The Predictive Brain (Vanderbilt), final project by Barock Tesfaye and Ge-Ho.
Instructor: Prof. André Bastos. Generative AI (Claude) helped build the web page, the analysis code and the write-ups, as the course allows with disclosure.

**Live experiment (participants use this link):** https://barockct.github.io/shapes-in-noise/
If you are a possible participant, please take part before reading the rest of this page, because it explains the aim and the deception.

## What it tests

People rate black and white noise patterns that contain no object. Between two rounds of ratings they read a made-up message such as "65% of previous participants saw a cat in this image." Does the same image then look like a cat (a new expectation, or prior, changing the percept, as predictive processing says), or do people just say "yes" more (a response bias or conformity)? The design combines the class Mooney task with Asch-style conformity.

Full plain-language write-up: [Experiment_Summary.docx](Experiment_Summary.docx).

## Design in short

- 8 rounds. Each of 4 objects (cat, bicycle, umbrella, bird) is asked about in 2 rounds.
- Each round: 12 "before" trials, a 3-second message screen, then the same 12 trials again ("after"). 25 rows per round, 200 per session, about 10 minutes.
- The 12 trials per phase: 4 on the message image, 4 on control no-object images (no message), 4 on real-object photos turned black and white.
- Ratings 1 to 4 (Confident No to Confident Yes); 3 and 4 count as yes. Reaction time is recorded.
- The message percentage comes in four levels (about 15%, 40%, 65%, 90%). Every no-object image has one fixed percentage that all participants see. After the message, that percentage is shown as a note under the image on the message-image trials in the "after" phase.

## Hypotheses

Unit of analysis: the participant (`participant_id`), one number per person per condition. Four tests, so alpha = .05 / 4 = .0125. All tests are two-sided. Each hypothesis predicts a direction, and a result only supports it if the effect is in the predicted direction and p < .0125. Rows from participant codes starting with TEST, AUTO_ or SIM, and from participants who chose to remove their data, are left out. Files in data/test/ and data/practice/ are not used.

Yes = 1 when `response` is 3 or 4, otherwise 0. Percent yes is computed separately for the pre phase and the post phase (`trial_type` = pre or post), pooled over all trials in the phase (the same as averaging the 8 blocks, because every block has the same number of trials). Change = post minus pre, in percentage points.

H1. The message raises yes answers on the message image more than on control images.
- Measure: change in percent yes for `condition` = message and for `condition` = control.
- Test: paired t-test of message change versus control change across participants (Wilcoxon signed-rank as a backup).
- Supports: message change larger than control change, p < .0125. Contradicts: no difference, or controls rise as much.

H2. The rise is specific to the object named in the message.
- Measure: change in percent yes on message-image trials, split by `probe` = claimed versus unclaimed. This needs the link with ?probe=2.
- Test: paired t-test of claimed versus unclaimed change.
- Supports: claimed rise larger, p < .0125. Contradicts: both rise equally (a general habit of saying yes).

H3. The signal-detection criterion drops more for message images than for control images.
- Measure: hit rate from `condition` = signal. False-alarm rate from message trials and control trials separately. Correction: add 0.5 to each count and 1 to each total. Criterion c = -(z(hit) + z(false alarm)) / 2. Shift = post minus pre.
- Test: paired t-test of the message shift versus the control shift.
- Supports: criterion drops more for message, p < .0125. Contradicts: no difference.

H4. A bigger percentage gives a bigger rise (dose-response).
- Measure: for each participant, the slope of the message-image change in percent yes against `claimed_percent` across the 8 rounds (change per 10 points).
- Test: one-sample t-test of the slopes against 0 (the primary test). The comparison with control-image slopes is reported as a secondary check and is not counted in the alpha correction.
- Supports: slope above 0, p < .0125. Contradicts: a flat slope (the same rise at 15% and 90%).

## Files

| File | What it is |
|---|---|
| `app/index.html` | The experiment (one file; open it in a browser). It saves finished sessions to our Google Sheet, and from there they are uploaded to `data/` automatically. |
| `app/stimuli/` | The black and white images and `manifest.js` (which image is which and its fixed percentage). |
| `app/collector.gs` | Google Apps Script that receives each finished session and writes it to a Google Sheet. |
| `app/make_stimuli_web.py` | Builds the images from photos (the original photos are not included). |
| `app/analyze.py` | Runs the planned tests on the exported data and makes the figures. |
| `app/sim_data.py` | Makes simulated participants to test the analysis. |
| `data/` | Exported data from the live run (added after collection). |
| `Experiment_Summary.docx` | Plain-language summary of the design and hypotheses. |

## Try it locally

Open `app/index.html` in Chrome (double-click it). Add `?blocks=1` to the address for a one-round test, or `?auto=1&blocks=1` to have the computer answer for you. A full session is 8 rounds, about 10 minutes. This copy saves to the same Google Sheet as the live version, so a finished session is uploaded to data/ automatically. If you are only testing, type a participant code that starts with TEST so it is not counted. The live version used for collection is https://barockct.github.io/shapes-in-noise/ .

To test the analysis:

```bash
python3 -m pip install -r requirements.txt
cd app
python3 sim_data.py sim_data --n 24
python3 analyze.py sim_data --out analysis --include-test
```

(On Windows type `py -3.12` instead of `python3`.)

## Data and privacy

No names or emails are collected, only a random code. Participants consent first, are told at the end that the percentages were made up, and can choose to remove their data. Finished sessions are uploaded to data/ automatically (see app/README.md), as files named with the random participant code and the date.

## Known limits

Classmates know the theory and may guess the aim (demand effects). A yes on a no-object image cannot alone prove perception. A web page does not control the screen or viewing distance. The image settings have only been checked in a small pilot.
