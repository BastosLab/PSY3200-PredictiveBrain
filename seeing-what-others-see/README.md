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
- Ratings 1 to 4 (definitely no to definitely yes); 3 and 4 count as yes. Reaction time is recorded.
- The message percentage comes in four levels (about 15%, 40%, 65%, 90%). Every no-object image has one fixed percentage that all participants see. After the message, that percentage is shown as a note under the image on the message-image trials in the "after" phase.

## Hypotheses (written before data collection)

- **H1.** The message raises yes answers on the message image more than on control images.
- **H2.** The rise is specific to the object named in the message (needs `?probe=2` in the address).
- **H3.** The signal-detection criterion drops more for message images than for control images.
- **H4.** A bigger percentage gives a bigger rise (dose-response).

Four tests, so Bonferroni alpha = .05 / 4 = .0125. The unit of analysis is the participant.

## Files

| File | What it is |
|---|---|
| `app/index.html` | The experiment (one file; open it in a browser). In this copy the online collector address is empty, so at the end the page offers two CSV downloads instead of saving to our Sheet. |
| `app/stimuli/` | The black and white images and `manifest.js` (which image is which and its fixed percentage). |
| `app/collector.gs` | Google Apps Script that receives each finished session and writes it to a Google Sheet. |
| `app/make_stimuli_web.py` | Builds the images from photos (the original photos are not included). |
| `app/analyze.py` | Runs the planned tests on the exported data and makes the figures. |
| `app/sim_data.py` | Makes simulated participants to test the analysis. |
| `data/` | Exported data from the live run (added after collection). |
| `Experiment_Summary.docx` | Plain-language summary of the design and hypotheses. |

## Try it locally

Open `app/index.html` in Chrome (double-click it). Add `?blocks=1` to the address for a one-round test, or `?auto=1&blocks=1` to have the computer answer for you. A full session is 8 rounds, about 10 minutes. The live version used for collection is https://barockct.github.io/shapes-in-noise/ .

To test the analysis:

```bash
python3 -m pip install -r requirements.txt
cd app
python3 sim_data.py sim_data --n 24
python3 analyze.py sim_data --out analysis --include-test
```

(On Windows type `py -3.12` instead of `python3`.)

## Data and privacy

No names or emails are collected, only a random code. Participants consent first, are told at the end that the percentages were made up, and can choose to remove their data. Real data are not in this repository.

## Known limits

Classmates know the theory and may guess the aim (demand effects). A yes on a no-object image cannot alone prove perception. A web page does not control the screen or viewing distance. The image settings have only been checked in a small pilot.
