"""
Automatic upload of the session files to this project's branch on GitHub, through the GitHub CLI (`gh`),
with each participant's own GitHub login (the same login they use for the class repository).

    repository : BastosLab/PSY3200-PredictiveBrain
    branch     : final-friend-or-foe
    folder     : friend-or-foe/data/
    file names : AdvisorTask_<subject>_<YYYY-MM-DD>_<HH-MM-SS>.csv  (+ the matching ..._probes.csv)

advisor_task.py calls upload_pending() at the end of every session (and when a session is quit), so there
is nothing to do by hand. A file counts as uploaded once the branch has it with the same content, so a repeat
never duplicates anything. If an upload fails (no internet, not signed in), the file stays in data/ and is
uploaded at the end of the next session.

Requires: the GitHub CLI installed, `gh auth login` done once, and push access to the repository
(the class invitation, as for the class data).
"""
import base64
import hashlib
import json
import random
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import List, Optional, Tuple

REPO = "BastosLab/PSY3200-PredictiveBrain"
BRANCH = "final-friend-or-foe"
PROJECT = "friend-or-foe"
UPLOAD_LOG = ".uploaded"          # in the data folder: one uploaded file name per line


class UploadError(Exception):
    pass


def gh(*args: str, input_text: Optional[str] = None, timeout: float = 60) -> str:
    exe = shutil.which("gh")
    if exe is None:
        raise UploadError("The GitHub CLI (gh) is not installed.")
    try:
        r = subprocess.run([exe, *args], input=input_text, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise UploadError("GitHub did not answer in time (no internet?).")
    if r.returncode != 0:
        raise UploadError((r.stderr or r.stdout).strip() or f"gh {args[0]} failed")
    return r.stdout


def blob_sha(data: bytes) -> str:
    """The SHA GitHub reports for a file with this content."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def remote_sha(dest: str) -> Optional[str]:
    try:
        return gh("api", f"repos/{REPO}/contents/{dest}?ref={BRANCH}", "--jq", ".sha").strip()
    except UploadError as e:
        if "HTTP 404" in str(e):
            return None
        raise


def put_file(dest: str, data: bytes, message: str, attempts: int = 6) -> None:
    """Create or update dest on the project branch. Retries when several people upload at once."""
    for attempt in range(attempts):
        sha = remote_sha(dest)
        if sha == blob_sha(data):
            return
        body = {"message": message, "content": base64.b64encode(data).decode(), "branch": BRANCH}
        if sha:
            body["sha"] = sha
        try:
            gh("api", "--method", "PUT", f"repos/{REPO}/contents/{dest}", "--input", "-", input_text=json.dumps(body))
            return
        except UploadError as e:
            if re.search(r"HTTP 40[134]", str(e)):
                raise UploadError(f"Not signed in to GitHub, or no permission to upload to {REPO} "
                                  "(run `gh auth login`; ask the instructor for an invitation if needed).")
            if attempt == attempts - 1 or not re.search(r"HTTP (409|422|5\d\d)", str(e)):
                raise
        time.sleep((1 + random.random()) * (attempt + 1))


def has_trials(path: Path) -> bool:
    """True if the file has at least one data row (not only the header)."""
    try:
        with open(path) as f:
            return sum(1 for _ in f) > 1
    except OSError:
        return False


def uploaded_names(data_dir: Path) -> set:
    try:
        return set((Path(data_dir) / UPLOAD_LOG).read_text().split())
    except OSError:
        return set()


def pending(data_dir: Path, include_autopilot: bool = False) -> List[Path]:
    done = uploaded_names(data_dir)
    out = []
    for p in sorted(Path(data_dir).glob("AdvisorTask_*.csv")):
        if p.name in done or not has_trials(p):
            continue
        if "_autopilot_" in p.name and not include_autopilot:
            continue          # test runs with random answers are never uploaded as data
        out.append(p)
    return out


def upload_pending(data_dir: Path, subdir: str = "", include_autopilot: bool = False,
                   dry_run: bool = False) -> Tuple[List[str], List[Tuple[str, str]]]:
    """Upload every session file not uploaded yet.
    Returns ([destination paths in the repository], [(file name, error message)])."""
    done, failed = [], []
    for path in pending(data_dir, include_autopilot):
        dest = f"{PROJECT}/data/{subdir + '/' if subdir else ''}{path.name}"
        if dry_run:
            done.append(dest + " (dry run, not sent)")
            continue
        try:
            put_file(dest, path.read_bytes(), f"Add {path.name}")
            with open(Path(data_dir) / UPLOAD_LOG, "a") as f:
                f.write(path.name + "\n")
            done.append(dest)
        except UploadError as e:
            failed.append((path.name, str(e)))
    return done, failed
