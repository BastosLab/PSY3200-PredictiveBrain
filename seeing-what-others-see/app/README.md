# How to run the experiment

Seeing Shapes in Noise is a web page. There is nothing to install.

Live version: https://barockct.github.io/shapes-in-noise/?probe=2
Open it in Chrome, Edge or Safari on a laptop. Sit about an arm's length from the screen and do not zoom the page. A full session is 8 rounds and takes about 10 to 12 minutes.

Run it on your own computer: open index.html in Chrome (double-click it) and add ?probe=2 to the end of the address for the full design. This copy saves to the same Google Sheet as the live version, so a finished session is uploaded to data/ automatically. If you are only testing, type a participant code that starts with TEST so your session is not counted.

Options added to the end of the address:
- ?probe=2 adds trials where the message image is asked about an object the message never named (needed for H2).
- ?blocks=1 runs a single round, for testing.
- ?auto=1&blocks=1 lets the computer answer for you, for testing only.
- Combine with &, for example ?probe=2&blocks=1.

Participant codes starting with TEST or AUTO_ are ignored by the analysis.

How data gets into data/: each finished session is saved to a private Google Sheet by collector.gs. github_sync.gs runs every 5 minutes inside the same Google project and uploads every session that is not on GitHub yet to seeing-what-others-see/data/ on this branch, as two files per participant named PSY3200_Final_<participant_id>_<date-time>_trials.csv and ..._questions.csv. The subject column is participant_id and the date column is timestamp. Codes starting with TEST, AUTO_ or SIM are not uploaded, and people who chose to remove their data are never saved. The GitHub token is kept in the Google project's private settings (Script properties, GITHUB_TOKEN) and is not in this repository. If an upload ever fails, split_sheet_export.py does the same job by hand: py -3.12 split_sheet_export.py INPUT_FOLDER ../data

Files: index.html (the experiment), stimuli/ (the black and white images and manifest.js), make_stimuli_web.py (builds the images from photos; the original photos are not included), collector.gs (Google Apps Script that receives finished sessions), github_sync.gs (more Google Apps Script: every 5 minutes it uploads each finished session to data/ on this branch), split_sheet_export.py (manual backup that turns a Sheet export into the same per-participant files), analyze.py (runs the planned tests), sim_data.py (makes simulated data to test the analysis), requirements.txt.

Test the analysis: py -3.12 -m pip install -r requirements.txt, then py -3.12 sim_data.py sim_data --n 24, then py -3.12 analyze.py sim_data --out analysis --include-test.
