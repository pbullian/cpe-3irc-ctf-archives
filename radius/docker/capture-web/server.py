"""Local RADIUS capture controls for the AAA teaching container."""
from collections import deque
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import re
import shutil
import signal
import subprocess
import threading
import uuid

ROOT = Path(__file__).resolve().parent
CAPTURES = Path("/captures")
lock = threading.RLock()


class Recorder:
    def __init__(self):
        self.process = None
        self.name = None
        self.lines = deque(maxlen=500)
        self.phase = "idle"
        self.finished = set()

    def start(self):
        if self.phase in {"starting", "running", "stopping"}:
            return
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        name = f"radius-{stamp}-{uuid.uuid4().hex[:12]}.pcap"
        proc = subprocess.Popen(
            ["observer-radius"], env={**os.environ, "RADIUS_CAPTURE_NAME": name},
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, errors="replace", bufsize=1,
        )
        self.name, self.process, self.phase = name, proc, "starting"
        self.lines.clear()
        threading.Thread(target=self.collect, args=(proc, name), daemon=True).start()

    def collect(self, proc, name):
        with proc.stdout:
            for line in proc.stdout:
                with lock:
                    self.lines.append(line.rstrip())
                    if self.phase == "starting" and "listening on " in line:
                        self.phase = "running"
        result = proc.wait()
        with lock:
            path = CAPTURES / name
            if result == 0 and path.is_file() and path.stat().st_size >= 24:
                self.finished.add(name)
                self.phase = "done"
            else:
                self.phase = "error"
            self.process = None

    def stop(self, name):
        if name == self.name and self.phase in {"running", "starting"}:
            self.phase = "stopping"
            self.process.send_signal(signal.SIGINT)

    def snapshot(self):
        return {"phase": self.phase, "name": self.name, "lines": list(self.lines),
                "download": self.name if self.name in self.finished else None}


recorder = Recorder()
assets = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}


class Handler(BaseHTTPRequestHandler):
    def headers_for(self, status, kind, size, filename=None):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()

    def result(self, status, data, kind="text/plain; charset=utf-8"):
        self.headers_for(status, kind, len(data))
        self.wfile.write(data)

    def valid_host(self):
        return re.fullmatch(r"(localhost|127\.0\.0\.1)(:\d{1,5})?", self.headers.get("Host", ""))

    def state(self):
        with lock:
            data = json.dumps(recorder.snapshot()).encode()
        self.result(200, data, "application/json")

    def do_GET(self):
        if not self.valid_host():
            return self.result(403, b"Acces local uniquement")
        if self.path in assets:
            filename, kind = assets[self.path]
            return self.result(200, (ROOT / filename).read_bytes(), kind + "; charset=utf-8")
        if self.path == "/state":
            return self.state()
        if self.path.startswith("/captures/"):
            name = self.path.removeprefix("/captures/")
            with lock:
                available = name in recorder.finished
            if available:
                try:
                    fd = os.open(CAPTURES / name, os.O_RDONLY | os.O_NOFOLLOW)
                except OSError:
                    return self.result(404, b"Capture indisponible")
                with os.fdopen(fd, "rb") as stream:
                    self.headers_for(200, "application/vnd.tcpdump.pcap", os.fstat(fd).st_size, name)
                    shutil.copyfileobj(stream, self.wfile)
                return
        self.result(404, b"Inconnu")

    def do_POST(self):
        if (not self.valid_host() or self.headers.get("X-Atelier") != "capture"
                or self.headers.get("Origin") != "http://" + self.headers["Host"]):
            return self.result(403, b"Acces local uniquement")
        with lock:
            if self.path == "/start":
                recorder.start()
            elif self.path.startswith("/stop/"):
                recorder.stop(self.path.removeprefix("/stop/"))
            else:
                return self.result(404, b"Inconnu")
        self.state()

    def log_request(self, code="-", size="-"):
        if self.path != "/state":
            super().log_request(code, size)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
