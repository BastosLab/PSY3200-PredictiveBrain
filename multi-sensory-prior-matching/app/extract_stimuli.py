"""Write the stimuli that are embedded in index.html out as ordinary files, so they can be inspected.

    python3 extract_stimuli.py

Creates stimuli/faces/face_XX.png, stimuli/balls/ball_XX.png (160x160 grayscale templates, as used in the
task before noise is added) and stimuli/speech/speech_X.mp3 (the 1.5 s speech clips).

This script only UNPACKS what the app already contains. It is not the code that made the pictures and clips:
see stimuli/README.md for what is still missing (the original photographs and the script that processed them).
Needs Pillow (pip install pillow).
"""
import base64
import re
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
html = (HERE / "index.html").read_text(encoding="utf-8")


def block(name):
    m = re.search(r"const %s = \[(.*?)\];" % name, html, re.S)
    return [base64.b64decode(x) for x in re.findall(r"'([A-Za-z0-9+/=]+)'", m.group(1))]


for name, folder, prefix in (("FACE_B64", "faces", "face"), ("BALL_B64", "balls", "ball")):
    out = HERE / "stimuli" / folder
    out.mkdir(parents=True, exist_ok=True)
    for i, raw in enumerate(block(name), 1):
        side = int(len(raw) ** 0.5)
        Image.frombytes("L", (side, side), raw).save(out / f"{prefix}_{i:02d}.png")
out = HERE / "stimuli" / "speech"
out.mkdir(parents=True, exist_ok=True)
for i, raw in enumerate(block("SPEECH_B64"), 1):
    (out / f"speech_{i}.mp3").write_bytes(raw)
print("Wrote", sum(1 for _ in (HERE / "stimuli").rglob("*.*")), "files to", HERE / "stimuli")
