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
  The sound matches the image on 3 of 4 trials and conflicts on 1 of 4; 20% of trials are noise-only catch trials.
- Noise: three levels (low, medium, high), one per block. The full experiment is **15 blocks of 75 trials** (1,125 trials, about 45 min);
  the **pilot** is 3 blocks (225 trials, about 9 min). A short practice with feedback comes first.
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
Use participant codes (P01, P02, ...), never real names.

## Data columns

`subject, date, session, block, noise_level, noise_sigma, resp_mode, trial, image, exemplar, sound, congruence, response, correct, rt_ms`

`congruence` is congruent / conflict / control / noise-only. `correct` is `NA` on noise-only trials.
The main measure is how often the answer follows the sound on conflict and noise-only trials, by noise level.

## Stimuli

Face and ball photographs are stock images collected by the team, converted to grayscale, cropped, masked and
matched in brightness and contrast (embedded in `index.html`; originals and the scripts that rebuild them are in [`app/stimuli/`](app/stimuli/), see its README). Speech clips come from the class sentence recordings (`app/make_speech_clips.py`);
the bouncing ball and tone are synthesized.

## Hypothesis (to be finalised with the instructors)

**TODO (team):** write the precise hypothesis here before class: the predicted direction, the exact measure and
columns, the statistical test, and what result would support or contradict it. Draft from the question above:
on conflict and noise-only trials, `follows_sound` (`response == face` when `sound == speech`, `response == ball`
when `sound == bounce`) is higher at high than at low noise; tested per participant with a paired test across
noise levels, or a logistic mixed model `follows_sound ~ noise_level + (1|subject)`. Test files in `data/test/` are excluded.
