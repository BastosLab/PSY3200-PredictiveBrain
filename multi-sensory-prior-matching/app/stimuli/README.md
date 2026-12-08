# Stimuli

`faces/` (21), `balls/` (20) and `speech/` (4 clips of 1.5 s) are the stimuli exactly as embedded in `../index.html`,
unpacked by `../extract_stimuli.py`. Faces and balls are the processed templates (grayscale, cropped, masked,
zero-mean, equal contrast); the task adds noise on the fly. The bouncing ball and the tone are synthesized in `index.html`.

## Still missing (team to add)

- The original face photographs (stock images) in `originals/faces/` and the sources/licences of all originals. The 20 original ball photographs are in `originals/balls/` (numbered by the team's own order; not necessarily the order of `balls/ball_NN.png`). Several carry stock-site watermarks, so check licences before keeping them in a public repository.
- The script that cropped, grayscaled, masked and normalised them (the processing steps are only described in `../../README.md`; a quick reconstruction did not reproduce the embedded templates, so none is included), and the script that cut the speech clips.
- The original sentence recordings the clips came from (class stimuli, `sentNN.wav`).
