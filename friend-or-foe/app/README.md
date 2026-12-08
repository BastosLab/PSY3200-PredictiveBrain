# friend-or-foe: app

The whole experiment is in this folder as readable Python source:

| File | What it is |
|---|---|
| `advisor_task.py` | The experiment: instructions, block and trial schedule (`make_block`), screens, Sam and the symbols (drawn in code), belief questions, saving the data |
| `github_upload.py` | Automatic upload of the data files to GitHub at the end of every session |

## Stimuli
There are no picture, sound or video files. Every stimulus is drawn by the code on a tkinter canvas: the circle and the square (`symbol()` in `advisor_task.py`) and Sam, the advisor with the speech bubble and the tick or cross (`sam()`). So the code that creates the stimuli is `advisor_task.py` itself, and there are no original files to include.

## How to run
You need Python 3 with tkinter (included with the python.org and Anaconda installers). Nothing else needs installing for the task itself.

```bash
cd friend-or-foe/app
python3 advisor_task.py                        # asks for a participant code (P01, P02, ...)
python3 advisor_task.py --participant P01      # skips the code screen
python3 advisor_task.py --trials 12 --practice 4   # short test run
python3 advisor_task.py --autopilot --speed 40     # random answers, very fast (never uploaded)
```

Type the participant code (never a real name, because the repository is public), then follow the screen. Keys: ← / → choose, SPACE continues, ESC quits (asks first; the data so far are kept and uploaded).

## Data and automatic upload
Every trial is written the moment it ends to `friend-or-foe/data/AdvisorTask_<subject>_<YYYY-MM-DD>_<HH-MM-SS>.csv`, and the belief answers to the matching `..._probes.csv`. Every row has a `subject` column and a `date` column (and a `timestamp`).

**At the end of every session, and when the task is quit, the files are uploaded automatically** to `friend-or-foe/data/` on the branch `final-friend-or-foe` of the class repository, with no manual steps. The last screen says "Uploaded to GitHub." or says why it could not upload; a file that could not be sent stays in `data/` and is sent at the end of the next session. Test runs with `--autopilot` are never uploaded.

The upload uses the GitHub CLI (`gh`), signed in with `gh auth login` and with access to the class repository (the same setup as for the class data). It sends each file with a normal GitHub commit under the participant's own login, and never duplicates a file.

Design details are in the [project README](../README.md).
