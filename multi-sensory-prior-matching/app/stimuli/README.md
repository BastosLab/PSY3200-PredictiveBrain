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

## Still missing (team to add)

- The sources/licences of all originals. Several carry stock-site watermarks, so check licences before keeping them in a public repository.
- The script that cut the 1.5 s speech clips, and the original sentence recordings (class stimuli, `sentNN.wav`) they came from.
