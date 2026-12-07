"""Run the experiment locally and save its data into ../data/.

    python3 serve.py          (Windows: py serve.py)

Opens the app in your browser at http://127.0.0.1:8000. Each session is saved
as a CSV file in the data/ folder (updated after every block, so a crash
loses at most one block). Stop the server with Ctrl+C.
"""
import http.server
import json
import re
import socketserver
import threading
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = (HERE.parent / "data").resolve()
PORT = 8000
NAME_OK = re.compile(r"^[A-Za-z0-9_-]{1,60}\.csv$")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(HERE), **k)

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
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as srv:
        url = f"http://127.0.0.1:{PORT}/index.html"
        print(f"Experiment running at {url}\nData are saved to {DATA}\nPress Ctrl+C to stop.")
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")
