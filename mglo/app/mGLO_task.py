"""mGLO task (multisensory global-local oddball): Python launcher, task runs in the web browser.

This script needs only Python 3.9+ (no extra packages). It starts a small web server on this computer,
opens the task in the browser, and saves the data the page sends after every trial to
mGLO_task_<participant>_<date>_<time>.csv in ../data/ (the class repository layout: <project>/app/ next to
<project>/data/) or, if there is no such folder, in mGLO_task_results/ next to this script. The task itself
(pictures, sounds, keys) is web/index.html; use Google Chrome.

In the class repository the file is also uploaded at the end of the session to the class GitHub repository
(branch final-mglo, folder mglo/data/; practice and stopped-early runs go to mglo/data/practice/), through the
GitHub CLI (gh) with the participant's own login. A failed upload can be repeated with --upload.

Stimuli: A = dog picture, B = cat picture, X = dog bark, Y = cat meow, O = omitted.
Each trial: fixation dot, then three items 450 ms long, onsets 900 ms apart. After the third item the
participant must press F (same as the normal sequence) or J (different or missing); the chosen answer box
lights up blue and the dot turns green (correct) or red (wrong). Six blocks in a random order:
    1  dog + bark   standard AX AX AX x140; AX AX AY, AX AX BX, AX AX BY, AX AX AO, AX AX OX, AX AX OO x10 each
    2  cat + meow   standard BY BY BY x140; BY BY BX, BY BY AY, BY BY AX, BY BY BO, BY BY OY, BY BY OO x10 each
    3  dog picture  standard A A A x46;  A A B, A A O x10 each
    4  cat picture  standard B B B x46;  B B A, B B O x10 each
    5  bark         standard X X X x46;  X X Y, X X O x10 each
    6  meow         standard Y Y Y x46;  Y Y X, Y Y O x10 each
Each block starts with 20 standards in a row. 664 trials, about 40 min.

Run (from this folder):
      python mGLO_task.py --check             once, before the first session: sign in to GitHub, check the upload
      python mGLO_task.py                     opens the start page (participant ID, then the full session)
      python mGLO_task.py --participant P01   fill in the ID (testing only: --scale 0.2, --blocks 1 3, --twice)
      python mGLO_task.py --no-browser        only print the address, e.g. on a cloud machine
      python mGLO_task.py --upload            upload data files that are not on GitHub yet, then exit
Stop the server with Ctrl+C (it also stops by itself when the session ends).
"""

import argparse
import base64
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
RESULTS = HERE.parent / "data" if (HERE.parent / "data").is_dir() else HERE / "mGLO_task_results"
FILE_NAME = re.compile(r"^mGLO_task_[A-Za-z0-9_-]{1,40}_\d{8}_\d{6}\.csv$")   # the only file names the page may write
CLASS_LAYOUT = RESULTS == HERE.parent / "data"          # running from <project>/app/ in the class repository
REPO, BRANCH = "BastosLab/PSY3200-PredictiveBrain", "final-mglo"
FULL_SESSION_TRIALS = 664                                 # fewer rows = practice or stopped early


# ---------------------------------------------------------------- upload to the class repository
class UploadError(Exception):
    pass


def gh(*args, input_text=None, timeout=60):
    exe = shutil.which("gh")
    if exe is None:
        raise UploadError("the GitHub CLI (gh) is not installed")
    try:
        r = subprocess.run([exe, *args], input=input_text, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise UploadError("GitHub did not answer in time (no internet?)")
    if r.returncode != 0:
        raise UploadError((r.stderr or r.stdout).strip() or f"gh {args[0]} failed")
    return r.stdout


def upload(path):
    """Put one data file on the class repository. Returns its path there; uploading the same content again does nothing."""
    data = path.read_bytes()
    rows = max(0, len(data.decode("utf-8", "replace").strip().splitlines()) - 1)
    folder = f"{HERE.parent.name}/data" + ("" if rows >= FULL_SESSION_TRIALS else "/practice")
    dest = f"{folder}/{path.name}"
    local_sha = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()   # the SHA GitHub reports for this content
    for attempt in range(6):
        try:
            sha = gh("api", f"repos/{REPO}/contents/{dest}?ref={BRANCH}", "--jq", ".sha").strip()
        except UploadError as e:
            if "HTTP 404" not in str(e):
                raise
            sha = None
        if sha == local_sha:
            return dest
        body = {"message": f"mglo data: {path.name}", "content": base64.b64encode(data).decode(), "branch": BRANCH}
        if sha:
            body["sha"] = sha
        try:
            gh("api", "--method", "PUT", f"repos/{REPO}/contents/{dest}", "--input", "-", input_text=json.dumps(body))
            return dest
        except UploadError as e:
            if re.search(r"HTTP 40[134]", str(e)):
                raise UploadError("no permission to upload to the class repository (check 'gh auth status')")
            if attempt == 5 or not re.search(r"HTTP (409|422|5\d\d)", str(e)):
                raise
        time.sleep((1 + random.random()) * (attempt + 1))   # someone else uploaded at the same moment: try again


def upload_all():
    files = sorted(RESULTS.glob("mGLO_task_*.csv"))
    if not files:
        print(f"No data files in {RESULTS}")
    for f in files:
        try:
            print(f"Uploaded {f.name} -> {upload(f)}")
        except UploadError as e:
            print(f"NOT uploaded {f.name}: {e}")


def check_upload():
    """One-time check before the first session: signed in to GitHub, and allowed to upload to the class repository.
    Uses the saved GitHub sign-in now, so a macOS keychain pop-up appears here, while the student is at the computer."""
    if shutil.which("gh") is None:
        sys.exit("NOT ready: the GitHub CLI (gh) is not installed. Get it from https://cli.github.com and run this again.")
    print("Checking the GitHub sign-in. If macOS asks whether gh may use your keychain, click Always Allow.", flush=True)
    try:
        login = gh("api", "user", "--jq", ".login").strip()
    except UploadError:
        print("Not signed in. Your browser will open: copy the one-time code shown here, paste it on the GitHub page, "
              "and authorize the GitHub CLI.", flush=True)
        subprocess.run([shutil.which("gh"), "auth", "login", "--hostname", "github.com", "--web", "--git-protocol", "https"])
        try:
            login = gh("api", "user", "--jq", ".login").strip()
        except UploadError as e:
            sys.exit(f"NOT ready: still not signed in to GitHub ({e}). Run this again.")
    print(f"Signed in as {login}")
    try:
        can_push = gh("api", f"repos/{REPO}", "--jq", ".permissions.push").strip() == "true"
        gh("api", f"repos/{REPO}/branches/{BRANCH}", "--jq", ".name")
    except UploadError as e:
        sys.exit(f"NOT ready: could not reach {REPO} (branch {BRANCH}): {e}")
    if not can_push:
        sys.exit(f"NOT ready: {login} cannot upload to {REPO}. Send your GitHub username to the instructor.")
    print(f"All set: your data will upload to {REPO} (branch {BRANCH}).")


class TaskServer(ThreadingHTTPServer):
    daemon_threads = True
    last_saved = None
    upload = False


class Handler(SimpleHTTPRequestHandler):
    """Serves web/ and accepts two POSTs from the page: 'save' (the CSV so far) and 'done' (session over)."""

    def log_message(self, *args):   # keep the terminal quiet
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def reply(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        route = self.path.split("?")[0].rstrip("/").rsplit("/", 1)[-1]   # works behind a proxy prefix too
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except ValueError:
            return self.reply(400, {"error": "not JSON"})
        if route == "save":
            name, csv_text = data.get("file", ""), data.get("csv", "")
            if not FILE_NAME.match(name) or not isinstance(csv_text, str) or len(csv_text) > 5_000_000:
                return self.reply(400, {"error": "bad file name or data"})
            RESULTS.mkdir(exist_ok=True)
            tmp = RESULTS / (name + ".tmp")
            tmp.write_text(csv_text, encoding="utf-8")
            os.replace(tmp, RESULTS / name)          # replace in one step, so the file is never half-written
            if self.server.last_saved != name:
                print(f"Saving data to {RESULTS / name}", flush=True)
            self.server.last_saved = name
            return self.reply(200, {"saved": str((RESULTS / name).relative_to(HERE.parent.parent))})
        if route == "done":
            saved = self.server.last_saved
            print("Session finished." + (f" Data: {RESULTS / saved}" if saved else ""), flush=True)
            status = None
            if saved and self.server.upload:
                print("Uploading to GitHub...", flush=True)
                try:
                    status = f"Uploaded to GitHub ({upload(RESULTS / saved)})."
                except UploadError as e:
                    status = f"Not uploaded to GitHub: {e}. The file is safe on this computer; upload it later with: python3 mGLO_task.py --upload"
                print(status, flush=True)
            self.reply(200, {"ok": True, "upload": status})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        self.reply(404, {"error": "unknown"})


def cloud_address(port):
    """The address to open when this runs in a cloud workspace, if it can be worked out."""
    if os.environ.get("CODESPACE_NAME"):            # GitHub Codespaces
        domain = os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
        return f"https://{os.environ['CODESPACE_NAME']}-{port}.{domain}/"
    if os.environ.get("JUPYTERHUB_SERVICE_PREFIX"):   # JupyterHub with jupyter-server-proxy
        return f"(your JupyterHub address){os.environ['JUPYTERHUB_SERVICE_PREFIX']}proxy/{port}/"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--participant", help="participant ID, filled in on the start page")
    parser.add_argument("--scale", type=float, help="trials per block multiplied by this: 1 = full session, 0.2 = practice")
    parser.add_argument("--blocks", type=int, nargs="+", choices=range(1, 7), metavar="N", help="blocks to run, in this order (1-6)")
    parser.add_argument("--twice", action="store_true", help="run the blocks again in mirror order")
    parser.add_argument("--port", type=int, default=8000, help="first port to try (default 8000)")
    parser.add_argument("--host", default="127.0.0.1", help="address to listen on (default: this computer only)")
    parser.add_argument("--no-browser", action="store_true", help="don't open a browser, only print the address")
    parser.add_argument("--no-upload", action="store_true", help="don't upload the data file to the class repository")
    parser.add_argument("--upload", action="store_true", help="upload the data files that are not on GitHub yet, then exit")
    parser.add_argument("--check", action="store_true", help="one-time check: sign in to GitHub and confirm the upload will work, then exit")
    args = parser.parse_args()
    if args.check:
        return check_upload()
    if args.upload:
        if not CLASS_LAYOUT:
            sys.exit("Uploading works only from the class repository (<project>/app/ next to <project>/data/).")
        return upload_all()

    if not (WEB / "index.html").exists():
        sys.exit("The 'web' folder is missing. Keep mGLO_task.py and the 'web' folder together.")
    server = None
    for port in range(args.port, args.port + 20):          # first free port
        try:
            server = TaskServer((args.host, port), partial(Handler, directory=str(WEB)))
            break
        except OSError:
            continue
    if server is None:
        sys.exit(f"No free port between {args.port} and {args.port + 19}. Try --port 9000.")
    server.upload = CLASS_LAYOUT and not args.no_upload

    options = {k: v for k, v in dict(participant=args.participant, scale=args.scale,
                                       blocks=" ".join(map(str, args.blocks)) if args.blocks else None,
                                       twice=1 if args.twice else None).items() if v is not None}
    query = ("?" + urlencode(options)) if options else ""
    url = f"http://localhost:{port}/{query}"
    print("\n" + "=" * 70)
    print("mGLO task is running. Open this address in Google Chrome:\n")
    print(f"    {url}")
    cloud = cloud_address(port)
    if cloud:
        print(f"\nOn this cloud workspace the address is probably:\n    {cloud}{query}")
    print(f"\nData are saved to: {RESULTS}" + (f"\nand uploaded to github.com/{REPO} (branch {BRANCH}) at the end." if server.upload else ""))
    print("Press Ctrl+C here to stop. The server also stops by itself at the end of the session.")
    print("=" * 70 + "\n", flush=True)
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except webbrowser.Error:
            pass

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped." + (f" Data so far: {RESULTS / server.last_saved}" if server.last_saved else " No data were saved."))
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
