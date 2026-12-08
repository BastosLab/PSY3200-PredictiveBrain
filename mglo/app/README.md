# mglo: app

The mGLO task. It needs only Python 3.9 or newer (no extra packages) and Google Chrome.

```
python3 mGLO_task.py --check    # once, before the first session: GitHub sign-in and upload check
python3 mGLO_task.py
```

(Windows: `py` instead of `python3`.) This opens the task in the browser, saves the data to `../data/` and uploads
them to GitHub at the end.

- `mGLO_task.py` starts a small local web server, opens the browser and saves the CSV after every trial.
- `web/index.html` is the task itself. `web/stimuli.js` holds the pictures and sounds, and `web/stimuli/` the
  original files and their licenses (`web/stimuli/CREDITS.txt`).
- `make_stimuli_js.py` builds `web/stimuli.js` from the files in `web/stimuli/`. Run `python3 make_stimuli_js.py`
  after replacing a file there (`--check` only checks that `web/stimuli.js` is up to date).

See [`../README.md`](../README.md) for the task design, the options and the data columns.
