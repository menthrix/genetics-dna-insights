"""Run the fixture workflow with AF_INET and AF_INET6 denied in the worker."""

import ctypes
import errno
import http.client
import json
import multiprocessing
import socket
import tempfile
import threading
import time
from pathlib import Path

from dna import assistant, gateway, server


def deny_ip_sockets():
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add_array.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int,
                                          ctypes.c_uint, ctypes.c_void_p]
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_release.argtypes = [ctypes.c_void_p]

    class Argument(ctypes.Structure):
        _fields_ = [("index", ctypes.c_uint), ("operator", ctypes.c_int),
                    ("value", ctypes.c_uint64), ("mask", ctypes.c_uint64)]

    rules = lib.seccomp_init(0x7FFF0000)  # Allow by default.
    if not rules:
        raise RuntimeError("Could not initialize the smoke test seccomp filter.")
    try:
        syscall = lib.seccomp_syscall_resolve_name(b"socket")
        for family in (socket.AF_INET, socket.AF_INET6):
            argument = Argument(0, 4, family, 0)  # Compare socket domain for equality.
            if lib.seccomp_rule_add_array(rules, 0x00050000 | errno.EPERM, syscall, 1, ctypes.byref(argument)):
                raise RuntimeError("Could not add the IP-socket denial.")
        if lib.seccomp_load(rules):
            raise RuntimeError("Could not load the smoke test seccomp filter.")
    finally:
        lib.seccomp_release(rules)


def isolated_worker(root, path):
    deny_ip_sockets()
    for family in (socket.AF_INET, socket.AF_INET6):
        try:
            socket.socket(family)
        except PermissionError:
            pass
        else:
            raise RuntimeError("IP socket creation was unexpectedly allowed.")
    server.launch(root / "vault", root / "refs", path, True, assistant.Ollama())


def request(port, path, body=None, headers=None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        request_headers = {"Content-Type": "application/json"} | (headers or {})
        connection.request("POST" if body is not None else "GET", path,
                           json.dumps(body) if body is not None else None, request_headers)
        with connection.getresponse() as response:
            raw = response.read()
            assert response.headers["Cache-Control"] == "no-store"
            payload = json.loads(raw) if response.headers["Content-Type"] == "application/json" else raw
            return response.status, payload
    finally:
        connection.close()


def main():
    with tempfile.TemporaryDirectory() as handle:
        root = Path(handle)
        path = root / "run" / "worker.sock"
        worker = multiprocessing.get_context("spawn").Process(target=isolated_worker, args=(root, path))
        worker.start()
        try:
            limit = time.monotonic() + 8
            while not path.exists():
                if not worker.is_alive() or time.monotonic() >= limit:
                    raise RuntimeError("The isolated worker did not come up.")
                time.sleep(.025)
            with gateway.LocalServer(0, path) as front:
                thread = threading.Thread(target=front.serve_forever)
                thread.start()
                port = front.server_address[1]
                try:
                    code, html = request(port, "/")
                    assert code == 200 and b"Ask My DNA" in html
                    assert request(port, "/app.js")[0] == 200
                    assert request(port, "/style.css")[0] == 200
                    assert request(port, "/api/status")[1]["demo"]
                    assert request(port, "/api/demo", {})[1]["unique_loci"] == 8
                    assert request(port, "/api/calls", {"rsid": "rs999900001"})[1]["items"][0]["call"] == "AG"
                    code, data = request(port, "/api/ask", {"question": "Wie wirkt Koffein?", "language": "de"})
                    assert code == 200 and data["language"] == "de" and len(data["evidence"]) == 1
                    assert data["evidence"][0]["observation"]["effect_detected"] is True
                    assert request(port, "/api/evidence", {"trait": "Lactose"})[1]["items"]
                    assert request(port, "/api/record", {"id": 1})[1]["item"]["accession"] == "DEMO-0001"
                    assert request(port, "/api/research", {})[1]["previous"] is False
                    assert len(request(port, "/api/history")[1]["items"]) == 1
                    assert request(port, "/api/delete", {"confirm": "DELETE"}, {"Origin": "http://example.test"})[0] == 403
                    assert request(port, "/api/delete", {"confirm": "DELETE"})[1]["deleted"]
                    assert request(port, "/api/history")[1]["items"] == []
                    assert request(port, "/api/status")[1]["report"] is None
                finally:
                    front.shutdown()
                    thread.join(timeout=3)
        finally:
            worker.terminate()
            worker.join(timeout=5)
    print("Synthetic browser HTTP workflow passed with IPv4 and IPv6 socket creation denied in the worker.")


if __name__ == "__main__":
    main()
