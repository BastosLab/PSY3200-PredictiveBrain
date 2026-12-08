"""Build the McGurk audio-visual stimuli from the raw syllable recordings.

For every syllable recording we
  1. extract the audio and find the acoustic speech onset,
  2. cut a fixed window around that onset (LEAD seconds before, DUR total),
  3. make every clip the same frame size and loudness.

Audio-visual clips are made by taking the VIDEO of syllable V and the AUDIO of
syllable A, aligned so that A's acoustic onset falls exactly where V's own
(original) acoustic onset was. For match clips (A == V) this is the original,
naturally synchronous recording.

Per syllable pair (block) we make 4 trial types:
  AV match    x2 (A1V1, A2V2)
  AV mismatch x2 (A1V2 = "McGurk" direction from the table, A2V1 = reverse)

The original recordings are in tools/raw_recordings/ (one .mov per syllable,
recorded on an iPhone, named after the syllable spoken).

Usage (from the app/ folder; needs numpy, scipy, matplotlib and ffmpeg):
  py tools/build_stimuli.py                     # ffmpeg found on PATH or via imageio-ffmpeg
  py tools/build_stimuli.py --ffmpeg PATH_TO_FFMPEG
  (no ffmpeg?  py -m pip install imageio-ffmpeg)

Writes stimuli/*.mp4, stimuli/stimuli.json, stimuli/stimuli.js and
stimuli/onset_check.png.
"""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

SR = 48000
LEAD = 0.60      # seconds of video before acoustic onset (lip movements start early)
DUR = 1.60       # total clip length in seconds
W, H = 960, 320  # output frame size
FPS = 30

# syllable -> raw file in --src (tools/raw_recordings/)
SOURCES = {s: f"{s}.mov" for s in ["ba", "ga", "la", "pa", "ni", "nu", "qi", "qu"]}

# Blocks: (pair id, language, syllable 1, syllable 2). Pairing 3 in the design
# table is audio = syllable 1 with video = syllable 2.
PAIRS = [
    ("ba_ga", "English", "ba", "ga"),
    ("la_pa", "English", "la", "pa"),
    ("ni_nu", "Chinese", "ni", "nu"),
    ("qi_qu", "Chinese", "qi", "qu"),
]


def load_audio(ff, path):
    """Mono float32 audio of the first (AAC) audio stream."""
    out = subprocess.run(
        [ff, "-v", "error", "-i", str(path), "-map", "0:a:0", "-ac", "1",
         "-ar", str(SR), "-f", "f32le", "-"],
        check=True, capture_output=True).stdout
    return np.frombuffer(out, dtype=np.float32).copy()


def find_onset(x):
    """Acoustic onset (s): first point where the 5-ms RMS envelope rises well above
    the noise floor and stays there for 30 ms, then refined back to where it first
    left the noise."""
    from scipy.signal import butter, sosfiltfilt
    sos = butter(4, 100, "highpass", fs=SR, output="sos")
    y = sosfiltfilt(sos, x)
    hop = int(0.005 * SR)
    n = len(y) // hop
    env = np.sqrt(np.mean(y[: n * hop].reshape(n, hop) ** 2, axis=1))
    # 25-ms moving average: room noise flickers, speech is sustained
    env = np.convolve(env, np.ones(5) / 5, mode="same")
    floor = np.median(env)
    peak = env.max()
    hi = floor + 0.30 * (peak - floor)
    lo = floor + 0.10 * (peak - floor)
    need = 8  # 40 ms
    above = env > hi
    for i in range(n - need):
        if above[i:i + need].all():
            break
    j = i
    while j > 0 and env[j - 1] > lo and i - j < 16:  # back at most 80 ms
        j -= 1
    return j * hop / SR, env, hop, (lo, hi)


def active_rms(x, onset):
    seg = x[int(onset * SR): int((onset + 0.35) * SR)]
    return float(np.sqrt(np.mean(seg ** 2)))


def cut(x, start, dur):
    """Window of x from start (s) for dur (s), zero-padded outside the recording."""
    n = int(round(dur * SR))
    s = int(round(start * SR))
    out = np.zeros(n, dtype=np.float32)
    a, b = max(s, 0), min(s + n, len(x))
    if b > a:
        out[a - s: b - s] = x[a:b]
    f = int(0.010 * SR)
    ramp = np.linspace(0, 1, f, dtype=np.float32)
    out[:f] *= ramp
    out[-f:] *= ramp[::-1]
    return out


def write_wav(path, x):
    from scipy.io import wavfile
    wavfile.write(str(path), SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))


def encode(ff, out, video_src=None, v_start=0.0, wav=None):
    """Encode a DUR-second clip. video_src None -> grey frame; wav None -> silence."""
    cmd = [ff, "-v", "error", "-y"]
    if video_src is None:
        cmd += ["-f", "lavfi", "-i", f"color=c=0x808080:s={W}x{H}:r={FPS}:d={DUR}"]
        vf = "format=yuv420p"
    else:
        # pad the source with frozen frames so a window that starts before the
        # first frame (or ends after the last) still has picture
        pad = 1.0
        cmd += ["-i", str(video_src)]
        vf = (f"tpad=start_duration={pad}:stop_duration={pad}:start_mode=clone:stop_mode=clone,"
              f"trim=start={v_start + pad:.4f}:duration={DUR},setpts=PTS-STARTPTS,"
              f"crop='min(iw,ih*3)':'min(ih,iw/3)',scale={W}:{H},fps={FPS},format=yuv420p")
    if wav is None:
        cmd += ["-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=mono"]
    else:
        cmd += ["-i", str(wav)]
    cmd += ["-map", "0:v:0", "-map", "1:a:0", "-vf", vf, "-t", f"{DUR}",
            "-c:v", "libx264", "-crf", "20", "-preset", "slow", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-ar", str(SR), "-ac", "1",
            "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)


def find_ffmpeg():
    import shutil
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("ffmpeg not found. Install it (py -m pip install imageio-ffmpeg) "
                         "or pass --ffmpeg PATH_TO_FFMPEG.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ffmpeg", default=None, help="path to ffmpeg (default: PATH, then imageio-ffmpeg)")
    ap.add_argument("--src", default=str(Path(__file__).resolve().parent / "raw_recordings"))
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "stimuli"))
    args = ap.parse_args()
    ff, src, out = args.ffmpeg or find_ffmpeg(), Path(args.src), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "_wav"
    tmp.mkdir(exist_ok=True)

    audio, onset, plots = {}, {}, {}
    for syl, fname in SOURCES.items():
        x = load_audio(ff, src / fname)
        t, env, hop, th = find_onset(x)
        audio[syl], onset[syl], plots[syl] = x, t, (env, hop, th)
        print(f"{syl}: {fname:14s} length {len(x)/SR:5.2f}s  onset {t:5.3f}s")

    # loudness: scale every syllable to the same RMS over its first 350 ms of speech
    target = np.median([active_rms(audio[s], onset[s]) for s in audio])
    gains = {s: target / active_rms(audio[s], onset[s]) for s in audio}
    peak = max(np.abs(audio[s]).max() * gains[s] for s in audio)
    norm = 0.89 / peak  # leave headroom, same factor for all
    for s in audio:
        audio[s] = audio[s] * gains[s] * norm

    stimuli = []
    for pair, lang, s1, s2 in PAIRS:
        types = [
            ("AV_match", "match", s1, s1),
            ("AV_match", "match", s2, s2),
            ("AV_mismatch", "mcgurk_A1V2", s1, s2),
            ("AV_mismatch", "reverse_A2V1", s2, s1),
        ]
        for cond, sub, a, v in types:
            name = f"{pair}__A-{a or 'none'}__V-{v or 'none'}.mp4"
            wav = None
            if a:
                wav = tmp / f"{a}.wav"
                if not wav.exists():
                    write_wav(wav, cut(audio[a], onset[a] - LEAD, DUR))
            if v:
                encode(ff, out / name, src / SOURCES[v], onset[v] - LEAD, wav)
            else:
                encode(ff, out / name, None, 0, wav)
            stimuli.append({"file": name, "pair": pair, "language": lang,
                            "syllable1": s1, "syllable2": s2, "condition": cond,
                            "subtype": sub, "audio": a, "video": v})
            print("  made", name)

    meta = {"lead_s": LEAD, "duration_s": DUR, "speech_onset_in_clip_s": LEAD,
            "width": W, "height": H, "sources": SOURCES,
            "raw_onsets_s": {k: round(v, 4) for k, v in onset.items()},
            "pairs": [{"pair": p, "language": l, "syllable1": a, "syllable2": b}
                      for p, l, a, b in PAIRS],
            "stimuli": stimuli}
    (out / "stimuli.json").write_text(json.dumps(meta, indent=2))
    # also as JS so the app works when opened straight from disk (file://)
    (out / "stimuli.js").write_text("window.STIMULI = " + json.dumps(meta, indent=2) + ";\n")

    # onset check figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(4, 2, figsize=(12, 9))
    for ax, syl in zip(axes.T.flat, SOURCES):
        env, hop, (lo, hi) = plots[syl]
        t = np.arange(len(env)) * hop / SR
        ax.plot(t, env, lw=0.8)
        ax.axvline(onset[syl], color="r")
        ax.axvspan(onset[syl] - LEAD, onset[syl] - LEAD + DUR, color="orange", alpha=0.15)
        ax.axhline(hi, color="gray", ls=":", lw=0.7)
        ax.set_title(f"{syl}  ({SOURCES[syl]})  onset {onset[syl]:.3f}s", fontsize=9)
    fig.supxlabel("time in raw recording (s); red = detected onset, orange = clip window")
    fig.tight_layout()
    fig.savefig(out / "onset_check.png", dpi=90)
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()
    print(f"\n{len(stimuli)} clips written to {out}")


if __name__ == "__main__":
    main()
