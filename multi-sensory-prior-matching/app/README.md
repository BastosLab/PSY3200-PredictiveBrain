# multi-sensory-prior-matching: app

A browser experiment (`index.html`) plus a tiny local server (`serve.py`) that saves the data.

## Run it

You need Python 3.9 or newer. In a terminal, from this `app/` folder:

```
python3 serve.py        # Windows: py serve.py
```

Your browser opens the app. Turn the sound on and use headphones. Click **Begin**; the rest runs on its own.
Data are written to [`../data/`](../data/) (one CSV per session, updated after every block).

Opening `index.html` directly also works, but then the data are downloaded as a file at the end
and you must move it into `data/` yourself.

Settings for the researcher are under **Researcher settings** on the start screen, or in the link:
`?session=pilot` (3 blocks), `?session=full` (15 blocks), `&order=up`, `&practice=0`, `&catch=0`, `&pid=P01`.

## Files

| File | What it is |
|---|---|
| `index.html` | The whole experiment (stimuli, sounds, task, results screen) |
| `serve.py` | Local server that saves each session's CSV into `../data/` |
