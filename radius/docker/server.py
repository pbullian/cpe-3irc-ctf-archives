import json
import re
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit
from packets import capture, messages

ASSETS = {"/": ("index.html", "text/html"), "/ui.js": ("ui.js", "text/javascript"),
          "/lab.css": ("lab.css", "text/css")}
HOSTS = {"127.0.0.1", "127.0.0.10", "127.0.0.20"}
ready = set()
lab_lock = Lock()


def command(action, data):
    def field(name, choices=None, minimum=1):
        value = data.get(name)
        if (not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,47}", value)
                or len(value) < minimum or choices is not None and value not in choices):
            raise ValueError("Vérifiez le champ " + name + " et les valeurs permises.")
        return value

    ports = {"1812", "1813"}
    roles = {"lecture", "admin"}
    if action == "server":
        return [field("nas", HOSTS), field("secret", minimum=8), field("lea", minimum=6),
                field("roleLea", roles), field("sam", minimum=6), field("roleSam", roles)]
    if action == "router":
        return [field("server", HOSTS), field("auth", ports), field("acct", ports),
                field("secret", minimum=8)]
    if action == "journal":
        return []
    if ready != {"server", "router"}:
        raise ValueError("Appliquez la configuration sur le serveur AAA et sur R1 avant l’essai.")
    return [field("user", {"lea", "sam"}), field("pass"), field("action", {"lire", "changer"})]


def run_course(action, args):
    proc = subprocess.run(["/usr/local/bin/course", action, *args], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=25)
    if proc.returncode or (action == "server" and b"FreeRADIUS actif" not in proc.stdout):
        ready.discard(action)
        raise ValueError("Configuration ou essai impossible. Vérifiez les champs et réessayez.")
    if action in {"server", "router"}:
        ready.add(action)
    return proc.stdout.decode("utf-8", "replace").strip()


class Lab(BaseHTTPRequestHandler):
    def reply(self, status, content_type, content):
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(content)

    def local(self):
        return bool(re.fullmatch(r"(localhost|127\.0\.0\.1)(:[0-9]{1,5})?", self.headers.get("Host", "")))

    def do_GET(self):
        asset = ASSETS.get(urlsplit(self.path).path)
        if not self.local() or not asset:
            return self.reply(404, "text/plain", b"Inconnu")
        filename, mime = asset
        self.reply(200, mime, Path(filename).read_bytes())

    def do_POST(self):
        origin = self.headers.get("Origin")
        if (not self.local() or origin and origin != "http://" + self.headers["Host"]
                or self.headers.get_content_type() != "application/json"):
            return self.reply(403, "text/plain", b"Requete refusee")
        if self.path not in {"/server", "/router", "/login", "/journal"}:
            return self.reply(404, "text/plain", b"Inconnu")
        action = self.path[1:]
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 2048:
                raise ValueError("Taille de requête incorrecte.")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("Formulaire incorrect.")
            with lab_lock:
                args = command(action, data)
                rows = []
                if action == "login":
                    with capture() as listener:
                        output = run_course(action, args)
                        rows = messages(listener)
                else:
                    output = run_course(action, args)
            result, status = {"output": output, "packets": rows}, 200
        except ValueError as exc:
            result, status = {"error": str(exc)}, 400
        except (OSError, subprocess.TimeoutExpired):
            result, status = {"error": "Service indisponible. Relancez le conteneur avec Docker Compose."}, 503
        self.reply(status, "application/json", json.dumps(result).encode())


ThreadingHTTPServer(("0.0.0.0", 8080), Lab).serve_forever()
