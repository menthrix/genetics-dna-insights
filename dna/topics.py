"""Precompute the ranked public records used by the dashboard's fixed topics."""

import argparse
import contextlib
import hashlib
import heapq
import json
import os
import sqlite3
import tempfile
from pathlib import Path

TOPICS = {
    "metabolism": ("caffeine", "caffein", "caffeina", "koffein", "metabolism", "stoffwechsel"),
    "nutrition": ("lactose", "lactos", "lattos", "laktos", "nutrition", "nutriz", "ernähr", "vitamin"),
    "sleep": ("sleep", "sonno", "schlaf", "circadian"),
    "traits": ("physical", "texture", "hair", "pigment", "traits", "tratti", "merkmale", "körper"),
    "medication": ("medicat", "farmac", "arznei", "medikament", "pharmaco"),
    "health": ("health", "clinical", "clinica", "salute", "gesundheit", "krankheit", "disease"),
    "population": ("frequency", "uncommon", "rare", "populat", "frequenz", "häufig", "frequenza", "raro"),
}
SOURCE_FILTERS = {
    "health": {"ClinVar", "ClinGen"}, "population": {"gnomAD"},
    "medication": {"ClinPGx", "CPIC", "PharmVar"},
}
INDEX_LIMIT = 120
ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def index_path(snapshot):
    return snapshot.with_suffix(".topics.json")


def fingerprint(db, schema):
    sql = "SELECT id,source,version,metadata FROM modules ORDER BY id"
    if schema == "refs":
        sql = sql.replace("FROM modules", "FROM refs.modules")
    elif schema != "main":
        raise ValueError("Invalid reference schema.")
    state = [1, TOPICS, {name: sorted(sources) for name, sources in SOURCE_FILTERS.items()},
             [tuple(row) for row in db.execute(sql)]]
    return hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()


def collect(db):
    candidates = {name: [] for name in TOPICS}
    included = {module: {topic for topic, sources in SOURCE_FILTERS.items() if source in sources}
                for module, source in db.execute("SELECT id,source FROM modules")}
    topics = [(name, tuple(words), candidates[name]) for name, words in TOPICS.items()]
    for key, module, trait, rank in db.execute("SELECT id,module,trait,rank FROM records"):
        ordering = (rank, -key)
        label = trait.translate(ASCII_LOWER)
        source_topics = included[module]
        for name, words, heap in topics:
            if len(heap) == INDEX_LIMIT and heap[0] >= ordering:
                continue
            if name not in source_topics and not any(word in label for word in words):
                continue
            if len(heap) < INDEX_LIMIT:
                heapq.heappush(heap, ordering)
            else:
                heapq.heapreplace(heap, ordering)
    return {
        "fingerprint": fingerprint(db, "main"),
        "topics": {name: [-key for _, key in sorted(heap, reverse=True)] for name, heap in candidates.items()},
    }


def publish(path, document):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as pending:
        temporary = Path(pending.name)
        try:
            json.dump(document, pending, separators=(",", ":"))
            pending.flush()
            os.fsync(pending.fileno())
            os.chmod(temporary, 0o644)
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def lookup(db, topic, limit, offset):
    if offset + limit > INDEX_LIMIT:
        return None
    snapshot = next((Path(row[2]) for row in db.execute("PRAGMA database_list") if row[1] == "refs"), None)
    if not snapshot:
        return None
    try:
        index = index_path(snapshot)
        if index.stat().st_size > 64 * 1024:
            return None
        document = json.loads(index.read_text(encoding="utf-8"))
        if document["fingerprint"] != fingerprint(db, "refs"):
            return None
        ids = document["topics"][topic]
        if not isinstance(ids, list) or len(ids) > INDEX_LIMIT or any(
                type(key) is not int or not 1 <= key < 2**63 for key in ids):
            return None
        return ids
    except (OSError, ValueError, TypeError, KeyError):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    snapshot = args.snapshot.resolve(strict=True)
    identity = snapshot.stat()
    with contextlib.closing(sqlite3.connect(snapshot.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        document = collect(db)
    if not os.path.samestat(identity, snapshot.stat()):
        raise SystemExit("The public snapshot changed while indexing. Run the indexer again.")
    publish(index_path(snapshot), document)
    print("Indexed " + ", ".join(f"{topic}={len(matches)}" for topic, matches in document["topics"].items()))


if __name__ == "__main__":
    main()
