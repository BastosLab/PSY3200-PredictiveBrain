# Final projects

Each team's app lives on its own branch, in a folder named after its project ID:
`<projectID>/app/` for the app and `<projectID>/data/` for the data it collects.

| Project ID | Team | Branch |
|---|---|---|
| `mglo` | Lucas | [final-mglo](https://github.com/BastosLab/PSY3200-PredictiveBrain/tree/final-mglo/mglo) |
| `seeing-what-others-see` | Barock, Ge-Ho | [final-seeing-what-others-see](https://github.com/BastosLab/PSY3200-PredictiveBrain/tree/final-seeing-what-others-see/seeing-what-others-see) |
| `multi-language-mcgurk` | Belinda, Amber | [final-multi-language-mcgurk](https://github.com/BastosLab/PSY3200-PredictiveBrain/tree/final-multi-language-mcgurk/multi-language-mcgurk) |
| `friend-or-foe` | Jade, June | [final-friend-or-foe](https://github.com/BastosLab/PSY3200-PredictiveBrain/tree/final-friend-or-foe/friend-or-foe) |
| `multi-sensory-hallucination` | Ingrid, Cristina | [final-multi-sensory-hallucination](https://github.com/BastosLab/PSY3200-PredictiveBrain/tree/final-multi-sensory-hallucination/multi-sensory-hallucination) |
| `multi-sensory-prior-matching` | Isaiah, Leia | [final-multi-sensory-prior-matching](https://github.com/BastosLab/PSY3200-PredictiveBrain/tree/final-multi-sensory-prior-matching/multi-sensory-prior-matching) |

## Review before data collection

Before data collection starts, André and Ishan review each project with its team:

1. **The full experiment design:** what participants see and do, the conditions, the number of trials, how long a
   session takes, and what the app records.
2. **The hypothesis:** a precise hypothesis that you will test on the data you collect. Write it in your project's
   `README.md`, stating:
   - what you predict, and in which direction (for example "higher X in condition A than in condition B");
   - which measure from your data file you will use (which columns, and how you compute it);
   - which statistical test you will run, and what result would support or contradict your hypothesis.

Small tweaks or changes to the design or the app can be made during class, with André's and Ishan's help.

## Requirements for every project

1. **Full original source code is in the repository**, in `<projectID>/app/` on your branch:
   - all the code that runs the experiment, as readable source files (a browser-based task is fine);
   - the code that created your stimuli (pictures, sounds, videos), plus the original files it started from;
   - `app/README.md` saying how to run the experiment.
2. **Data are pushed to GitHub automatically.** At the end of every session the app uploads the data file to
   `<projectID>/data/` on branch `final-<projectID>`, with no manual steps.
   - The file name includes the subject's name or code and the date, e.g. `<Task>_<subject>_<YYYY-MM-DD>_<HH-MM-SS>.csv`.
   - Every row of the file has a `subject` column and a `date` (or timestamp) column.

Notes on the upload:

- Use the GitHub CLI (`gh`), which you set up for the Mooney task. The mglo app already does this: see `upload()`
  in [`mglo/app/mGLO_task.py`](https://github.com/BastosLab/PSY3200-PredictiveBrain/blob/final-mglo/mglo/app/mGLO_task.py).
- If the upload fails (for example, no internet), the file must stay saved on the computer, with a way to upload it later.
- Run sessions on a computer signed in to GitHub with a class account. If your experiment runs on a website on
  participants' own devices, you need another way to get the data into `data/` automatically: talk to us.

## Status (checked 7 Dec 2026)

All six apps run. Still to do:

| Project | Still needed |
|---|---|
| `friend-or-foe` | Auto-push |
| `multi-sensory-hallucination` | Auto-push |
| `multi-language-mcgurk` | Auto-push; add the raw recordings |
| `multi-sensory-prior-matching` | The code and original files used to make the face and ball images and the speech clips; a date column; auto-push; add `<meta charset="utf-8">` to `index.html` (some symbols show as "Â·") |
| `mglo` | The script that builds `web/stimuli.js` from `web/stimuli/`; a date column |
| `seeing-what-others-see` | Auto-push into `data/` (see the note on websites above); a short `app/README.md` on how to run it |

Test data from the instructors' check are in `data/test/` (mglo: `data/practice/`). Leave them out of your analysis.

## Prompt for Claude Code

Open Claude Code in your project folder and paste this, with your project ID:

> Our project is `<projectID>` on branch `final-<projectID>` of github.com/BastosLab/PSY3200-PredictiveBrain. Get the
> latest version of the branch first. Then make sure the project meets these two requirements, and change only what is
> needed:
> 1. Full original source code in `<projectID>/app/`: all code that runs the experiment as readable source, plus the
>    code that created our stimuli and the original files it used. `app/README.md` says how to run the experiment.
> 2. At the end of every session the app saves the data file to `<projectID>/data/` and uploads it automatically to
>    that same path on branch `final-<projectID>`, using the GitHub CLI (`gh api` with the contents API, as `upload()`
>    in `mglo/app/mGLO_task.py` on branch `final-mglo` does). The file name must contain the subject name or code and
>    the date (e.g. `<Task>_<subject>_<YYYY-MM-DD>_<HH-MM-SS>.csv`), and every row must have a `subject` and a
>    `date`/timestamp column. If the upload fails, keep the local file, show a clear message, and provide a way to
>    upload later (e.g. a `--upload` option). Add `data/**/*.csv` to `.gitignore` so `git pull` doesn't conflict with
>    uploaded files.
>
> Test it with a short session and check that the file appears on GitHub. Then push the code changes to
> `final-<projectID>` and give me the link.
