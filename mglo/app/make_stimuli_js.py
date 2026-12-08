"""Build web/stimuli.js from the original stimulus files in web/stimuli/.

The task page (web/index.html) does not load the picture and sound files directly: it reads them from
web/stimuli.js, where each file is stored as a base64 "data:" URL. That way the task also works when
index.html is opened straight from disk, without the Python server. This script writes that file.

    A = dog picture   web/stimuli/dog.jpg
    B = cat picture   web/stimuli/cat.jpg
    X = dog bark      web/stimuli/dog_bark.ogg
    Y = cat meow      web/stimuli/cat_meow_silas.ogg

Where each original file comes from, and its license, is in web/stimuli/CREDITS.txt.

Run from this folder (needs only Python 3.9+, no extra packages), after replacing any file in web/stimuli/:
    python3 make_stimuli_js.py            rewrite web/stimuli.js
    python3 make_stimuli_js.py --check    only check that web/stimuli.js matches the files in web/stimuli/
"""

import argparse
import base64
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parent / "web"
STIMULI = {                      # key used in index.html -> (file in web/stimuli/, MIME type)
    "A": ("dog.jpg", "image/jpeg"),
    "B": ("cat.jpg", "image/jpeg"),
    "X": ("dog_bark.ogg", "audio/ogg"),
    "Y": ("cat_meow_silas.ogg", "audio/ogg"),
}
HEADER = ("// Stimulus files embedded as data, so the task works when index.html is opened straight from disk.\n"
          "// Made from the files in stimuli/ (see stimuli/CREDITS.txt) by ../make_stimuli_js.py; "
          "run it again if you replace a file.\n")


def build():
    lines = [HEADER, "const STIMULUS_DATA = {\n"]
    for key, (name, mime) in STIMULI.items():
        data = base64.b64encode((WEB / "stimuli" / name).read_bytes()).decode("ascii")
        lines.append(f'  {key}: "data:{mime};base64,{data}",\n')
    lines.append("};\n")
    return "".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="only check that web/stimuli.js is up to date")
    args = parser.parse_args()
    missing = [name for name, _ in STIMULI.values() if not (WEB / "stimuli" / name).exists()]
    if missing:
        sys.exit(f"Missing in {WEB / 'stimuli'}: {', '.join(missing)}")
    text = build()
    out = WEB / "stimuli.js"
    if args.check:
        current = out.read_text(encoding="ascii") if out.exists() else ""
        same = current.split("const STIMULUS_DATA", 1)[-1] == text.split("const STIMULUS_DATA", 1)[-1]
        print(f"{out.name} is up to date." if same else f"{out.name} does NOT match web/stimuli/: run without --check.")
        sys.exit(0 if same else 1)
    out.write_text(text, encoding="ascii", newline="\n")
    print(f"Wrote {out} ({len(text) / 1e6:.1f} MB) from {len(STIMULI)} files in web/stimuli/.")


if __name__ == "__main__":
    main()
