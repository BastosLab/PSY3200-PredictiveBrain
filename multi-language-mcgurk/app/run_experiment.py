"""Run the multi-language McGurk experiment.

    Windows:  py run_experiment.py
    macOS:    python3 run_experiment.py

Starts a small local web server (Python standard library only), opens the
experiment in your web browser, and saves every participant's responses as a
CSV file in ../data/ (the project's data folder). The file is rewritten after
every trial, so nothing is lost if the browser closes early.

Press Ctrl+C in this window to stop the server when you are done.
"""
import json
import re
import sys
import threading
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR.parent / "data"
PORT = 8765
NAME_OK = re.compile(r"^[\w.-]+\.csv$")


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):  # keep the window quiet
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_POST(self):
        if self.path != "/save":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length))
            name = str(body["name"])
            if not NAME_OK.match(name):
                raise ValueError("bad file name")
            DATA_DIR.mkdir(exist_ok=True)
            tmp = DATA_DIR / (name + ".part")
            tmp.write_text(body["csv"], encoding="utf-8", newline="")
            tmp.replace(DATA_DIR / name)
            remove = body.get("remove")
            if remove and NAME_OK.match(str(remove)) and remove != name:
                (DATA_DIR / remove).unlink(missing_ok=True)
            if body.get("final"):
                print(f"Saved {DATA_DIR / name}")
        except Exception as e:  # noqa: BLE001
            self.send_response(400)
            self.end_headers()
            self.wfile.write(str(e).encode())
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"saved": str(DATA_DIR / name)}).encode())


def main():
    handler = partial(Handler, directory=str(APP_DIR))
    port = PORT
    for port in range(PORT, PORT + 20):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), handler)
            break
        except OSError:
            continue
    else:
        sys.exit("Could not find a free port to run the experiment on.")
    url = f"http://127.0.0.1:{port}/index.html"
    print(f"Experiment running at {url}")
    print(f"Data will be saved in {DATA_DIR}")
    print("Leave this window open during the session. Press Ctrl+C to stop.")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
