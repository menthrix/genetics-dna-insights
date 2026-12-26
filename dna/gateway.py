"""Local browser gateway. Its only upstream is a configured filesystem socket."""

import argparse
import http.client
import http.cookies
import json
import re
import socket
import socketserver
import subprocess
import threading
import time
from pathlib import Path

from .http_common import SECURITY_HEADERS, BoundedThreads, Handler
from .importer import MAX_UPLOAD
from .network_sandbox import restrict_new_sockets
from .passkey import COOKIE, SESSION_SECONDS, PasskeyStore, unb64u
from .weblookup import validate as validate_lookup

FORWARDED_HEADERS = ("Content-Type", "Content-Length", "X-File-Extension", "X-Genome-Build",
                     "X-Genotype-Strand", "X-Replace-Dataset", "X-Profile")
LOOPBACK_HOST = re.compile(r"(?:127\.0\.0\.1|localhost|\[::1\]):([1-9][0-9]{0,4})")
PUBLIC_ASSETS = {"/", "/app.js", "/style.css"}
STATIC = Path(__file__).parent / "static"
LOGIN_FILES = {"/login": ("login.html", "text/html; charset=utf-8"), "/login.js": ("login.js", "text/javascript; charset=utf-8"),
               "/i18n.js": ("i18n.js", "text/javascript; charset=utf-8")}
OPEN_WITHOUT_SESSION = {"/login", "/login.js", "/i18n.js", "/style.css", "/auth/status", "/auth/login/options", "/auth/login/verify",
                        "/auth/register/options", "/auth/register/verify"}


class UnixConnection(http.client.HTTPConnection):
    def __init__(self, path):
        super().__init__("localhost", timeout=160)
        self.path = str(path)

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)


class Gateway(Handler):
    def do_GET(self):
        self.forward()

    def do_POST(self):
        self.forward()

    def forward(self):
        host = self.headers.get("Host", "")
        authority = LOOPBACK_HOST.fullmatch(host)
        origin = self.headers.get("Origin")
        public_origin = self.server.public_origin
        public_navigation = self.command == "GET" and self.path in PUBLIC_ASSETS | set(LOGIN_FILES)
        via_public = public_origin is not None and host in self.server.public_hosts
        # A local SSH tunnel or browser preview can use a different loopback port.
        loopback_ok = authority is not None and int(authority[1]) <= 65_535 and (origin is None or origin == f"http://{host}")
        public_ok = via_public and (origin is None or origin == public_origin)
        if (not (loopback_ok or public_ok) or len(self.headers.get_all("Host", [])) != 1
                or (not public_navigation and self.headers.get("Sec-Fetch-Site") == "cross-site")):
            self.send_error(403)
            return
        if not re.fullmatch(r"/[A-Za-z0-9/.-]*", self.path):
            self.send_error(404)
            return
        if self.server.passkeys is not None:
            signed_in = self.server.passkeys.valid_session(self.cookie())
            if self.path in LOGIN_FILES and self.command == "GET":
                name, mime = LOGIN_FILES[self.path]
                self.send(200, (STATIC / name).read_bytes(), mime)
                return
            if self.path.startswith("/auth/") and self.command == "POST":
                self.auth(signed_in, via_public)
                return
            if not signed_in and self.path not in OPEN_WITHOUT_SESSION:
                if self.command == "GET" and self.path == "/":
                    self.redirect("/login")
                else:
                    self.json({"error": "Sign in with your passkey.", "signin": True}, 401)
                return
        try:
            payload = self.body(MAX_UPLOAD if self.path == "/api/import" else 16_384) if self.command == "POST" else None
        except (ValueError, OSError):
            self.send_error(400)
            return
        if self.path == "/api/hardware" and self.command == "GET":
            self.json(self.server.hardware())
            return
        if self.path == "/api/web-explain" and self.command == "POST":
            self.web_explain(payload)
            return
        upstream = UnixConnection(self.server.worker_path)
        try:
            headers = {key: self.headers[key] for key in FORWARDED_HEADERS if key in self.headers}
            upstream.request(self.command, self.path, payload, headers)
            with upstream.getresponse() as response:
                data = response.read(12_000_001)
                if len(data) > 12_000_000:
                    self.send_error(502)
                    return
                self.send(response.status, data, response.getheader("Content-Type", "application/json"))
        except (OSError, http.client.HTTPException):
            self.json({"error": "The isolated DNA worker is unavailable."}, 503)
        finally:
            upstream.close()


    def cookie(self):
        jar = http.cookies.SimpleCookie()
        try:
            jar.load(self.headers.get("Cookie", ""))
        except http.cookies.CookieError:
            return None
        return jar[COOKIE].value if COOKIE in jar else None

    def redirect(self, location):
        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def auth_reply(self, document, session=None, code=200):
        payload = json.dumps(document).encode()
        self.send_response(code)
        for key, value in SECURITY_HEADERS.items():
            self.send_header(key, value)
        if session is not None:
            age = SESSION_SECONDS if session else 0
            self.send_header("Set-Cookie", f"{COOKIE}={session}; Max-Age={age}; Path=/; HttpOnly; Secure; SameSite=Strict")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def auth(self, signed_in, via_public):
        store = self.server.passkeys
        try:
            document = json.loads(self.body(16_384) or b"{}")
            if not isinstance(document, dict):
                raise ValueError("Bad request.")
        except (ValueError, OSError):
            self.auth_reply({"error": "Bad request."}, code=400)
            return
        route = self.path
        try:
            if route == "/auth/status":
                self.auth_reply({"registered": store.registered(), "setup_open": store.setup_open(), "locked": store.locked(),
                                 "signed_in": signed_in, "secure_address": via_public,
                                 "address": self.server.public_origin,
                                 "passkeys": store.summary() if signed_in else None})
            elif not via_public:
                self.auth_reply({"error": "Passkeys work only on the secure address."}, code=403)
            elif route == "/auth/login/options":
                self.auth_reply(store.login_options())
            elif route == "/auth/login/verify":
                store.login(document.get("id", ""), unb64u(document.get("clientDataJSON", "")),
                            unb64u(document.get("authenticatorData", "")), unb64u(document.get("signature", "")))
                self.auth_reply({"ok": True}, store.make_session())
            elif route in ("/auth/register/options", "/auth/register/verify"):
                allowed = (signed_in or store.setup_open()) and not store.locked()
                if store.locked():
                    self.auth_reply({"error": "Adding passkeys is locked."}, code=403)
                elif not allowed:
                    self.auth_reply({"error": "Setup is closed. Ask for it to be reopened on the server." if not store.registered()
                                     else "Sign in first to add another passkey."}, code=403)
                elif route.endswith("options"):
                    self.auth_reply(store.registration_options())
                else:
                    name = document.get("name") if isinstance(document.get("name"), str) else "Passkey"
                    store.register(unb64u(document.get("clientDataJSON", "")), unb64u(document.get("attestationObject", "")),
                                   name.strip() or "Passkey")
                    store.close_setup_window()
                    self.auth_reply({"ok": True}, store.make_session())
            elif route == "/auth/logout":
                self.auth_reply({"ok": True}, "")
            else:
                self.auth_reply({"error": "Unknown request."}, code=404)
        except (ValueError, KeyError, TypeError) as error:
            self.auth_reply({"error": str(error) if isinstance(error, ValueError) else "The passkey answer is malformed."}, code=400)

    def unix_json(self, path, route, document):
        connection = UnixConnection(path)
        try:
            body = json.dumps(document, ensure_ascii=False).encode("utf-8")
            connection.request("POST", route, body, {"Content-Type": "application/json"})
            with connection.getresponse() as response:
                data = response.read(200_001)
                if len(data) > 200_000:
                    raise ValueError("The answer is too large.")
                return response.status, json.loads(data)
        finally:
            connection.close()

    def web_explain(self, payload):
        """Only the gene symbol and rs number go to the web lookup. Nothing from the vault does."""
        try:
            document = json.loads(payload or b"{}")
            if not isinstance(document, dict):
                raise ValueError
            gene, rsid = validate_lookup({"gene": document.get("gene", ""), "rsid": document.get("rsid", "")})
            condition, language = document.get("condition", ""), document.get("language", "en")
            if not isinstance(condition, str) or len(condition) > 300 or language not in ("en", "it", "de"):
                raise ValueError
        except ValueError:
            self.json({"error": "Choose a card with a gene name or an rs number."}, 400)
            return
        try:
            code, found = self.unix_json(self.server.lookup_path, "/lookup", {"gene": gene, "rsid": rsid})
        except (OSError, ValueError, http.client.HTTPException):
            self.json({"error": "The web lookup service isn't running."}, 503)
            return
        if code != 200 or not isinstance(found, dict):
            self.json({"error": "The web lookup failed."}, 502)
            return
        sources = found.get("sources", [])
        sent = {"gene": gene, "rsid": rsid}
        if not sources:
            self.json({"explanation": None, "points": [], "sources": [], "failed": found.get("failed", []), "sent": sent})
            return
        try:
            code, explained = self.unix_json(self.server.worker_path, "/api/web-explain",
                {"gene": gene, "rsid": rsid, "condition": condition.strip(), "language": language, "sources": sources,
                 "missing": found.get("failed", [])})
        except (OSError, ValueError, http.client.HTTPException):
            self.json({"error": "The isolated DNA worker is unavailable."}, 503)
            return
        if isinstance(explained, dict):
            explained.update({"failed": found.get("failed", []), "sent": sent})
        self.json(explained, code)


class LocalServer(BoundedThreads, socketserver.TCPServer):
    allow_reuse_address = True

    def __init__(self, port, path, lookup_path=None, public_origin=None, auth_dir=None):
        super().__init__(("127.0.0.1", port), Gateway)
        # With a public HTTPS origin (Tailscale), every page and API call needs a passkey session.
        self.public_origin = public_origin
        self.public_hosts = set()
        self.passkeys = None
        if public_origin:
            authority = public_origin.split("://", 1)[1]
            self.public_hosts = {authority, authority.split(":", 1)[0]}
            self.passkeys = PasskeyStore(auth_dir or Path(path).parent.parent / "auth", public_origin)
        self.worker_path = path
        # Kept outside the runtime folder that is mounted into the network-less engine container.
        self.lookup_path = lookup_path or Path(path).parent.parent / "weblookup" / "weblookup.sock"
        self.cache = (0, [])
        self.lock = threading.Lock()

    def hardware(self):
        with self.lock:
            timestamp, gpus = self.cache
            if time.monotonic() - timestamp > 10:
                try:
                    output = subprocess.run(
                        ["nvidia-smi", "--query-gpu=name,compute_cap,memory.total,memory.used,utilization.gpu,driver_version",
                         "--format=csv,noheader,nounits"],
                        check=True, capture_output=True, text=True, timeout=3,
                    )
                    gpus = [dict(zip(("name", "compute_cap", "vram_mib", "used_mib", "utilization", "driver"),
                                    (part.strip() for part in line.split(",")), strict=True))
                            for line in output.stdout.splitlines()]
                except (OSError, subprocess.SubprocessError, ValueError):
                    gpus = []
                self.cache = (time.monotonic(), gpus)
        return {"gpus": gpus}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--public-origin", help="HTTPS origin (for example a Tailscale address). Turns on passkey sign-in.")
    options = parser.parse_args()
    if options.public_origin and not re.fullmatch(r"https://[A-Za-z0-9.-]+(:[0-9]{1,5})?", options.public_origin):
        parser.error("The public origin must look like https://host:port")
    with LocalServer(options.port, options.socket, public_origin=options.public_origin) as server:
        restrict_new_sockets()
        print(f"Personal DNA Intelligence is available at http://127.0.0.1:{server.server_address[1]}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
