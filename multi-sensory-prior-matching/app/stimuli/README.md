# Stimuli

`faces/` (21), `balls/` (20) and `speech/` (4 clips of 1.5 s) are the stimuli exactly as embedded in `../index.html`,
unpacked by `../extract_stimuli.py`. Faces and balls are the processed templates (grayscale, cropped, masked,
zero-mean, equal contrast); the task adds noise on the fly. The bouncing ball and the tone are synthesized in `index.html`.

## Rebuilding the templates

`originals/faces/` (21 photographs) and `originals/balls/` (20) are the original stock photographs
(file number = template number; the `.avif` file is face 21). `../make_templates.py` processes them
(grayscale, square crop, oval/disc mask, zero mean, equal contrast) with the crop boxes in `crop_boxes.csv`
and writes `templates_rebuilt/`. It is a **reconstruction**: the team's original script was not kept, and the crop boxes
were fitted to the embedded templates, so results look the same but are not byte-identical
(correlation with the embedded templates 0.62 to 0.94, typically about 0.85; the script prints it per image).

## Speech clips

`originals/speech/` has the class sentence recordings the four clips were cut from (`sent02`, `sent07`, `sent08`, `sent09`;
clips 1 to 4 in that order). `../make_speech_clips.py` cuts 1.5 s, fades in and out, equalises loudness and resamples to 24 kHz,
and writes `speech_rebuilt/` (WAV; mp3 too if `ffmpeg` is installed). Reconstruction: the aligned correlation with the embedded
clips is 0.985 to 0.992; the embedded clips are mp3, so they are not byte-identical.
