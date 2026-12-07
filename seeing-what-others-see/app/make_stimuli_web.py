#!/usr/bin/env python3
"""
Build the stimuli for the "message" experiment.

Two kinds of black-and-white (two-tone, "Mooney") images are made with the SAME
pipeline the class used (make_stimuli.py in the class repo), so they look alike:

  noise   : no object at all. Made from "pink" noise (the kind of random pattern
            that has the same blob sizes as a natural photo), then run through the
            Mooney steps. These are the images people are told "88% of previous
            participants saw a cat" about, and the control images.
  signal  : a real photo of the claimed object (cat, bicycle, umbrella, bird)
            run through the same Mooney steps. These tell us whether people can
            still find a real object (hits).

Pipeline (same as class): grayscale -> centre-crop square -> 512 x 512
  -> Gaussian blur (sigma) -> subtract weight x a heavily blurred copy
  -> threshold at the median  (about 50% black, 50% white).

Usage (Windows: use  py -3.12  instead of python3):
    python3 make_stimuli_web.py                 # photos/ -> stimuli/
    python3 make_stimuli_web.py --demo          # draw simple placeholder shapes, for testing only
    python3 make_stimuli_web.py --n-noise 36 --seed 7

Put your photos in  photos/cat/  photos/bicycle/  photos/umbrella/  photos/bird/
(JPG, PNG or WEBP; about 6 or more per folder; the object should be clear and large).
Optional photos/params.json lets you tune one image (use the photo's file name without the extension, e.g. "cat_a_tabby"; "cat_1" = first file in the folder also works):
  {"cat_a_tabby": {"sigma": 3.0, "weight": 0.5, "fit": "pad", "box": [0, 0.05, 1, 0.9]}}
  sigma = blur, weight = local threshold (more blur and a lower weight make an image harder; less blur and a higher weight make it easier),
  fit = center | pad | top | bottom | left | right (how to make the photo square), box = crop first, as fractions of the photo.
(The older form {"cat_1": [3.0, 0.5]} still works.)

Requires: numpy scipy pillow     (pip install numpy scipy pillow)
"""
import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parent
OBJECTS = ["cat", "bicycle", "umbrella", "bird"]
SIZE = 512
BLUR_SIGMA = 3.0      # same defaults as the class stimuli
BG_SIGMA = 40.0
BG_WEIGHT = 0.5
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

try:                                   # iPhone photos (.heic) if pillow-heif is installed
    import pillow_heif
    pillow_heif.register_heif_opener()
    EXTS.add(".heic")
except Exception:
    pass


def square_gray(im: Image.Image, fit: str = "center", box=None) -> Image.Image:
    """Make a square grayscale image.
    fit = "center": crop the middle square (default, same as class)
          "pad"   : keep the whole photo and fill the sides with the photo's border colour
          "top"/"bottom"/"left"/"right": crop a square anchored at that edge
    box = [x0, y0, x1, y1] as fractions (0 to 1) of the photo: crop to that box first (then fit).
    """
    im = im.convert("L")
    if box:
        w, h = im.size
        im = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
    w, h = im.size
    if fit == "pad" and w != h:
        s = max(w, h)
        arr = np.asarray(im)
        border = np.concatenate([arr[0], arr[-1], arr[:, 0], arr[:, -1]])
        canvas = Image.new("L", (s, s), int(np.median(border)))
        canvas.paste(im, ((s - w) // 2, (s - h) // 2))
        return canvas.resize((SIZE, SIZE), Image.LANCZOS)
    s = min(w, h)
    left, top = (w - s) // 2, (h - s) // 2
    if fit == "top":
        top = 0
    elif fit == "bottom":
        top = h - s
    elif fit == "left":
        left = 0
    elif fit == "right":
        left = w - s
    return im.crop((left, top, left + s, top + s)).resize((SIZE, SIZE), Image.LANCZOS)


def two_tone(gray: Image.Image, sigma=BLUR_SIGMA, bg_sigma=BG_SIGMA, bg_weight=BG_WEIGHT) -> Image.Image:
    g = np.asarray(gray, dtype=float)
    x = gaussian_filter(g, sigma) - bg_weight * gaussian_filter(g, bg_sigma)
    return Image.fromarray(((x > np.median(x)) * 255).astype(np.uint8))


def pink_noise(rng: np.random.Generator, size=SIZE, exponent=1.0) -> Image.Image:
    """Random pattern whose amplitude falls as 1/f^exponent, like natural photos."""
    white = rng.standard_normal((size, size))
    fx = np.fft.fftfreq(size)[:, None]
    fy = np.fft.fftfreq(size)[None, :]
    f = np.sqrt(fx ** 2 + fy ** 2)
    f[0, 0] = 1.0
    spec = np.fft.fft2(white) / (f ** exponent)
    spec[0, 0] = 0
    x = np.real(np.fft.ifft2(spec))
    x = (x - x.min()) / (x.max() - x.min())
    return Image.fromarray((x * 255).astype(np.uint8))


def demo_photo(obj: str, k: int, rng: np.random.Generator) -> Image.Image:
    """A crude drawing of the object on a textured background. FOR TESTING THE PIPELINE ONLY."""
    bg = pink_noise(rng).point(lambda v: 120 + v * 0.35)
    d = ImageDraw.Draw(bg)
    cx, cy = 256 + rng.integers(-40, 40), 270 + rng.integers(-30, 30)
    s = rng.uniform(0.85, 1.2)
    dark = int(rng.integers(15, 50))
    if obj == "cat":
        d.ellipse([cx - 120 * s, cy - 20 * s, cx + 110 * s, cy + 110 * s], fill=dark)
        d.ellipse([cx - 120 * s, cy - 110 * s, cx - 10 * s, cy], fill=dark)
        d.polygon([(cx - 118 * s, cy - 95 * s), (cx - 108 * s, cy - 165 * s), (cx - 70 * s, cy - 108 * s)], fill=dark)
        d.polygon([(cx - 60 * s, cy - 108 * s), (cx - 25 * s, cy - 165 * s), (cx - 12 * s, cy - 90 * s)], fill=dark)
        d.line([(cx + 105 * s, cy + 40 * s), (cx + 190 * s, cy - 60 * s)], fill=dark, width=int(18 * s))
    elif obj == "bicycle":
        for ox in (-95, 95):
            d.ellipse([cx + (ox - 70) * s, cy + 10 * s, cx + (ox + 70) * s, cy + 150 * s], outline=dark, width=int(10 * s))
        d.line([(cx - 95 * s, cy + 80 * s), (cx - 10 * s, cy - 20 * s), (cx + 95 * s, cy + 80 * s)], fill=dark, width=int(10 * s))
        d.line([(cx - 10 * s, cy - 20 * s), (cx - 10 * s, cy + 80 * s), (cx - 95 * s, cy + 80 * s)], fill=dark, width=int(10 * s))
        d.line([(cx + 60 * s, cy - 30 * s), (cx + 95 * s, cy + 80 * s)], fill=dark, width=int(10 * s))
        d.line([(cx + 45 * s, cy - 35 * s), (cx + 80 * s, cy - 35 * s)], fill=dark, width=int(10 * s))
    elif obj == "umbrella":
        d.pieslice([cx - 150 * s, cy - 140 * s, cx + 150 * s, cy + 100 * s], 180, 360, fill=dark)
        d.line([(cx, cy - 20 * s), (cx, cy + 150 * s)], fill=dark, width=int(10 * s))
        d.arc([cx - 8 * s, cy + 120 * s, cx + 52 * s, cy + 180 * s], 0, 180, fill=dark, width=int(10 * s))
    else:  # bird
        d.ellipse([cx - 90 * s, cy - 40 * s, cx + 70 * s, cy + 70 * s], fill=dark)
        d.ellipse([cx + 40 * s, cy - 85 * s, cx + 110 * s, cy - 15 * s], fill=dark)
        d.polygon([(cx + 108 * s, cy - 60 * s), (cx + 160 * s, cy - 45 * s), (cx + 108 * s, cy - 38 * s)], fill=dark)
        d.polygon([(cx - 85 * s, cy), (cx - 170 * s, cy + 40 * s), (cx - 80 * s, cy + 50 * s)], fill=dark)
        d.polygon([(cx - 20 * s, cy - 30 * s), (cx + 10 * s, cy - 130 * s), (cx + 50 * s, cy - 30 * s)], fill=dark)
    return bg.filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(1.2))


def contact_sheet(paths, out: Path, cols=6, w=170):
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("L", (cols * w, rows * w), 255)
    for i, p in enumerate(paths):
        im = Image.open(p).convert("L").resize((w - 4, w - 4))
        r, c = divmod(i, cols)
        sheet.paste(im, (c * w + 2, r * w + 2))
    sheet.save(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--photos", default=str(ROOT / "photos"))
    ap.add_argument("--out", default=str(ROOT / "stimuli"))
    ap.add_argument("--n-noise", type=int, default=32, help="number of no-object images (a multiple of 4 is best; need at least 24)")
    ap.add_argument("--levels", default="15,40,65,90", help="message strengths (percent) given out to images, in equal numbers")
    ap.add_argument("--seed", type=int, default=2027)
    ap.add_argument("--exponent", type=float, default=1.0, help="noise slope: 1 = natural-photo-like")
    ap.add_argument("--fit", default="center", choices=["center", "pad", "top", "bottom", "left", "right"],
                    help="how to make photos square (can be set per image in params.json)")
    ap.add_argument("--demo", action="store_true", help="draw placeholder shapes instead of reading photos (testing only)")
    a = ap.parse_args()

    out = Path(a.out)
    if out.exists():
        shutil.rmtree(out)
    for sub in ("noise", "signal", "clear"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(a.seed)
    params = {}
    pj = Path(a.photos) / "params.json"
    if pj.exists():
        params = json.loads(pj.read_text())

    noise = []
    for k in range(1, a.n_noise + 1):
        t = two_tone(pink_noise(rng, exponent=a.exponent))
        name = f"noise{k:02d}.png"
        t.save(out / "noise" / name)
        noise.append(f"stimuli/noise/{name}")

    signal = {}
    for obj in OBJECTS:
        signal[obj] = []
        if a.demo:
            sources = [(f"demo_{k}", demo_photo(obj, k, rng)) for k in range(1, 9)]
        else:
            folder = Path(a.photos) / obj
            files = sorted(p for p in folder.glob("*") if p.suffix.lower() in EXTS)
            sources = [(p.stem, Image.open(p)) for p in files]
        for k, (stem, im) in enumerate(sources, start=1):
            pr = params.get(stem, params.get(f"{obj}_{k}", {}))
            if isinstance(pr, list):                       # old style: [sigma, weight]
                pr = {"sigma": pr[0], "weight": pr[1]}
            g = square_gray(im, fit=pr.get("fit", a.fit), box=pr.get("box"))
            sigma, weight = pr.get("sigma", BLUR_SIGMA), pr.get("weight", BG_WEIGHT)
            g.save(out / "clear" / f"{obj}_{k:02d}.png")
            t = two_tone(g, sigma=sigma, bg_weight=weight)
            name = f"{obj}_{k:02d}.png"
            t.save(out / "signal" / name)
            signal[obj].append(f"stimuli/signal/{name}")
            print(f"{obj:9s} {k:2d}  <- {stem:30s} white={np.asarray(t).mean() / 255:.2f}")
        if len(signal[obj]) < 4:
            print(f"WARNING: only {len(signal[obj])} photo(s) for {obj}; need at least 4 (8 or more is best).")

    # Every image gets ONE fixed "social" percentage (its level plus or minus 3), the same for every participant.
    levels = [int(x) for x in a.levels.split(",")]
    rngp = np.random.default_rng(a.seed + 101)

    def assign(paths):
        level, percent = {}, {}
        for rank, idx in enumerate(rngp.permutation(len(paths))):
            lv = levels[rank % len(levels)]
            level[paths[idx]] = lv
            percent[paths[idx]] = int(np.clip(lv + rngp.integers(-3, 4), 1, 99))
        return level, percent

    all_paths = noise + [p for o in OBJECTS for p in signal[o]]
    lv_n, pc_n = assign(noise)
    lv_s, pc_s = assign([p for o in OBJECTS for p in signal[o]])
    level_of, percent_of = {**lv_n, **lv_s}, {**pc_n, **pc_s}

    manifest = {
        "demo": bool(a.demo),
        "levels": levels,
        "level": {p.split("/")[-1].replace(".png", ""): level_of[p] for p in all_paths},
        "percent": {p.split("/")[-1].replace(".png", ""): percent_of[p] for p in all_paths},
        "noise": noise,
        "signal": signal,
        "labels": {"cat": "a cat", "bicycle": "a bicycle", "umbrella": "an umbrella", "bird": "a bird"},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    # manifest.js lets index.html work when you just double-click it (no web server needed)
    (out / "manifest.js").write_text("window.MANIFEST = " + json.dumps(manifest, indent=2) + ";\n")

    contact_sheet([ROOT / p for p in noise[:24]], out / "check_noise.png")
    sig_paths = [ROOT / p for o in OBJECTS for p in signal[o]]
    if sig_paths:
        contact_sheet(sig_paths, out / "check_signal.png", cols=8)
    print("Message percent given to each no-object image (fixed for every participant):")
    print("  " + ", ".join(f"{p.split('/')[-1][:-4]}={percent_of[p]}" for p in noise))
    print(f"\nWrote {len(noise)} noise and {sum(len(v) for v in signal.values())} signal images to {out}")
    print("Open stimuli/check_signal.png: you should be able to find the object in most of them (after a moment).")
    if a.demo:
        print("DEMO MODE: placeholder shapes. The experiment page will show a red DEMO banner.")


if __name__ == "__main__":
    main()
