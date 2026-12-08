# Stimuli

`faces/` (21), `balls/` (20) and `speech/` (4 clips of 1.5 s) are the stimuli exactly as embedded in `../index.html`,
unpacked by `../extract_stimuli.py`. Faces and balls are the processed templates (grayscale, cropped, masked,
zero-mean, equal contrast); the task adds noise on the fly. The bouncing ball and the tone are synthesized in `index.html`.

## Still missing (team to add)

- The original face and ball photographs (stock images) and their sources/licences.
- The script that cropped, grayscaled, masked and normalised them, and the script that cut the speech clips.
- The original sentence recordings the clips came from (class stimuli, `sentNN.wav`).
