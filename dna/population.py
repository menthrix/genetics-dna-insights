"""Ancestry estimate and paternal (Y) haplogroup from local public references.

Ancestry: supervised admixture with fixed reference allele frequencies (1000 Genomes phase 3),
fitted by EM, first across world regions and then, when there is enough European signal,
across the five European reference groups. Pure Python: the worker has no numeric libraries,
so it uses a few thousand of the most informative, spaced-out SNPs.

Y haplogroup: ISOGG marker list (via Yleaf, GPL-3.0). Each measured marker is derived or
ancestral; the deepest branch whose path is supported by derived markers is reported.
"""

import json
import math
import re
import sqlite3
import threading
from pathlib import Path

REGIONS = {
    "Europe": ("TSI", "IBS", "GBR", "CEU", "FIN"),
    "Africa": ("YRI", "LWK", "GWD", "MSL", "ESN"),
    "East Asia": ("CHB", "JPT", "CHS", "CDX", "KHV"),
    "South Asia": ("GIH", "PJL", "BEB", "STU", "ITU"),
    "Indigenous Americas": ("PEL",),
}
EUROPE = REGIONS["Europe"]
COMPLEMENT = str.maketrans("ACGT", "TGCA")
_cache = {}
_lock = threading.Lock()


# ---------------------------------------------------------------- reference loading

def load_reference(path, region_snps=6000, europe_snps=6000, spacing=200_000):
    """Pick spaced, informative SNPs once per reference file. Independent of any person."""
    key = ("reference", str(path), Path(path).stat().st_mtime)
    with _lock:
        if key in _cache:
            return _cache[key]
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        populations = {code: idx for code, idx in db.execute("SELECT code, idx FROM populations")}
        names = {code: (name, region) for code, name, region in db.execute("SELECT code, name, region FROM populations")}
        region_idx = {region: [populations[c] for c in codes] for region, codes in REGIONS.items()}
        europe_idx = [populations[c] for c in EUROPE]
        rows = []
        for snp_id, chrom, pos, ref, alt, counts, totals in db.execute(
                "SELECT id, chrom, pos, ref, alt, alt_counts, totals FROM snps"):
            counts = [int(v) for v in counts.split(",")]
            totals = [int(v) for v in totals.split(",")]
            region_f = []
            for idx in region_idx.values():
                n, t = sum(counts[i] for i in idx), sum(totals[i] for i in idx)
                region_f.append((n + .5) / (t + 1))
            europe_f = [(counts[i] + .5) / (totals[i] + 1) for i in europe_idx]
            rows.append((snp_id, chrom, pos, ref, alt, region_f, europe_f))
        holdout = [(idx, sample, pop) for idx, sample, pop in db.execute("SELECT idx, sample, pop FROM holdout_samples ORDER BY idx")]
    finally:
        db.close()

    def spread(values):
        mean = sum(values) / len(values)
        return sum((v - mean) ** 2 for v in values) / (mean * (1 - mean) + 1e-6)

    def pick(column, limit):
        ranked = sorted(rows, key=lambda row: spread(row[column]), reverse=True)
        chosen, last = [], {}
        for row in ranked:
            chrom, pos = row[1], row[2]
            near = last.get(chrom, [])
            if any(abs(pos - other) < spacing for other in near):
                continue
            near.append(pos)
            last[chrom] = near
            chosen.append(row)
            if len(chosen) >= limit:
                break
        return chosen

    reference = {"regions": list(REGIONS), "europe": list(EUROPE), "names": names,
                 "region_snps": pick(5, region_snps), "europe_snps": pick(6, europe_snps), "holdout": holdout}
    with _lock:
        _cache[key] = reference
    return reference


# ---------------------------------------------------------------- estimation

def alt_dosage(call, ref, alt):
    if len(call) != 2:
        return None
    letters = set(call)
    if not letters <= {ref, alt}:
        flipped = call.translate(COMPLEMENT)
        if {ref, alt} in ({"A", "T"}, {"C", "G"}) or not set(flipped) <= {ref, alt}:
            return None
        call = flipped
    return call.count(alt)


def fit(genotypes, iterations=400, tolerance=1e-6):
    """EM for admixture proportions with fixed frequencies. genotypes: [(g, [f_k...]), ...]."""
    if not genotypes:
        return []
    k = len(genotypes[0][1])
    q = [1 / k] * k
    for _ in range(iterations):
        totals = [0.0] * k
        for g, freqs in genotypes:
            p = sum(qk * fk for qk, fk in zip(q, freqs))
            p = min(max(p, 1e-9), 1 - 1e-9)
            a, b = g / p, (2 - g) / (1 - p)
            for i in range(k):
                totals[i] += q[i] * (a * freqs[i] + b * (1 - freqs[i]))
        new = [value / (2 * len(genotypes)) for value in totals]
        change = max(abs(x - y) for x, y in zip(new, q))
        q = new
        if change < tolerance:
            break
    return q


def log_likelihood(genotypes, index):
    total = 0.0
    for g, freqs in genotypes:
        f = freqs[index]
        total += g * math.log(f) + (2 - g) * math.log(1 - f)
    return total


def estimate(reference, lookup):
    """lookup(chrom, pos, snp_id) -> two-letter call or None."""
    regions, europe = [], []
    for snp_id, chrom, pos, ref, alt, region_f, europe_f in reference["region_snps"]:
        call = lookup(chrom, pos, snp_id)
        dose = alt_dosage(call, ref, alt) if call else None
        if dose is not None:
            regions.append((dose, region_f))
    for snp_id, chrom, pos, ref, alt, region_f, europe_f in reference["europe_snps"]:
        call = lookup(chrom, pos, snp_id)
        dose = alt_dosage(call, ref, alt) if call else None
        if dose is not None:
            europe.append((dose, europe_f))
    region_q = fit(regions)
    result = {"markers_used": len(regions), "regions": [], "europe": None}
    if not region_q:
        return result
    result["regions"] = sorted(({"name": name, "share": round(share, 4)} for name, share in zip(reference["regions"], region_q)),
                               key=lambda item: -item["share"])
    europe_share = region_q[reference["regions"].index("Europe")]
    if europe_share >= .2 and europe:
        europe_q = fit(europe)
        closest = max(range(len(reference["europe"])), key=lambda i: log_likelihood(europe, i))
        result["europe"] = {
            "markers_used": len(europe),
            "groups": sorted(({"code": code, "name": reference["names"][code][0], "share": round(share, 4)}
                              for code, share in zip(reference["europe"], europe_q)), key=lambda item: -item["share"]),
            "closest": reference["names"][reference["europe"][closest]][0],
        }
    return result


def holdout_lookup(db_path, column):
    """Genotypes of one held-out reference person, for validation only."""
    db = sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    calls = {}
    for snp_id, ref, alt, holdout in db.execute("SELECT id, ref, alt, holdout FROM snps"):
        g = holdout[column]
        calls[snp_id] = {"0": ref + ref, "1": ref + alt, "2": alt + alt}.get(g)
    db.close()
    return lambda chrom, pos, snp_id: calls.get(snp_id)


# ---------------------------------------------------------------- Y haplogroup

BACKBONE = {
    "A00": "Root", "A0-T": "Root", "A0": "A0-T", "A1": "A0-T", "A1a": "A1", "A1b": "A1", "A1b1": "A1b", "BT": "A1b",
    "B": "BT", "CT": "BT", "DE": "CT", "D": "DE", "E": "DE", "CF": "CT", "C": "CF", "F": "CF", "GHIJK": "F",
    "G": "GHIJK", "HIJK": "GHIJK", "H": "HIJK", "IJK": "HIJK", "IJ": "IJK", "I": "IJ", "J": "IJ", "K": "IJK",
    "LT": "K", "L": "LT", "T": "LT", "K2": "K", "K2a": "K2", "NO": "K2a", "N": "NO", "O": "NO", "K2b": "K2",
    "K2b1": "K2b", "M": "K2b1", "S": "K2b1", "P": "K2b", "Q": "P", "R": "P", "K2c": "K2", "K2d": "K2", "K2e": "K2",
}
GROUP = re.compile(r"(\d+|[a-z]+)$")
Y_DESCRIPTIONS = [
    ("E1b1b1b2a1", "A branch of E1b1b (E-M123) found mainly in the Levant, Anatolia and the eastern Mediterranean, and in southern Europe including southern Italy and Sicily. It likely spread with Neolithic farmers and later Bronze Age and classical-era movements across the Mediterranean."),
    ("E1b1b1a1", "A branch of E1b1b (E-V13 and relatives) most common in the Balkans, Greece and southern Italy."),
    ("E1b1b1b1", "A branch of E1b1b (E-M81) most common in North Africa, with smaller shares in Iberia and Sicily."),
    ("R1b1a1b1a1a2", "A Western European branch of R1b (P312 and below), most common in Iberia, France, Britain, Ireland and northern Italy."),
    ("R1b1a1b1a1a1", "A branch of R1b (U106) most common in the Netherlands, Germany, England and Scandinavia."),
    ("R1b", "The most common father's line in Western Europe. It spread widely with Bronze Age migrations from the Pontic–Caspian steppe, about 4,500–5,000 years ago."),
    ("R1a", "Common in Eastern Europe, Scandinavia, Central and South Asia, linked to Bronze Age steppe migrations."),
    ("J2", "Common around the Mediterranean, the Near East and the Caucasus. In Italy it is especially frequent in the south and associated with early farming and later Mediterranean movements."),
    ("J1", "Most common in the Arabian Peninsula, the Levant and the Caucasus, and present at lower levels around the Mediterranean."),
    ("E1b1b", "Frequent in North Africa, the Horn of Africa, the Balkans and southern Europe, including southern Italy, Sicily and Sardinia."),
    ("E1b1a", "The most common father's line in West and Central Africa."),
    ("G2a", "Linked to the first farmers who brought agriculture from Anatolia to Europe about 8,000 years ago. Today common in the Caucasus, Sardinia and the Alps."),
    ("I2", "One of the oldest European lines, from Ice Age hunter-gatherers. Today common in the Balkans and in Sardinia."),
    ("I1", "Most common in Scandinavia and around the North Sea."),
    ("T1", "Found at low levels around the Mediterranean, the Near East and East Africa."),
    ("N1", "Common in Finland, the Baltic states and northern Russia, and in Siberia."),
    ("Q", "Common among Indigenous peoples of the Americas and in parts of Siberia and Central Asia."),
    ("O", "The most common father's line in East and Southeast Asia."),
    ("L", "Most common in South Asia, with smaller shares in the Middle East and the Alps."),
    ("H", "Mostly found in South Asia, with a small share among European Roma."),
    ("C", "Widespread at lower levels across Asia, Australia and the Americas."),
]


def y_parent(name):
    if name in BACKBONE:
        return BACKBONE[name]
    if name in ("Root", ""):
        return None
    shorter = GROUP.sub("", name)
    return shorter if shorter and shorter != name else None


def y_path(name):
    path = []
    while name:
        path.append(name)
        name = y_parent(name)
    return path


def load_y_markers(path):
    key = ("y", str(path), Path(path).stat().st_mtime)
    with _lock:
        if key in _cache:
            return _cache[key]
    markers = {}
    with open(path) as handle:
        for line in handle:
            fields = line.rstrip("\n").split("\t")
            if len(fields) < 7:
                continue
            _, name, group, pos, _, anc, der = fields[:7]
            if not pos.isdigit() or len(anc) != 1 or len(der) != 1 or not re.fullmatch(r"[A-T][A-Za-z0-9-]*", group):
                continue
            markers.setdefault(int(pos), []).append((name, group, anc, der))
    with _lock:
        _cache[key] = markers
    return markers


def y_haplogroup(markers, y_calls):
    """y_calls: {pos: two-letter call}. Returns the supported branch and its evidence."""
    support = {}
    tested = 0
    for pos, call in y_calls.items():
        if len(call) != 2 or call[0] != call[1] or pos not in markers:
            continue
        letter = call[0]
        for name, group, anc, der in markers[pos]:
            state = "derived" if letter == der else "ancestral" if letter == anc else None
            if state is None:
                continue
            tested += 1
            entry = support.setdefault(group, {"derived": [], "ancestral": []})
            entry[state].append(name)
    if not tested:
        return {"haplogroup": None, "tested": 0}
    best, best_score = None, -1e9
    for group, entry in support.items():
        if len(entry["derived"]) <= len(entry["ancestral"]):
            continue
        path = y_path(group)
        derived = sum(len(support.get(node, {}).get("derived", [])) for node in path)
        ancestral = sum(len(support.get(node, {}).get("ancestral", [])) for node in path)
        score = derived - 3 * ancestral + .01 * len(path)
        if score > best_score:
            best, best_score = group, score
    if best is None:
        return {"haplogroup": None, "tested": tested}
    path = y_path(best)
    on_path = [node for node in reversed(path) if support.get(node, {}).get("derived")]
    against = sum(len(support.get(node, {}).get("ancestral", [])) for node in path)
    major = next((prefix for prefix, _ in Y_DESCRIPTIONS if best.startswith(prefix)), None)
    description = next((text for prefix, text in Y_DESCRIPTIONS if best.startswith(prefix)), None)
    broad = next((node for node in path if len(node) == 1 and node.isalpha()), path[0])
    return {
        "haplogroup": best, "broad": broad, "major": major, "description": description, "tested": tested,
        "derived_on_path": sum(len(support[node]["derived"]) for node in on_path), "against_on_path": against,
        "path": on_path[-8:], "terminal_markers": support[best]["derived"][:6],
    }


# ---------------------------------------------------------------- worker entry point

def report(db, ref_dir, dataset_sha):
    stamps = tuple(path.stat().st_mtime if path.is_file() else 0 for path in
                   (Path(ref_dir) / "ancestry.sqlite", Path(ref_dir) / "ytree" / "isogg_positions_hg19.txt"))
    key = ("report", dataset_sha, stamps)
    with _lock:
        if key in _cache:
            return _cache[key]
    result = {"ancestry": None, "y": None, "mt": {"available": False}}
    ancestry_path = Path(ref_dir) / "ancestry.sqlite"
    if ancestry_path.is_file():
        reference = load_reference(ancestry_path)
        wanted = {(row[1], row[2]) for row in reference["region_snps"] + reference["europe_snps"]}
        calls = {}
        for chrom, pos, call in db.execute("SELECT chrom, pos, call FROM calls WHERE status='valid' AND chrom GLOB '[0-9]*'"):
            if (chrom, pos) in wanted:
                calls[(chrom, pos)] = call
        result["ancestry"] = estimate(reference, lambda chrom, pos, _id: calls.get((chrom, pos)))
        result["ancestry"]["reference"] = "1000 Genomes Project phase 3"
        meta = sqlite3.connect(ancestry_path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
        try:
            row = meta.execute("SELECT value FROM meta WHERE key='validation'").fetchone()
        finally:
            meta.close()
        result["ancestry"]["validation"] = json.loads(row[0]) if row else None
    y_path_file = Path(ref_dir) / "ytree" / "isogg_positions_hg19.txt"
    y_calls = {pos: call for pos, call in db.execute("SELECT pos, call FROM calls WHERE chrom='Y'")}
    if y_path_file.is_file() and y_calls:
        result["y"] = y_haplogroup(load_y_markers(y_path_file), y_calls)
        result["y"]["reference"] = "ISOGG Y-DNA tree markers (via Yleaf, GPL-3.0)"
    result["mt"]["markers"] = db.execute("SELECT count(*) FROM calls WHERE chrom='MT'").fetchone()[0]
    with _lock:
        _cache[key] = result
    return result
