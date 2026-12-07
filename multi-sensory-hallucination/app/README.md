# multi-sensory-hallucination: app

| File | What it is |
|---|---|
| `mh_task.py` | the task (tkinter + pygame window) |
| `mh_core.py` | trial schedules, calibration staircases, data file, simulated participant; design settings are at the top |
| `analyze_mh.py` | visual vs auditory correlation, figures and summary |
| `simulate_class.py` | simulated class, to test the analysis |
| `web/index.html` | the same task as a web page |
| `requirements.txt` | Python packages |

Install once, then run from this folder:

```bash
pip3 install -r requirements.txt
```

```bash
python3 mh_task.py
```

Options:

```bash
python3 mh_task.py --participant P01 --order visual
```

```bash
python3 mh_task.py --short
```

```bash
python3 mh_task.py --autopilot --short --speed 10
```

`--participant` sets the ID (default: random), `--order` puts that block first (default:
random), `--short` is an 8-minute demo, and `--autopilot` lets a simulated participant answer, for
testing. Keys: → yes, ← no, SPACE continue, ESC quit (asks first).

Real sessions save to `../data/`; `--short` and `--autopilot` save to `../data/test/`.

Analysis and simulation:

```bash
python3 analyze_mh.py
```

```bash
python3 simulate_class.py --write 30 --rho 0.6
```

```bash
python3 analyze_mh.py --data ../data/sim --tag mh_SIM_
```

Figures, a per-participant table and a summary go to `../analysis/`.
