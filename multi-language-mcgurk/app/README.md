# multi-language-mcgurk: app

## Run

```
py run_experiment.py        # Windows
python3 run_experiment.py   # macOS
```

This starts a small local web server (Python standard library only), opens
`index.html` in the browser, and saves data to `../data/`. Leave the terminal open
during the session; Ctrl+C stops it.

Opening `index.html` directly (double-click) also works, but then the CSV goes to
the browser's Downloads folder instead of `../data/`.

URL options, added after `index.html` in the address bar:
- `?reps=40`: 40 repeats per trial type (160 trials per block, about 37 min). Default 24.
- `?auto=1&reps=1`: a short, silent, self-answering test run. Marked `autopilot=1`
  in the data. Not real data: delete these files.

## Files

| File | What it is |
|---|---|
| `run_experiment.py` | Launcher: serves the app and writes the CSV into `../data/` |
| `index.html` | The experiment (screens, trial order, responses, data) |
| `stimuli/*.mp4` | The 16 audiovisual clips (4 per syllable pair) |
| `stimuli/stimuli.js`, `stimuli.json` | List of clips and their conditions |
| `stimuli/onset_check.png` | Detected speech onset in each raw recording |
| `tools/build_stimuli.py` | Script that made the clips from the raw recordings |

## Trial

Fixation cross (0.4–0.7 s) → 1.6 s video → "What sound is presented here?" →
← left / → right (or click) → 0.3 s blank. The left/right side of the two options is
random per block and fixed within it.

## Data columns (one row per trial)

| Column | Meaning |
|---|---|
| `participant_id`, `native_language`, `mandarin_ability` | Entered at the start |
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
| `reps_per_type`, `autopilot`, `time` | Session settings and timestamp |

## How the clips were made

`tools/build_stimuli.py` takes the 8 raw recordings (ba, ga, la, pa, ni, nu, qi, qu;
not stored here) and:

1. finds the acoustic speech onset in each recording,
2. cuts a 1.6 s window starting 0.6 s before the onset (lips move before the voice),
3. for mismatch clips, puts the audio of one syllable on the video of the other,
   aligned so the dubbed audio starts exactly where the face's own audio started,
4. makes all clips 960×320 and equally loud.

Rebuild (needs ffmpeg): `py tools/build_stimuli.py --ffmpeg <ffmpeg.exe> --src <folder with the raw .mov files>`
