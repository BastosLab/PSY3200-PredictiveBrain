# multi-language-mcgurk: app

## Run

Needs Python 3 (standard library only), Chrome/Edge/Safari, and the GitHub CLI
(`gh`) signed in with a class account. Open a terminal in this `app/` folder:

```
py run_experiment.py --check   # once per computer: GitHub sign-in and upload access
py run_experiment.py           # run a session
py run_experiment.py --upload  # upload any data files that are not on GitHub yet
```

(macOS: `python3` instead of `py`.)

`run_experiment.py` starts a small local web server, opens `index.html` in the
browser, and saves the participant's CSV in `../data/` after every trial. At the end
of the session (finished, or stopped with Esc) it uploads the file to
`multi-language-mcgurk/data/` on branch `final-multi-language-mcgurk` with
`gh api` (GitHub contents API). The last screen says whether the upload worked. If it
failed, the file stays in `../data/`; `--upload` sends it later. Uploaded files are
listed in `../data/.uploaded`. Leave the terminal open during the session; Ctrl+C
stops it.

Opening `index.html` directly (double-click) also works, but then the CSV goes to
the browser's Downloads folder and is **not** uploaded.

URL options, added after `index.html` in the address bar:
- `?reps=40`: 40 repeats per trial type (160 trials per block, about 37 min). Default 24.
- `?auto=1&reps=1`: a short, silent, self-answering test run, marked `autopilot=1`.
  Test runs (autopilot, or fewer than 24 repeats) are saved and uploaded to
  `data/test/`, never to `data/`.

## Files

| File | What it is |
|---|---|
| `run_experiment.py` | Launcher: serves the app, saves the CSV into `../data/`, uploads it to GitHub |
| `index.html` | The experiment (screens, trial order, responses, data), HTML + JavaScript |
| `stimuli/*.mp4` | The 16 audiovisual clips (4 per syllable pair) |
| `stimuli/stimuli.js`, `stimuli.json` | List of clips and their conditions (made by `build_stimuli.py`) |
| `stimuli/onset_check.png` | Detected speech onset in each raw recording |
| `tools/build_stimuli.py` | Script that made the clips from the raw recordings |
| `tools/raw_recordings/*.mov` | The 8 original iPhone recordings, one per syllable (ba, ga, la, pa, ni, nu, qi, qu) |

## Trial

Fixation cross (0.4–0.7 s) → 1.6 s video → "What sound is presented here?" →
← left / → right (or click) → 0.3 s blank. The left/right side of the two options is
random per block and fixed within it.

## Data

File name: `McGurk_<subject>_<YYYY-MM-DD>_<HH-MM-SS>.csv` (`_INCOMPLETE` added if the
session was stopped early). One row per trial:

| Column | Meaning |
|---|---|
| `subject` | Participant code entered at the start |
| `date` | Session date (YYYY-MM-DD) |
| `native_language`, `mandarin_ability` | Entered at the start |
| `session_start` | Session start, `YYYY-MM-DD_HH-MM-SS` (local time) |
| `block_order`, `block`, `block_pair`, `block_language` | Block order and position |
| `trial_in_block`, `trial_overall` | Trial number |
| `condition` | `AV_match` or `AV_mismatch` |
| `subtype` | `match`, `mcgurk_A1V2` (audio = 1st, video = 2nd syllable) or `reverse_A2V1` |
| `audio_syllable`, `video_syllable`, `stimulus_file` | What was heard and seen |
| `left_option`, `right_option`, `response`, `response_side` | The answer |
| `rt_ms` | Response time from the question appearing |
| `response_matches_audio`, `response_matches_video` | 1/0 |
| `visual_capture` | Mismatch trials only: 1 = answered what the face said |
| `fixation_ms`, `video_ms`, `playback_error` | Timing checks (`playback_error` should be empty) |
| `reps_per_type`, `autopilot` | Session settings |
| `time` | Timestamp of the response (UTC, ISO 8601) |

## How the clips were made

`tools/build_stimuli.py` takes the 8 raw recordings in `tools/raw_recordings/` and:

1. finds the acoustic speech onset in each recording,
2. cuts a 1.6 s window starting 0.6 s before the onset (lips move before the voice),
3. for mismatch clips, puts the audio of one syllable on the video of the other,
   aligned so the dubbed audio starts exactly where the face's own audio started,
4. makes all clips 960×320 and equally loud.

Rebuild (needs numpy, scipy, matplotlib and ffmpeg; `py -m pip install imageio-ffmpeg`
provides ffmpeg):

```
py tools/build_stimuli.py
```

Rebuilding gives byte-identical clips to the ones in `stimuli/`.
