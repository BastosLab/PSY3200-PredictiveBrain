"""Turn the original face and ball photographs into the 160x160 templates used by the task.

    python3 make_templates.py          rebuild templates from stimuli/originals/ with the crop boxes in
                                       stimuli/crop_boxes.csv  -> stimuli/templates_rebuilt/{faces,balls}/*.png
    python3 make_templates.py --fit    (re)estimate crop_boxes.csv by matching each original to the template
                                       that is embedded in index.html (extract_stimuli.py -> stimuli/faces|balls)

Processing of each photograph (the same for faces and balls):
  1. convert to grayscale;
  2. crop a square box (the box is listed per image in crop_boxes.csv: x0, y0, x1, y1 in original pixels)
     and resize it to 160 x 160;
  3. keep only an oval (faces) or a disc (balls) and set everything outside to mid-gray;
  4. subtract the mean and divide by the standard deviation inside the shape (zero mean, equal contrast),
     rescale to a standard deviation of 50 gray levels around 128, clip to 1..255, soft 4 px edge.
The task then adds noise on the fly (see index.html).

IMPORTANT: this is a RECONSTRUCTION. The team's original processing script was not kept. The steps follow the
description in the README and the shape/contrast of the embedded templates; the crop boxes were fitted to those
templates (--fit), so the rebuilt PNGs resemble the embedded ones but are not byte-identical. The script prints
the correlation with the embedded template for every image.
The file name of an original gives its number (images-7.jpeg -> face 7, ball_07.jpg -> ball 7; the one .avif
file is face 21). AVIF files are converted with macOS `sips` if Pillow cannot read them.
Needs numpy and Pillow.
"""
import csv
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ST = HERE / "stimuli"
BOXES = ST / "crop_boxes.csv"
SIZE, SD = 160, 50.0


def shape_mask(kind, n=SIZE, feather=0.0):
    yy, xx = (np.mgrid[:n, :n] + 0.5) * SIZE / n
    if kind == "faces":  # oval, centre (80, 83), semi-axes 63.5 x 76.5
        d = np.sqrt(((xx - 80) / 63.5) ** 2 + ((yy - 83) / 76.5) ** 2) * 63.5
        r = 63.5
    else:  # disc, centre (80, 80), radius 65
        d = np.sqrt((xx - 80) ** 2 + (yy - 80) ** 2)
        r = 65.0
    if feather:
        t = np.clip((r - d) / feather, 0, 1)
        return t * t * (3 - 2 * t)
    return d <= r


def number(path):
    if path.suffix.lower() == ".avif":
        return 21
    return int(re.search(r"(\d+)", path.stem).group(1))


def load_gray(path):
    try:
        return Image.open(path).convert("L")
    except Exception:  # noqa: BLE001  (e.g. AVIF without codec)
        tmp = Path(tempfile.mkdtemp()) / "x.jpg"
        subprocess.run(["sips", "-s", "format", "jpeg", str(path), "--out", str(tmp)], check=True, capture_output=True)
        return Image.open(tmp).convert("L")


def zscore(a, m):
    v = a - a[m].mean()
    return v / (v[m].std() + 1e-9)


def render(img, box, kind):
    a = np.asarray(img.resize((SIZE, SIZE), Image.LANCZOS, box=box), float)
    m = shape_mask(kind) > 0
    v = zscore(a, m) * SD
    w = shape_mask(kind, feather=4.0)
    return np.clip(np.round(128 + v * w), 1, 255).astype(np.uint8)


def embedded(kind, k):
    f = ST / kind / f"{kind[:-1]}_{k:02d}.png"
    return np.asarray(Image.open(f), float) if f.exists() else None


def fit_box(img, tmpl, kind):
    """Search square boxes for the one whose processed result best correlates with the embedded template."""
    W, H = img.size
    best = (-2, None)
    for n, scales, steps in ((40, np.linspace(0.25, 1.0, 16), 13), (80, None, 9)):
        m = shape_mask(kind, n) > 0
        t = zscore(np.asarray(Image.fromarray(tmpl.astype(np.uint8)).resize((n, n), Image.BILINEAR), float) - 128, m)
        if scales is None:  # refine around the best coarse box
            x0, y0, x1, y1 = best[1]
            s0, cx0, cy0 = x1 - x0, (x0 + x1) / 2, (y0 + y1) / 2
            scales = np.linspace(0.85, 1.15, 7) * s0 / min(W, H)
            cxs0, cys0 = np.linspace(cx0 - 0.1 * s0, cx0 + 0.1 * s0, steps), np.linspace(cy0 - 0.1 * s0, cy0 + 0.1 * s0, steps)
        for sf in scales:
            s = sf * min(W, H)
            if s > min(W, H) + 1e-6:
                continue
            cxs = cxs0 if n == 80 else (np.linspace(s / 2, W - s / 2, steps) if W > s else [W / 2])
            cys = cys0 if n == 80 else (np.linspace(s / 2, H - s / 2, steps) if H > s else [H / 2])
            for cx in cxs:
                for cy in cys:
                    b = (cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2)
                    if b[0] < 0 or b[1] < 0 or b[2] > W or b[3] > H:
                        continue
                    a = np.asarray(img.resize((n, n), Image.BILINEAR, box=b), float)
                    if a[m].std() < 1e-6:
                        continue
                    c = float((zscore(a, m)[m] * t[m]).mean())
                    if c > best[0]:
                        best = (c, b)
    return best[1]


def originals():
    for kind in ("faces", "balls"):
        for p in sorted((ST / "originals" / kind).glob("*")):
            if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif"):
                yield kind, number(p), p


def main():
    if "--fit" in sys.argv:
        rows = []
        for kind, k, p in originals():
            tmpl = embedded(kind, k)
            if tmpl is None:
                sys.exit("Run extract_stimuli.py first (needs stimuli/faces and stimuli/balls).")
            box = fit_box(load_gray(p), tmpl, kind)
            rows.append([kind, k, p.name] + [round(x, 1) for x in box])
            print("fitted", kind, k, p.name)
        with open(BOXES, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["kind", "number", "original", "x0", "y0", "x1", "y1"])
            w.writerows(rows)
        print("Wrote", BOXES)
        return
    with open(BOXES) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        kind, k = r["kind"], int(r["number"])
        img = load_gray(ST / "originals" / kind / r["original"])
        out = render(img, tuple(float(r[c]) for c in ("x0", "y0", "x1", "y1")), kind)
        d = ST / "templates_rebuilt" / kind
        d.mkdir(parents=True, exist_ok=True)
        Image.fromarray(out).save(d / f"{kind[:-1]}_{k:02d}.png")
        e = embedded(kind, k)
        msg = ""
        if e is not None:
            m = shape_mask(kind) > 0
            msg = f"  correlation with embedded template: {np.corrcoef(out[m].astype(float), e[m])[0, 1]:.2f}"
        print(f"{kind[:-1]} {k:02d} <- {r['original']}{msg}")


if __name__ == "__main__":
    main()
