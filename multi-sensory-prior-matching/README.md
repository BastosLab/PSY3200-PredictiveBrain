# multi-sensory-prior-matching

Final project for PSY 3200, The Predictive Brain (Vanderbilt, Fall 2026).

**Team:** Isaiah, Leia

| Folder | What goes in it |
|---|---|
| [`app/`](app/) | All the code and files needed to run the app |
| [`data/`](data/) | Data the app collects (CSV files) |

## Question

Do voices make us see faces? A sound that usually goes with a category (human speech goes with a face,
a bouncing ball goes with a ball) may act as a prior that changes what people report seeing in noisy images,
and the pull of that prior should depend on how reliable the image is.

- **H1:** at high noise, answers are pulled toward the category the sound predicts.
- **H2:** at low noise the image is reliable enough to overcome the expectation (sound x noise interaction).
- **Alternative:** the pull is the same at every noise level (a fixed bias), or any sound has the same effect whatever its category.

Related work: Powers, Mathys & Corlett (2017), *Science* 357, 596-600; Files, Auer & Bernstein (2013), *Front Hum Neurosci* 7, 371.

## What a participant does

Each trial: a fixation cross (0.5 s), then a noisy grayscale photo of a face or a ball with a sound (0.5 s),
then a two-choice answer: **Face** (left arrow) or **Ball** (right arrow). Guess if unsure.

- Sounds: speech (predicts face), bouncing ball (predicts ball), control tone (predicts nothing).
  When a sound is informative it matches the image on 3 of 4 trials and conflicts on 1 of 4.
- Blocks: the full experiment is **15 blocks of 80 trials** (1,200 trials, about 48 min). Five blocks start with the note
  "This is a face block", five with "This is a ball block", and five have no note (the note is a hint, not always right).
  In each group of five:
  - 2 blocks with **75% images of the labeled category** (the other 25% split equally between the other category and noise-only images);
  - 2 blocks with **75% images of the other category** (the other 25% split between the labeled category and noise-only images);
  - 1 block with the usual mix (40% faces, 40% balls, 20% noise-only).
  In the unlabeled group the four 75% blocks are two face-heavy and two ball-heavy.
  Block order is random; each noise level occurs in 5 blocks, spread over the block types.
- Noise: three fixed levels, the same for every participant (low 0.25, medium 0.5, high 0.75, as `noise_sigma`), one per block.
  The **pilot** is 3 unlabeled random-mix blocks, one per noise level (240 trials, about 10 min). A short practice with feedback comes first.
- After one click on **Begin** everything runs on its own, with rest breaks between blocks.

## How to run

```
cd multi-sensory-prior-matching/app
python3 serve.py        # Windows: py serve.py
```

The app opens in your browser and saves one CSV per session into `data/` (named `PriorMatching_<subject>_<YYYY-MM-DD>_<HH-MM-SS>.csv`)
and, when the session ends, uploads it to `multi-sensory-prior-matching/data/` on branch `final-multi-sensory-prior-matching`
with the GitHub CLI (`gh`; sign in first with `gh auth login`, check with `python3 serve.py --check`).
If the upload fails the file stays in `data/`; send it later with `python3 serve.py --upload`. Details are in [`app/README.md`](app/README.md).
The app requires the participant's name before it starts (it goes in the file name and the `subject` column). Test runs go in `data/test/`.

## Data columns

`subject, date, session, block, block_label, block_mix, block_type, noise_level, noise_sigma, resp_mode, trial, image, exemplar, sound, congruence, response, correct, rt_ms`

`block_label` is face / ball / none (the note shown before the block); `block_mix` is face75 / ball75 / random (image prevalence);
`block_type` is match / conflict / random for labeled blocks (mix versus label) and face_heavy / ball_heavy / random for unlabeled blocks.
`congruence` is congruent / conflict / control / noise-only. `correct` is `NA` on noise-only trials.
The main measure is how often the answer follows the sound on conflict and noise-only trials, by noise level.

## Stimuli

Face and ball photographs are stock images collected by the team, converted to grayscale, cropped, masked and
matched in brightness and contrast (embedded in `index.html`; originals and the scripts that rebuild them are in [`app/stimuli/`](app/stimuli/), see its README). Speech clips come from the class sentence recordings (`app/make_speech_clips.py`);
the bouncing ball and tone are synthesized.

## Hypothesis

- **H1:** at high noise, reports are pulled toward the category the sound predicts (speech toward "face", bouncing ball toward "ball").
- **H2:** this pull shrinks at low noise, where the image is reliable enough to overcome the expectation (sound x noise interaction).
- **Alternative:** the pull is the same at every noise level (a fixed bias), or any sound has the same effect whatever its category.

**Measure (from the data file).**
- Use only `congruence == "conflict"` trials (speech with a ball, bouncing ball with a face). Ignore practice trials and the files in `data/test/`.
- `follows_sound = 1` if `response == "face"` when `sound == "speech"`, or `response == "ball"` when `sound == "bounce"`; otherwise 0.
  On conflict trials this equals `1 - correct`.
- For each `subject` and each `noise_level` (low, medium, high), the proportion of conflict trials with `follows_sound = 1`.
  The full experiment gives about 174 conflict trials per subject (12 in each of the 12 face-heavy or ball-heavy blocks, 10 in each of the 3 random blocks), about 58 per noise level. Block type changes how many conflict trials there are, so also report `block_mix`/`block_type` and check that the noise effect holds across them.

**Tests.**
- H1: at `noise_level == "high"`, a one-sample t-test across subjects of the proportion against 0.5 (one-sided, alpha = .05).
- H2: a one-sided paired t-test across subjects, proportion at high noise > proportion at low noise (alpha = .05). Report the mean difference with its
  95% confidence interval and Cohen's dz (Wilcoxon signed-rank if the differences are clearly non-normal).
  Also a logistic mixed model `follows_sound ~ noise_level + (1 | subject)` on all conflict trials.
- Control sound: on `control` trials (a tone that predicts nothing) there is no predicted answer, so they show the baseline: the share of "face" answers there should be
  about the same at every noise level.

**Support or contradiction.**
- Support: the proportion is above 0.5 at high noise (H1) and higher at high than at low noise, with medium noise in between (H2).
- Contradiction of H2 / support for the alternative: the proportion is about equal at every noise level (a fixed bias if above 0.5), or higher at low noise.
- Contradiction of H1: the proportion at high noise is about 0.5, so the sound does not pull answers.

**Secondary (noise-only trials, `congruence == "noise-only"`).** With no image, answers follow the sound: at high noise,
`P(response == "face" | sound == speech)` is higher than `P(response == "face" | sound == bounce)` (paired t-test across subjects, one-sided).
