# mglo: multisensory global-local oddball

Final project for PSY 3200, The Predictive Brain (Vanderbilt, Fall 2026).

**Team:** Lucas

| Folder | What goes in it |
|---|---|
| [`app/`](app/) | The task: `mGLO_task.py` and the `web/` folder it shows in the browser |
| [`data/`](data/) | One CSV file per session, saved by the task |

## The question

The brain predicts what comes next, and a prediction error is the response to a surprise. This task asks
whether we predict **across the senses**. If you expect a dog *with* a bark, is a cat picture with a bark
surprising? Is a missing sound (an **omission**) surprising, even though nothing happens? Is a "cat + bark"
mismatch more surprising than a missing sound?

It is a human version of the monkey **mGLO** task (multisensory global-local oddball).

## Hypotheses

**Dependent measures.** Deviant detection is measured on deviant trials as accuracy (the proportion of J
responses, `correct`) and as response time from the onset of the third item (`rt_ms_from_stim3`, correct trials
only). Habituation trials are excluded from all analyses. Each measure is averaged per participant and condition,
and conditions are compared within subjects with paired t-tests (two-tailed, α = .05).

**H1: Prediction errors summate across modalities.** If visual and auditory predictions are generated and
violated independently, a deviant that violates both modalities should produce a larger prediction error than a
deviant that violates only one. In the audiovisual blocks (1 and 2), bimodal substitutions (block 1: cat+meow;
block 2: dog+bark) are therefore predicted to be detected with higher accuracy and shorter response times than
unimodal substitutions (block 1: dog+meow and cat+bark; block 2: cat+bark and dog+meow, averaged).

**H2: Substitutions are more salient than omissions.** A substitution delivers sensory input that contradicts the
prediction, whereas an omission violates the prediction with no input at all. Substitutions are therefore
predicted to be detected with higher accuracy and shorter response times than omissions of the same modality:

- in the unimodal blocks (3–6), the swapped stimulus vs *nothing*;
- in the audiovisual blocks, a swapped sound vs a missing sound (block 1: dog+meow vs dog only; block 2:
  cat+bark vs cat only) and a swapped picture vs a missing picture (block 1: cat+bark vs bark only; block 2:
  dog+meow vs meow only).

A null result, with omissions detected as readily as substitutions, would indicate a strong top-down prediction
that does not depend on contradicting sensory input.

**H3: Visual input generates an auditory prediction.** If the brain binds the picture and the sound into a single
multisensory expectation, the visual stimulus should itself predict the sound. An omitted sound accompanied by
the expected picture (block 1: dog only; block 2: cat only) is therefore predicted to be detected with higher
accuracy and shorter response times than an omitted sound in the auditory-only blocks (block 5 or 6: *nothing*).
In both comparisons the deviant differs from its standard only by the absent sound, so the physical change is
held constant and any difference reflects the predictive context.

## What a participant does

Each trial shows a dog or cat **picture** and/or plays a **bark** or **meow**, three times in a row. Each item is
on for 450 ms, and the items start 900 ms apart. After the third item the participant answers:

- **F** = the same as the block's normal correct sequence
- **J** = the picture, the sound, or both were different or missing

Two answer boxes under the picture turn dark when an answer is allowed. The task waits for F or J. The chosen box
lights up blue, and the dot turns green (correct) or red (wrong).

There are six blocks. Each participant does every block once, in a new random order. Each block starts with 20
trials of the normal sequence. After those, the third item is sometimes different or missing.

| Block | Normal sequence (standard) | Deviants (10 trials each) |
|---|---|---|
| 1 Dog + bark | dog+bark ×3 (140 trials) | third item: dog+meow, cat+bark, cat+meow, dog only, bark only, nothing |
| 2 Cat + meow | cat+meow ×3 (140 trials) | third item: cat+bark, dog+meow, dog+bark, cat only, meow only, nothing |
| 3 Dog picture only | dog ×3 (46 trials) | cat, nothing |
| 4 Cat picture only | cat ×3 (46 trials) | dog, nothing |
| 5 Bark only | bark ×3 (46 trials) | meow, nothing |
| 6 Meow only | meow ×3 (46 trials) | bark, nothing |

Everyone does the full session: 664 trials, about **40 minutes**.

## How to run it

You need **Python 3.9 or newer** (no extra packages), **Google Chrome**, sound (headphones are best) and a keyboard.
To upload the data you also need the GitHub CLI (`gh`), signed in. This is the same setup as the Mooney task.

**Get the app:** download this branch (`git clone -b final-mglo https://github.com/BastosLab/PSY3200-PredictiveBrain.git`,
or ask Claude Code to do it) into a new folder, not inside the Mooney task folder.

**Once, before your first session**, check that the upload will work:

```
cd mglo/app
python3 mGLO_task.py --check
```

It signs you in to GitHub if needed and checks that you can upload to this repository. It ends with **All set**.
If macOS asks whether `gh` may use your keychain, click **Always Allow**, so the upload at the end of the session
doesn't ask again. Then run the task:

```
python3 mGLO_task.py
```

On Windows, type `py` instead of `python3` (here and below). Chrome opens the start page. If it doesn't, copy the address printed in the
terminal (like `http://localhost:8000/`) into Chrome.

1. Type a participant ID (e.g. `P01`; **never your real name**, because this repository is public) and click
   **Start**. A sound check plays a bark and a meow (P plays them again); press **SPACE** once you hear them clearly.
2. Each block starts with a **New block** page that plays the block's correct sequence (**R** plays it again). Press **SPACE** to begin the block.
3. Keep your eyes on the dot and answer each trial with **F** or **J**. **ESC** stops the task; everything
   recorded so far is kept.
4. Leave the terminal open and the tab open until the page says **Uploaded to GitHub** (or why not). The program
   then stops by itself.

Options: `--participant P01` (fills in the ID), `--no-browser`, `--port 9000`, `--no-upload`, `--check`, `--upload`.
For testing only: `--scale 0.2` (fewer trials), `--blocks 1 3` (only these blocks, in this order) and `--twice`
(blocks again in mirror order). See `python3 mGLO_task.py --help`.

## The data

The data are saved after every trial to `mglo/data/mGLO_task_<ID>_<date>_<time>.csv` on the participant's
computer. At the end of the session the file is uploaded to this branch with the participant's own GitHub login:

- full sessions (664 trials) go to [`mglo/data/`](data/);
- test runs and sessions stopped early go to `mglo/data/practice/`.

**At the end of the session, stay at the computer until the page says "Uploaded to GitHub".** If you skipped
`--check`, macOS may show a pop-up asking whether `gh` may use your keychain (the saved GitHub sign-in): click
**Always Allow**. If nobody answers it, the upload gives up after about a minute.

If the upload fails (no internet, not signed in), the file is safe on the computer. Upload it later with:

```
python3 mGLO_task.py --upload
```

This uploads every file in `mglo/data/` that isn't on GitHub yet. Files already uploaded are skipped.

Each file has one row per trial:

| Column | Meaning |
|---|---|
| participant | participant ID (e.g. P01) |
| block_order, block, block_name | position in the session, block number (1-6) and name |
| trial | trial number within the block |
| habituation | True for the first 20 trials of each block (always the normal sequence) |
| condition, sequence | condition number and stimuli (A = dog picture, B = cat picture, X = bark, Y = meow, O = nothing) |
| standard | True if the third item matched the normal sequence |
| response | same (F) or different (J) |
| rt_ms_from_stim3 | reaction time in ms from the third item's onset (for a missing item: from when it would have appeared) |
| correct | True or False |
| focus_lost | True if the participant switched to another window or tab during the trial |
| date | local date and time the trial ended, `YYYY-MM-DD HH:MM:SS` |

## For an AI assistant (Claude Code) running this for a student

- Run `python3 mGLO_task.py --participant <ID>` from `mglo/app/` **as a background process**, because a full
  session lasts about 40 minutes. Wait for it to exit; it exits by itself when the session ends.
- **Before the first session, run `python3 mGLO_task.py --check`** from `mglo/app/` with the student at the
  computer. First tell them: macOS may show a pop-up asking whether `gh` may use its keychain (the saved GitHub
  sign-in); they should click **Always Allow**. You can't answer that pop-up for them. If it says they are not
  signed in, ask them to run `gh auth login --hostname github.com --web --git-protocol https` in their own
  Terminal window, then run `--check` again. Start the session only after it prints **All set**. If it says they
  cannot upload, they send their GitHub username to the instructor.
- At the end of the session, tell the student to stay until the page says "Uploaded to GitHub".
- If the end screen or terminal says "Not uploaded" (for example "GitHub did not answer in time" because the
  pop-up wasn't answered), the data are still saved in `mglo/data/`. Ask the student to watch for the pop-up and
  run `python3 mGLO_task.py --upload` from `mglo/app/`; it uploads only files that aren't on GitHub yet.
- Use a participant ID (ask the student which one), never their real name. The student does the task themselves
  in Chrome: do not answer for them.
- Don't change the task's code. If Chrome doesn't open, give the student the printed `http://localhost:...`
  address. If the port is busy, the script picks the next free port.
- The data file appears in `mglo/data/` and is uploaded by the task at the end. The page and the terminal say
  "Uploaded to GitHub" or why not. If it failed, fix the cause (`gh auth status`, internet) and run
  `python3 mGLO_task.py --upload`. Don't `git add` data files: they are uploaded through the GitHub API, to the
  `final-mglo` branch only.

## Credits

Stimuli are from Wikimedia Commons:
- dog photo by Picography (CC0);
- cat photo via pixnio (CC0);
- dog bark by Amada44 (CC BY-SA 3.0);
- cat meow "Silas" by Dan Crosby (CC BY-SA 3.0).

The pictures were cropped and the sounds shortened. See [`app/web/stimuli/CREDITS.txt`](app/web/stimuli/CREDITS.txt).
