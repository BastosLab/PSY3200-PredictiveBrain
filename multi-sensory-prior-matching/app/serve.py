"""Run the experiment locally, save its data into ../data/ and upload it to GitHub.

    python3 serve.py            (Windows: py serve.py)   run the experiment
    python3 serve.py --upload   upload every CSV in ../data/ that is not on GitHub yet
    python3 serve.py --check    check the GitHub sign-in before the first session

Opens the app in your browser at http://127.0.0.1:8000. Each session is saved as a CSV file in the
data/ folder (updated after every block, so a crash loses at most one block). When a session ends, the
file is uploaded automatically to multi-sensory-prior-matching/data/ on branch
final-multi-sensory-prior-matching of BastosLab/PSY3200-PredictiveBrain with the GitHub CLI (gh).
If the upload fails, the local file stays in data/ and `--upload` sends it later.
Stop the server with Ctrl+C.
"""
import base64
import hashlib
import http.server
import json
import random
import re
import shutil
import socketserver
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = (HERE.parent / "data").resolve()
PORT = 8000
NAME_OK = re.compile(r"^[A-Za-z0-9_-]{1,80}\.csv$")
REPO = "BastosLab/PSY3200-PredictiveBrain"
PROJECT = "multi-sensory-prior-matching"
BRANCH = f"final-{PROJECT}"


class UploadError(Exception):
    pass


def gh(*args, input_text=None):
    exe = shutil.which("gh")
    if exe is None:
        raise UploadError("the GitHub CLI (gh) is not installed (https://cli.github.com)")
    try:
        r = subprocess.run([exe, *args], input=input_text, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        raise UploadError("gh timed out (no internet?)")
    if r.returncode != 0:
        raise UploadError((r.stderr or r.stdout).strip() or "gh failed")
    return r.stdout


def upload(path):
    """Put one data file in <project>/data/ on the class branch. Uploading the same content again does nothing."""
    data = path.read_bytes()
    dest = f"{PROJECT}/data/{path.name}"
    local_sha = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()  # the SHA GitHub reports for this content
    for attempt in range(6):
        try:
            sha = gh("api", f"repos/{REPO}/contents/{dest}?ref={BRANCH}", "--jq", ".sha").strip()
        except UploadError as e:
            if "404" not in str(e):
                raise
            sha = None
        if sha == local_sha:
            return dest
        body = {"message": f"{PROJECT} data: {path.name}", "content": base64.b64encode(data).decode(), "branch": BRANCH}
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
        time.sleep((1 + random.random()) * (attempt + 1))  # someone uploaded at the same moment: try again


def upload_all():
    files = sorted(DATA.glob("*.csv"))
    if not files:
        print(f"No data files in {DATA}")
    for f in files:
        try:
            print(f"Uploaded {f.name} -> {upload(f)}")
        except UploadError as e:
            print(f"NOT uploaded {f.name}: {e}")


def check_upload():
    try:
        login = gh("api", "user", "--jq", ".login").strip()
        ok = gh("api", f"repos/{REPO}", "--jq", ".permissions.push").strip() == "true"
        gh("api", f"repos/{REPO}/branches/{BRANCH}", "--jq", ".name")
    except UploadError as e:
        sys.exit(f"NOT ready: {e}\nSign in with: gh auth login")
    if not ok:
        sys.exit(f"NOT ready: {login} cannot upload to {REPO}.")
    print(f"Signed in as {login}. Data will upload to {REPO} (branch {BRANCH}).")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(HERE), **k)

    def _reply(self, code, obj):
        out = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(out)

    def do_POST(self):
        if self.path != "/save":
            self.send_error(404)
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 20_000_000:
                raise ValueError("too large")
            body = json.loads(self.rfile.read(n))
            name, csv = body["filename"], body["csv"]
            if not NAME_OK.match(name) or not isinstance(csv, str):
                raise ValueError("bad request")
            DATA.mkdir(exist_ok=True)
            (DATA / name).write_text(csv, encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            self.send_error(400, str(e))
            return
        result = {"saved": True, "uploaded": None, "error": None}
        if body.get("final"):  # end of the session: upload the finished file
            try:
                result["uploaded"] = upload(DATA / name)
                print(f"Uploaded {name} -> {result['uploaded']}", flush=True)
            except Exception as e:  # noqa: BLE001
                result["error"] = str(e)
                print(f"NOT uploaded {name}: {e}\nThe file is saved in {DATA}. Upload it later with: python3 serve.py --upload", flush=True)
        self._reply(200, result)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    if "--upload" in sys.argv:
        upload_all()
        sys.exit()
    if "--check" in sys.argv:
        check_upload()
        sys.exit()
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as srv:
        url = f"http://127.0.0.1:{PORT}/index.html"
        print(f"Experiment running at {url}\nData are saved to {DATA} and uploaded to GitHub at the end of each session.\nPress Ctrl+C to stop.")
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")
