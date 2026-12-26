"""HTTP over a filesystem socket, isolated from the host network in production."""

import argparse
import contextlib
import fcntl
import json
import os
import re
import shutil
import socket
import socketserver
import sqlite3
import stat
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from . import analysis, assistant, estimates, gwas, importer, population, references, report, storage
from .http_common import BoundedThreads, Handler
from .vault_security import require_private_vault

ASSETS = Path(__file__).parent / "static"
STATIC = {"/": ("index.html", "text/html; charset=utf-8"), "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/style.css": ("style.css", "text/css; charset=utf-8"),
          "/i18n.js": ("i18n.js", "text/javascript; charset=utf-8")}


PROFILE_ID = re.compile(r"[a-z0-9-]{1,32}")


class State:
    def __init__(self, vault, reference_dir, demo, ollama, clamav):
        self.vault_dir = vault
        self.vault = vault / "vault.sqlite"
        self.ref_dir = reference_dir
        self.demo = demo
        self.ollama = ollama
        self.clamav = clamav
        self.mutation = threading.RLock()
        storage.initialize(self.vault)

    # Profiles: "main" is the original vault.sqlite; every other person has vault/profiles/<id>.sqlite.
    # New profiles are created only through the local socket (dna.local_import --create), never from a browser.
    def profile_path(self, profile, create=False):
        if not isinstance(profile, str) or not PROFILE_ID.fullmatch(profile):
            raise ValueError("Unknown profile.")
        if profile == "main":
            return self.vault
        path = self.vault_dir / "profiles" / f"{profile}.sqlite"
        if not path.is_file():
            if not create:
                raise ValueError("Unknown profile.")
            path.parent.mkdir(mode=0o700, exist_ok=True)
            storage.initialize(path)
        return path

    def profiles(self):
        names = {}
        with contextlib.suppress(OSError, ValueError):
            names = json.loads((self.vault_dir / "profiles.json").read_text(encoding="utf-8"))
        found = ["main"] + sorted(path.stem for path in (self.vault_dir / "profiles").glob("*.sqlite")
                                  if PROFILE_ID.fullmatch(path.stem) and path.stem != "main")
        return [{"id": key, "label": str(names.get(key) or ("Me" if key == "main" else key.capitalize()))[:40]} for key in found]

    def name_profile(self, profile, label):
        if not isinstance(label, str) or not 1 <= len(label.strip()) <= 40:
            raise ValueError("Profile names need 1 to 40 characters.")
        path = self.vault_dir / "profiles.json"
        with self.mutation:
            names = {}
            with contextlib.suppress(OSError, ValueError):
                names = json.loads(path.read_text(encoding="utf-8"))
            names[profile] = label.strip()
            temp = path.with_suffix(".tmp")
            temp.write_text(json.dumps(names, ensure_ascii=False), encoding="utf-8")
            temp.replace(path)

    def scan(self, blob, extension):
        if not self.clamav:
            return
        with tempfile.NamedTemporaryFile(dir="/tmp", suffix=extension) as temp:
            temp.write(blob)
            temp.flush()
            result = subprocess.run(
                ["clamscan", "--no-summary", "--tempdir=/tmp", "--database=/signatures", "--max-filesize=80M",
                 "--max-scansize=128M", temp.name],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=45, check=False,
            )
        if result.returncode:
            raise ValueError("Offline malware screening did not clear the file.")


def small_fields(document, keys):
    result = {}
    for key in keys:
        value = document.get(key, "")
        if not isinstance(value, str) or len(value) > 160:
            raise ValueError("A search filter is invalid.")
        if value.strip():
            result[key] = value.strip()
    return result


class Worker(Handler):
    def do_GET(self):
        if self.path in STATIC:
            name, mime = STATIC[self.path]
            self.send(200, (ASSETS / name).read_bytes(), mime)
        elif self.path == "/api/status":
            self.run_action(self.status)
        elif self.path == "/api/history":
            self.run_action(self.history)
        else:
            self.send_error(404)

    def do_POST(self):
        actions = {"/api/import": self.import_dna, "/api/demo": self.load_demo,
                   "/api/delete": self.delete, "/api/ask": self.ask, "/api/calls": self.calls,
                   "/api/evidence": self.evidence, "/api/health-check": self.health_check,
                   "/api/record": self.record, "/api/recheck-record": self.recheck_record,
                   "/api/research": self.research, "/api/web-explain": self.web_explain,
                   "/api/population": self.population, "/api/gwas": self.gwas,
                   "/api/estimates": self.estimates, "/api/report": self.plain_report}
        if action := actions.get(self.path):
            self.run_action(action)
        else:
            self.send_error(404)

    def run_action(self, action):
        state = self.server.state
        try:
            self.profile = self.headers.get("X-Profile") or "main"
            creating = self.path == "/api/import" and self.headers.get("X-Create-Profile") == "yes"
            path = state.profile_path(self.profile, create=creating)
            if creating and self.headers.get("X-Profile-Name"):
                state.name_profile(self.profile, self.headers["X-Profile-Name"])
            with contextlib.closing(storage.connect(path)) as db:
                db.execute("PRAGMA trusted_schema=OFF")
                self.json(action(db, state))
        except importer.ImportError as exc:
            self.json({"error": str(exc)}, 422)
        except ValueError:
            self.json({"error": "Check the file, request fields and selected options."}, 400)
        except subprocess.TimeoutExpired:
            self.json({"error": "The offline malware scan timed out."}, 422)
        except (OSError, sqlite3.Error):
            self.json({"error": "The local data operation failed or reached its time limit."}, 503)

    def status(self, db, state):
        db.execute("BEGIN")
        ready = analysis.attach(db, state.ref_dir / "current.sqlite")
        files = {path.name: path.stat().st_size for path in state.ref_dir.glob("*.sqlite") if path.is_file()}
        memory = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith(("MemTotal:", "MemAvailable:")):
                pieces = line.split()
                memory[pieces[0].removesuffix(":")] = int(pieces[1]) * 1024
        report = storage.current_report(db)
        return {"report": report, "chromosomes": storage.chromosome_summary(db, report), "modules": analysis.modules(db) if ready else [],
                "references": files, "vault_bytes": state.profile_path(self.profile).stat().st_size,
                "profile": self.profile, "profiles": state.profiles(),
                "vault_free": shutil.disk_usage(state.vault_dir).free, "ram": memory,
                "model": state.ollama.status(), "demo": state.demo,
                "network": "fixture" if state.demo else "loopback-only worker",
                "clamav": state.clamav, "cpus": len(os.sched_getaffinity(0))}

    def import_dna(self, db, state):
        if state.demo:
            raise ValueError("The demo only loads the built-in synthetic file.")
        ext = self.headers.get("X-File-Extension", "").lower()
        if self.headers.get_content_type() != "application/octet-stream" or ext not in (importer.TEXT_EXTS | {".zip"}):
            raise ValueError("Choose CSV, TSV, TXT or ZIP.")
        blob = self.body()
        with state.mutation:
            if storage.current_report(db) and self.headers.get("X-Replace-Dataset") != "yes":
                raise importer.ImportError("Replacing the current DNA dataset and history requires confirmation.")
            state.scan(blob, ext)
            return storage.import_file(db, blob, ext, self.headers.get("X-Genome-Build", ""),
                                       self.headers.get("X-Genotype-Strand", ""))

    def load_demo(self, db, state):
        self.json_body()
        if not state.demo:
            raise ValueError("The fixture loader requires demo mode.")
        with state.mutation:
            return storage.import_file(db, storage.SYNTHETIC_DNA, ".csv", synthetic=True)

    def delete(self, db, state):
        if self.json_body().get("confirm") != "DELETE":
            raise ValueError("Deletion needs explicit confirmation.")
        with state.mutation:
            storage.delete(db)
        return {"deleted": True}

    def history(self, db, state):
        rows = db.execute("SELECT id,asked_at,question,result FROM history ORDER BY id DESC LIMIT 20")
        return {"items": [{"id": row[0], "asked_at": row[1], "question": row[2],
                           "result": json.loads(row[3])} for row in rows]}

    def calls(self, db, state):
        body = self.json_body()
        fields = small_fields(body, ("rsid", "chrom", "genotype", "status"))
        offset = body.get("offset", 0)
        if type(offset) is not int:
            raise ValueError("Offset must be an integer.")
        return {"items": analysis.get_calls(db, fields | {"offset": offset})}

    def reference_query(self, db, state, *, timeout=10):
        deadline = time.monotonic() + timeout
        db.set_progress_handler(lambda: int(time.monotonic() > deadline), 30_000)
        db.execute("BEGIN")
        if not analysis.attach(db, state.ref_dir / "current.sqlite"):
            return False, storage.current_report(db)
        return True, storage.current_report(db)

    def evidence(self, db, state):
        body = self.json_body()
        fields = small_fields(body, ("rsid", "gene", "trait", "topic", "source", "classification"))
        exists, report = self.reference_query(db, state)
        return {"items": analysis.select_records(db, report, **fields, personal=body.get("personal") is True)
                if exists else []}

    def health_check(self, db, state):
        body = self.json_body()
        offset = body.get("offset", 0)
        topic, followup = body.get("topic", "health"), body.get("followup", False)
        only_trusted = body.get("trusted", False)
        include_benign = body.get("include_benign", False)
        if type(only_trusted) is not bool or type(include_benign) is not bool:
            raise ValueError("Invalid trusted filter.")
        if type(offset) is not int or not 0 <= offset <= importer.MAX_ROWS:
            raise ValueError("Invalid health results offset.")
        if not isinstance(topic, str) or topic not in analysis.TOPICS or type(followup) is not bool:
            raise ValueError("Invalid insight topic or filter.")
        exists, report = self.reference_query(db, state, timeout=30)
        return analysis.review_measured_health(db, report, reference_ready=exists, offset=offset,
                                               topic=topic, followup=followup, only_trusted=only_trusted,
                                               include_benign=include_benign)

    def record(self, db, state):
        key = self.json_body().get("id")
        if type(key) is not int or not 1 <= key < 2**63:
            raise ValueError("Invalid reference record identifier.")
        exists, report = self.reference_query(db, state)
        return {"item": analysis.source_record(db, key, report) if exists else None}

    def recheck_record(self, db, state):
        body = self.json_body()
        key = body.get("id")
        if type(key) is not int or not 1 <= key < 2**63:
            raise ValueError("Invalid reference record identifier.")
        expected = small_fields(body, ("accession", "version", "build"))
        exists, report = self.reference_query(db, state, timeout=30)
        if not report or not exists:
            return {"status": "unavailable"}
        item = analysis.source_record(db, key, report)
        if not item or expected != {field: item[field] for field in ("accession", "version", "build")}:
            return {"status": "reference_changed"}
        return storage.recheck_original(db, report, item["observation"].get("marker") or item["rsid"])

    def research(self, db, state):
        self.json_body()
        exists, report = self.reference_query(db, state)
        previous = exists and analysis.attach(db, state.ref_dir / "previous.sqlite", "previous")
        findings = analysis.select_records(db, report, personal=True, recent=True, limit=100) if previous else []
        return {"previous": previous, "items": [r for r in findings if r["observation"]["status"] == "matched"][:30]}

    def population(self, db, state):
        self.json_body()
        report = storage.current_report(db)
        if not report:
            return {"status": "empty"}
        return {"status": "ready", **population.report(db, state.ref_dir, report["sha256"])}

    def plain_report(self, db, state):
        language = self.json_body().get("language")
        current = storage.current_report(db)
        if not current:
            return {"status": "empty"}
        return report.report(db, state, current["sha256"], "de" if language == "de" else "en")

    def estimates(self, db, state):
        self.json_body()
        report = storage.current_report(db)
        if not report:
            return {"status": "empty", "items": []}
        return estimates.results(state.vault_dir, report["sha256"])

    def gwas(self, db, state):
        body = self.json_body()
        topic, offset = body.get("topic", ""), body.get("offset", 0)
        if type(offset) is not int or not 0 <= offset <= 1_000_000:
            raise ValueError("Offset must be a small integer.")
        if not storage.current_report(db):
            return {"status": "empty", "items": [], "total": 0}
        return gwas.matches(db, state.ref_dir, topic, offset)

    def web_explain(self, db, state):
        document = self.json_body()
        gene, rsid, condition = (document.get(key, "") for key in ("gene", "rsid", "condition"))
        language = document.get("language", "en")
        if (not all(isinstance(value, str) and len(value) <= 300 for value in (gene, rsid, condition))
                or language not in assistant.LANGUAGE_NAMES):
            raise ValueError("The explanation request is invalid.")
        missing = document.get("missing", [])
        if not isinstance(missing, list) or len(missing) > 4 or not all(isinstance(name, str) and len(name) <= 40 for name in missing):
            raise ValueError("The missing-source list is invalid.")
        return assistant.web_explanation(gene, rsid, condition, language, document.get("sources"), state.ollama, missing)

    def ask(self, db, state):
        prompt = self.json_body()
        question, language = prompt.get("question", ""), prompt.get("language", "en")
        if not isinstance(question, str) or not 1 <= len(question.strip()) <= 1000 or language not in assistant.LANGUAGES:
            raise ValueError("The question or language is invalid.")
        question = question.strip()
        with state.mutation:
            exists, report = self.reference_query(db, state)
            db.set_progress_handler(None, 0)
            answer = assistant.answer(db, report, exists, question, language, state.ollama)
            db.execute("INSERT INTO history (question,result) VALUES (?,?)",
                       (question, json.dumps(answer, ensure_ascii=False)))
            db.execute("DELETE FROM history WHERE id NOT IN (SELECT id FROM history ORDER BY id DESC LIMIT 100)")
            db.commit()
        return answer


class UnixServer(BoundedThreads, socketserver.UnixStreamServer):
    pass


def require_loopback_only():
    if {name for _, name in socket.if_nameindex()} != {"lo"}:
        raise SystemExit("The DNA worker requires a network namespace containing only loopback.")


def launch(vault, reference_dir, socket_path, demo, ollama, clamav=False):
    if not demo:
        require_loopback_only()
        try:
            require_private_vault(vault)
        except (ValueError, OSError) as exc:
            raise SystemExit("The DNA worker requires a private LUKS-backed vault.") from exc
    os.umask(0o077)
    vault.mkdir(parents=True, exist_ok=True)
    if stat.S_IMODE(vault.stat().st_mode) & 0o077:
        raise SystemExit("The private vault directory must have mode 0700.")
    socket_path.parent.mkdir(parents=True, exist_ok=True)
    if stat.S_IMODE(socket_path.parent.stat().st_mode) & 0o077:
        raise SystemExit("The Unix socket directory must have mode 0700.")
    if not demo and (vault.resolve() == reference_dir.resolve() or vault.resolve() in reference_dir.resolve().parents):
        raise SystemExit("Keep the reference mount outside the private vault.")
    with (socket_path.parent / ".engine.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if socket_path.exists() and not socket_path.is_socket():
            raise SystemExit("The configured worker socket path is occupied.")
        socket_path.unlink(missing_ok=True)
        if demo:
            reference_dir.mkdir(parents=True, exist_ok=True)
            snapshot = reference_dir / "current.sqlite"
            if not snapshot.exists():
                references.build_snapshot([references.SYNTHETIC_MODULE], reference_dir, snapshot, synthetic=True)
        names = reference_dir / "gene_names.json"
        if names.is_file() and names.stat().st_size < 64 * 1024 * 1024:
            try:
                analysis.GENE_NAMES = json.loads(names.read_text(encoding="utf-8"))["genes"]
            except (ValueError, KeyError, OSError):
                analysis.GENE_NAMES = {}
        with UnixServer(str(socket_path), Worker) as server:
            server.state = State(vault, reference_dir, demo, ollama, clamav)
            try:
                server.serve_forever()
            finally:
                socket_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=Path, required=True)
    parser.add_argument("--references", type=Path, required=True)
    parser.add_argument("--socket", type=Path, required=True)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    context = int(os.environ.get("DNA_CONTEXT", "4096"))
    port = int(os.environ.get("DNA_OLLAMA_PORT", "11434"))
    if not 1024 <= context <= 16_384 or not 1024 <= port <= 65535:
        parser.error("Context or Ollama port is outside the supported range.")
    ollama = assistant.Ollama(enabled=not args.demo and os.environ.get("DNA_USE_OLLAMA") == "1",
                              tag=os.environ.get("DNA_MODEL", ""), quantization=os.environ.get("DNA_QUANTIZATION", ""),
                              context=context, port=port)
    launch(args.vault, args.references, args.socket, args.demo, ollama,
           clamav=not args.demo and os.environ.get("DNA_CLAMAV") == "1")


if __name__ == "__main__":
    main()
