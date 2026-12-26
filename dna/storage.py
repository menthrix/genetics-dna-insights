"""Transactional vault storage. The production mount is supplied by the host."""

import hashlib
import contextlib
import json
import sqlite3

from . import importer

SCHEMA = """
CREATE TABLE IF NOT EXISTS dataset (
    id INTEGER PRIMARY KEY CHECK(id=1), original BLOB NOT NULL,
    extension TEXT NOT NULL, sha256 TEXT NOT NULL, report TEXT NOT NULL,
    synthetic INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS calls (
    marker TEXT NOT NULL, chrom TEXT NOT NULL, pos INTEGER NOT NULL,
    call TEXT NOT NULL, status TEXT NOT NULL, PRIMARY KEY(marker,chrom,pos)
);
CREATE INDEX IF NOT EXISTS call_position ON calls(chrom,pos);
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY, asked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    question TEXT NOT NULL, result TEXT NOT NULL
);
"""
SYNTHETIC_DNA = b"""# Synthetic data generated for application testing
# Reference genome build: GRCh38
# Strand: forward
RSID,CHROMOSOME,POSITION,RESULT
rs999900001,1,10001,AG
rs999900002,1,10002,CT
rs999900003,2,20001,AA
rs999900004,2,20002,--
rs999900005,3,30001,TT
rs999900006,X,40001,G
rs999900007,7,50001,CC
rs999900008,7,50002,TT
rs999900008,7,50002,CC
"""


def connect(path):
    db = sqlite3.connect(path, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA secure_delete=ON")
    db.execute("PRAGMA temp_store=MEMORY")
    db.execute("PRAGMA cache_size=-16384")
    return db


def initialize(path):
    with contextlib.closing(connect(path)) as db, db:
        db.executescript(SCHEMA)


def import_file(db, blob, extension, build="", strand="", synthetic=False):
    if build not in {"", "GRCh37", "GRCh38"} or strand not in {"", "forward", "reverse"}:
        raise importer.ImportError("Invalid reference metadata selection.")
    meta, counts, rows = importer.parse(blob, extension, build, strand)
    digest = hashlib.sha256(blob).hexdigest()
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM calls")
        batch = []
        parsed_count = 0
        try:
            for row in rows:
                parsed_count += 1
                batch.append(row)
                if len(batch) == 4096:
                    insert_batch(db, batch)
                    batch.clear()
            insert_batch(db, batch)
        finally:
            rows.close()
        count = db.execute("SELECT COUNT(*) FROM calls").fetchone()[0]
        if not count:
            raise importer.ImportError("No readable genotype records were found.")
        duplicate_count = parsed_count - count
        db.execute("""
            UPDATE calls SET status='conflict'
            WHERE marker IN (SELECT marker FROM calls GROUP BY marker HAVING COUNT(*) > 1)
               OR (chrom,pos) IN (
                  SELECT chrom,pos FROM calls WHERE status='valid'
                  GROUP BY chrom,pos HAVING COUNT(DISTINCT call) > 1
               )
        """)
        status = dict(db.execute("SELECT status, COUNT(*) FROM calls GROUP BY status"))
        report = meta | {
            "quality": dict(counts), "statuses": status, "unique_loci": count,
            "duplicate_rows": max(0, duplicate_count), "sha256": digest,
            "coverage": dict(db.execute("SELECT chrom, COUNT(*) FROM calls WHERE status='valid' GROUP BY chrom")),
            "synthetic": synthetic,
        }
        db.execute("DELETE FROM dataset")
        db.execute("DELETE FROM history")
        db.execute("INSERT INTO dataset VALUES (1,?,?,?,?,?)",
                   (blob, extension, digest, json.dumps(report), int(synthetic)))
    return report


def insert_batch(db, batch):
    db.executemany("""
        INSERT INTO calls VALUES (?,?,?,?,?)
        ON CONFLICT(marker,chrom,pos) DO UPDATE SET status='conflict'
        WHERE calls.call <> excluded.call OR calls.status <> excluded.status
    """, batch)


def current_report(db):
    result = db.execute("SELECT report FROM dataset").fetchone()
    return json.loads(result[0]) if result else None


_CHROMOSOME_CACHE = {}


def chromosome_summary(db, report):
    """Per-chromosome call counts and heterozygosity, cached per imported file digest."""
    if not report:
        return {}
    key = report["sha256"]
    if key not in _CHROMOSOME_CACHE:
        rows = db.execute("""
            SELECT chrom, COUNT(*), SUM(status='valid'),
                   SUM(length(call)=2 AND call GLOB '[ACGT][ACGT]'),
                   SUM(length(call)=2 AND call GLOB '[ACGT][ACGT]' AND substr(call,1,1)<>substr(call,2,1))
            FROM calls GROUP BY chrom
        """)
        _CHROMOSOME_CACHE.clear()
        _CHROMOSOME_CACHE[key] = {chrom: {"rows": total, "valid": valid or 0, "two_letter": pairs or 0,
                                          "heterozygous": het or 0}
                                  for chrom, total, valid, pairs, het in rows}
    return _CHROMOSOME_CACHE[key]


def recheck_original(db, report, marker):
    """Reparse the stored import and compare just one marker to its indexed call."""
    item = db.execute("SELECT original,extension,sha256 FROM dataset WHERE id=1").fetchone()
    if not item or not marker:
        return {"status": "unavailable"}
    blob, extension, digest = item
    if hashlib.sha256(blob).hexdigest() != digest:
        return {"status": "integrity_failed"}
    selected_build = report["build"] if report["build_origin"] == "user-declared" else ""
    selected_strand = report["strand"] if report["strand_origin"] == "user-declared" else ""
    _, _, rows = importer.parse(blob, extension, selected_build, selected_strand)
    original = None
    conflicting = False
    count = 0
    with contextlib.closing(rows):
        for key, chrom, pos, call, status in rows:
            if key != marker:
                continue
            count += 1
            current = (chrom, pos, call, status)
            if original is None:
                original = current
            elif original != current:
                conflicting = True
    stored = [tuple(row) for row in db.execute(
        "SELECT chrom,pos,call,status FROM calls WHERE marker=? LIMIT 2", (marker,)
    )]
    outcome = {"integrity": True, "file_rows": count, "marker": marker, "build": report["build"]}
    if conflicting:
        return outcome | {"status": "conflicting"}
    if not original:
        return outcome | {"status": "differs" if stored else "no_call"}
    chrom, pos, call, status = original
    return outcome | {"status": "agrees" if stored == [original] else "differs",
                      "chrom": chrom, "pos": pos, "genotype": call, "call_status": status}


def delete(db):
    with db:
        db.execute("DELETE FROM calls")
        db.execute("DELETE FROM dataset")
        db.execute("DELETE FROM history")
    db.execute("VACUUM")


def backup(source, destination):
    with contextlib.closing(connect(source)) as source_db, contextlib.closing(connect(destination)) as backup_db:
        source_db.backup(backup_db)
