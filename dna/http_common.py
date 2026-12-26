"""Shared bounds and response handling for the loopback gateway and Unix worker."""

import http.server
import json
import socketserver
import threading

from .importer import MAX_UPLOAD

SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; "
                               "connect-src 'self'; img-src 'self'; base-uri 'none'; "
                               "frame-ancestors 'none'; form-action 'self'",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
}


class BoundedThreads(socketserver.ThreadingMixIn):
    daemon_threads = True
    capacity = threading.BoundedSemaphore(4)

    def process_request(self, request, client_address):
        if not self.capacity.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.capacity.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.capacity.release()

    def handle_error(self, request, client_address):
        print("A local HTTP request failed.", flush=True)


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "PersonalDNA"
    sys_version = ""

    def setup(self):
        super().setup()
        self.connection.settimeout(20)

    def log_message(self, fmt, *args):
        return

    def send(self, code, payload, mime="application/json"):
        self.send_response(code)
        for key, value in SECURITY_HEADERS.items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Content-Type", mime)
        self.end_headers()
        self.wfile.write(payload)

    def json(self, document, code=200):
        self.send(code, json.dumps(document, ensure_ascii=False).encode("utf-8"))

    def send_error(self, code, message=None, explain=None):
        self.json({"error": "The local request could not be completed."}, code)

    def body(self, limit=MAX_UPLOAD):
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or self.headers.get("Transfer-Encoding"):
            raise ValueError("A single content length is required.")
        raw_length = lengths[0]
        if not raw_length.isascii() or not raw_length.isdecimal() or len(raw_length) > 10:
            raise ValueError("Invalid content length.")
        length = int(raw_length)
        if length > limit:
            raise ValueError("The request exceeds its size limit.")
        data = self.rfile.read(length)
        if len(data) != length:
            raise ValueError("The request was incomplete.")
        return data

    def json_body(self):
        if self.headers.get_content_type() != "application/json":
            raise ValueError("The request needs a JSON document.")
        data = json.loads(self.body(16_384))
        if not isinstance(data, dict):
            raise ValueError("A JSON object is required.")
        return data
