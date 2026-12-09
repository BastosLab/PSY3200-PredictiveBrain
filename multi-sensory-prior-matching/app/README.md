# multi-sensory-prior-matching: app

A browser experiment (`index.html`) plus a tiny local server (`serve.py`) that saves the data.

## Run it

You need Python 3.9 or newer. In a terminal, from this `app/` folder:

```
python3 serve.py        # Windows: py serve.py
```

Your browser opens the app. Turn the sound on and use headphones. Click **Begin**; the rest runs on its own.
Data are written to [`../data/`](../data/) (one CSV per session, updated after every block) and, when the session ends,
uploaded automatically to `multi-sensory-prior-matching/data/` on branch `final-multi-sensory-prior-matching`
with the GitHub CLI. Before the first session: install [`gh`](https://cli.github.com), sign in with a class account
(`gh auth login`) and run `python3 serve.py --check`. If an upload fails (e.g. no internet) the file stays in `data/`;
send it later with `python3 serve.py --upload`.

Opening `index.html` directly also works, but then the data are downloaded as a file at the end
and you must move it into `data/` yourself.

Settings for the researcher are under **Researcher settings** on the start screen, or in the link:
`?session=pilot` (3 blocks), `?session=full` (15 blocks), `&order=up`, `&practice=0`, `&catch=0`, `&pid=JadeNoh`.

## Files

| File | What it is |
|---|---|
| `index.html` | The whole experiment (stimuli, sounds, task, results screen) |
| `serve.py` | Local server that saves each session's CSV into `../data/` and uploads it to GitHub (`--upload`, `--check`) |
| `extract_stimuli.py` | Unpacks the stimuli embedded in `index.html` into `stimuli/` |
| `make_templates.py` | Processes `stimuli/originals/` into the 160x160 face and ball templates (reconstruction; `--fit` re-estimates the crop boxes) |
| `make_speech_clips.py` | Cuts the four 1.5 s speech clips from `stimuli/originals/speech/` (reconstruction) |
| `stimuli/` | The face and ball templates and speech clips as plain files (see its README) |
