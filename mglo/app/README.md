# mglo: app

The mGLO task. It needs only Python 3.9 or newer (no extra packages) and Google Chrome.

```
python3 mGLO_task.py
```

(Windows: `py mGLO_task.py`.) This opens the task in the browser and saves the data to `../data/`.

- `mGLO_task.py` starts a small local web server, opens the browser and saves the CSV after every trial.
- `web/index.html` is the task itself. `web/stimuli.js` holds the pictures and sounds, and `web/stimuli/` the
  original files and their licenses.

See [`../README.md`](../README.md) for the task design, the options and the data columns.
