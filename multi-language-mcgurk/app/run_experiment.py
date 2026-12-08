"""Run the multi-language McGurk experiment.

    Windows:  py run_experiment.py            (macOS: python3 run_experiment.py)

Starts a small local web server (Python standard library only), opens the
experiment in your web browser, and saves each participant's responses as a CSV
file in ../data/. The file is rewritten after every trial, so nothing is lost if
the browser closes early.

At the end of every session (finished, or stopped with Esc) the file is uploaded
automatically to the same path on the team branch of the class repository, using
the GitHub CLI (gh). Autopilot and short test runs (fewer than 24 repeats per
trial type) go to data/test/ instead, so they never mix with real participants.

Other options:
    --check    check that this computer is signed in to GitHub and may upload
    --upload   upload every data file that is not on GitHub yet (e.g. after an
               upload failed because there was no internet), then exit

Press Ctrl+C in this window to stop the server when you are done.
"""
import argparse
import base64
import csv
import hashlib
import io
import json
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

APP_DIR = Path(__file__).resolve().parent
PROJECT = APP_DIR.parent.name                      # multi-language-mcgurk
DATA_DIR = APP_DIR.parent / "data"
UPLOADED = DATA_DIR / ".uploaded"                  # names of files already on GitHub
REPO = "BastosLab/PSY3200-PredictiveBrain"
BRANCH = f"final-{PROJECT}"
FULL_REPS = 24                                     # repeats per trial type in a real session
PORT = 8765
NAME_OK = re.compile(r"^[\w.-]+\.csv$")


# ---------------------------------------------------------------- where a file belongs
def subfolder(csv_text):
    """'test' for autopilot or short test runs, '' for real sessions."""
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    if not rows:
        return "test"
    r = rows[0]
    try:
        reps = int(r.get("reps_per_type") or 0)
    except ValueError:
        reps = 0
    return "test" if r.get("autopilot") == "1" or reps < FULL_REPS else ""


def local_dir(sub):
    return DATA_DIR / sub if sub else DATA_DIR


# ---------------------------------------------------------------- upload to the class repository
class UploadError(Exception):
    pass


def gh(*args, input_text=None, timeout=60):
    exe = shutil.which("gh")
    if exe is None:
        raise UploadError("the GitHub CLI (gh) is not installed")
    try:
        r = subprocess.run([exe, *args], input=input_text, capture_output=True, text=True,
                           encoding="utf-8", timeout=timeout)
    except subprocess.TimeoutExpired:
        raise UploadError("GitHub did not answer in time (no internet?)")
    if r.returncode != 0:
        raise UploadError((r.stderr or r.stdout).strip() or f"gh {args[0]} failed")
    return r.stdout


def upload(path):
    """Put one data file on the team branch, at the same path under <project>/data/.
    Returns its path there. Uploading the same content again does nothing."""
    data = path.read_bytes()
    rel = path.relative_to(DATA_DIR).as_posix()
    dest = f"{PROJECT}/data/{rel}"
    local_sha = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()  # GitHub's SHA for this content
    for attempt in range(6):
        try:
            remote = json.loads(gh("api", f"repos/{REPO}/contents/{dest}?ref={BRANCH}"))
            sha = remote["sha"]
        except UploadError as e:
            if "HTTP 404" not in str(e):
                raise
            sha, remote = None, None
        if sha == local_sha:
            break
        if remote and same_text(base64.b64decode(remote.get("content", "")), data):
            break  # same file; only the line endings differ (git on Windows converts them)
        body = {"message": f"{PROJECT} data: {path.name}",
                "content": base64.b64encode(data).decode(), "branch": BRANCH}
        if sha:
            body["sha"] = sha
        try:
            gh("api", "--method", "PUT", f"repos/{REPO}/contents/{dest}", "--input", "-",
               input_text=json.dumps(body))
            break
        except UploadError as e:
            if re.search(r"HTTP 40[134]", str(e)):
                raise UploadError("no permission to upload to the class repository (check 'gh auth status')")
            if attempt == 5 or not re.search(r"HTTP (409|422|5\d\d)", str(e)):
                raise
        time.sleep((1 + random.random()) * (attempt + 1))  # someone uploaded at the same moment: retry
    mark_uploaded(rel)
    return dest


def same_text(a, b):
    return a.replace(b"\r\n", b"\n") == b.replace(b"\r\n", b"\n")


def uploaded_set():
    return set(UPLOADED.read_text(encoding="utf-8").split()) if UPLOADED.exists() else set()


def mark_uploaded(rel):
    done = uploaded_set()
    if rel not in done:
        DATA_DIR.mkdir(exist_ok=True)
        with UPLOADED.open("a", encoding="utf-8") as f:
            f.write(rel + "\n")


def upload_all():
    done = uploaded_set()
    files = sorted(p for p in DATA_DIR.rglob("*.csv") if p.relative_to(DATA_DIR).as_posix() not in done)
    if not files:
        print("Nothing to upload: every data file is already on GitHub.")
        return 0
    failed = 0
    for f in files:
        try:
            print(f"On GitHub: {f.name} -> {upload(f)}")
        except UploadError as e:
            failed += 1
            print(f"NOT uploaded {f.name}: {e}")
    if failed:
        print("The files are still saved on this computer. Run this again once the problem is fixed.")
    return 1 if failed else 0


def check_upload():
    if shutil.which("gh") is None:
        sys.exit("NOT ready: the GitHub CLI (gh) is not installed. Get it from https://cli.github.com")
    try:
        login = gh("api", "user", "--jq", ".login").strip()
    except UploadError as e:
        sys.exit(f"NOT ready: not signed in to GitHub ({e}).\n"
                 "Run: gh auth login --hostname github.com --web --git-protocol https")
    print(f"Signed in to GitHub as {login}")
    try:
        can_push = gh("api", f"repos/{REPO}", "--jq", ".permissions.push").strip() == "true"
        gh("api", f"repos/{REPO}/branches/{BRANCH}", "--jq", ".name")
    except UploadError as e:
        sys.exit(f"NOT ready: could not reach {REPO} (branch {BRANCH}): {e}")
    if not can_push:
        sys.exit(f"NOT ready: {login} cannot upload to {REPO}. Ask the instructor for access.")
    print(f"All set: data will upload to {REPO}, branch {BRANCH}, folder {PROJECT}/data/")


# ---------------------------------------------------------------- web server
class Handler(SimpleHTTPRequestHandler):
    """Serves the app and accepts POST /save from the page: the CSV so far after
    every trial, and with "final": true at the end of the session (then it uploads)."""

    def log_message(self, fmt, *args):  # keep the window quiet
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
        if self.path != "/save":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length))
            name, text = str(body["name"]), str(body["csv"])
            if not NAME_OK.match(name):
                raise ValueError("bad file name")
            folder = local_dir(subfolder(text))
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / name
            tmp = folder / (name + ".part")
            tmp.write_text(text, encoding="utf-8", newline="")
            tmp.replace(path)
            remove = body.get("remove")
            if remove and NAME_OK.match(str(remove)) and remove != name:
                (folder / remove).unlink(missing_ok=True)
        except Exception as e:  # noqa: BLE001
            self.reply(400, {"error": str(e)})
            return
        result = {"saved": str(path)}
        if body.get("final"):
            print(f"Saved {path}")
            try:
                dest = upload(path)
                result.update(uploaded=True, dest=dest)
                print(f"Uploaded to GitHub: {dest} (branch {BRANCH})")
            except UploadError as e:
                result.update(uploaded=False, error=str(e))
                print(f"NOT uploaded: {e}\nThe file is saved on this computer. "
                      f"To upload it later run:  py run_experiment.py --upload")
        self.reply(200, result)


def serve():
    handler = partial(Handler, directory=str(APP_DIR))
    for port in range(PORT, PORT + 20):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), handler)
            break
        except OSError:
            continue
    else:
        sys.exit("Could not find a free port to run the experiment on.")
    server.daemon_threads = True
    url = f"http://127.0.0.1:{port}/index.html"
    print(f"Experiment running at {url}")
    print(f"Data are saved in {DATA_DIR} and uploaded to GitHub ({BRANCH}) at the end of each session.")
    print("Leave this window open during the session. Press Ctrl+C to stop.")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--upload", action="store_true", help="upload data files not yet on GitHub, then exit")
    ap.add_argument("--check", action="store_true", help="check GitHub sign-in and upload access, then exit")
    args = ap.parse_args()
    if args.check:
        check_upload()
    elif args.upload:
        sys.exit(upload_all())
    else:
        serve()


if __name__ == "__main__":
    main()
