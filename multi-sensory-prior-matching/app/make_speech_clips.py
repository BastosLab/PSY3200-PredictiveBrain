"""Cut the four 1.5 s speech clips used in the task from the class sentence recordings.

    python3 make_speech_clips.py

Reads stimuli/originals/speech/sent02.wav, sent07.wav, sent08.wav, sent09.wav (the class sentence recordings,
22.05 kHz) and writes stimuli/speech_rebuilt/speech_1..4.wav (and .mp3 if `ffmpeg` is installed).
The task embeds the clips as mp3 (stimuli/speech/speech_N.mp3, base64 in index.html, in this order: 2, 7, 8, 9).

Processing (estimated by comparing with the embedded clips, correlation 0.98-0.99 after alignment;
the team's original script was not kept, so this is a RECONSTRUCTION):
  1. take the first 1.5 s of the sentence (sentence 7: from 0.011 s);
  2. short linear fade in and out (10 ms) so the clip starts and ends without a click;
  3. scale to a common loudness (RMS 0.125 of full scale);
  4. resample to 24 kHz, mono (the embedded mp3 clips are 24 kHz).
Needs numpy and scipy.
"""
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
SRC = HERE / "stimuli" / "originals" / "speech"
OUT = HERE / "stimuli" / "speech_rebuilt"
SENTENCES = (2, 7, 8, 9)
CLIP_S, FADE_S, RMS, RATE = 1.5, 0.010, 0.125, 24000
START_S = {7: 0.011}  # clip start inside the sentence (s); 0 for the others (estimated from the embedded clip)


def read(path):
    with wave.open(str(path)) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float) / 32768
        if w.getnchannels() > 1:
            a = a.reshape(-1, w.getnchannels()).mean(1)
        return w.getframerate(), a


def make(sr, a, start=0.0):
    a = a[int(start * sr): int((start + CLIP_S) * sr)].copy()
    f = int(FADE_S * sr)
    a[:f] *= np.linspace(0, 1, f)
    a[-f:] *= np.linspace(1, 0, f)
    a *= RMS / a.std()
    a = resample_poly(a, RATE, sr)
    return np.clip(a, -1, 1)


OUT.mkdir(parents=True, exist_ok=True)
for i, s in enumerate(SENTENCES, 1):
    sr, a = read(SRC / f"sent{s:02d}.wav")
    y = make(sr, a, START_S.get(s, 0.0))
    wav = OUT / f"speech_{i}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((y * 32767).astype("<i2").tobytes())
    if shutil.which("ffmpeg"):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-b:a", "56k", str(wav.with_suffix(".mp3"))], check=True)
    print(f"sent{s:02d}.wav -> {wav.name}")
