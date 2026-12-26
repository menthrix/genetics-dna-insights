"""Build the local ancestry reference from 1000 Genomes phase 3 (GRCh37).

Streams one chromosome at a time from the public 1000 Genomes FTP and keeps only the
positions listed in a positions file (the positions a consumer chip measures). For each
kept SNP it stores alternate-allele counts per population. Two people per population are
held out of the counts and stored as test genotypes, to check the estimator later.

The positions file holds chromosome and position only. No genotype from the vault is read.

  python3 build_1kg.py extract --positions P --chrom 22 --out DIR
  python3 build_1kg.py merge --dir DIR --out ancestry.sqlite
"""

import argparse
import json
import sqlite3
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np

BASE = "https://ftp.1000genomes.ebi.ac.uk/vol1/ftp/release/20130502/"
PANEL = BASE + "integrated_call_samples_v3.20130502.ALL.panel"
VCF = BASE + "ALL.chr{chrom}.phase3_shapeit2_mvncall_integrated_v5b.20130502.genotypes.vcf.gz"
POPULATIONS = {
    "TSI": ("Toscani in Italia", "Europe"), "IBS": ("Iberian in Spain", "Europe"),
    "GBR": ("British in England and Scotland", "Europe"), "CEU": ("Northern and Western European ancestry (Utah)", "Europe"),
    "FIN": ("Finnish in Finland", "Europe"),
    "YRI": ("Yoruba in Nigeria", "Africa"), "LWK": ("Luhya in Kenya", "Africa"), "GWD": ("Gambian in The Gambia", "Africa"),
    "MSL": ("Mende in Sierra Leone", "Africa"), "ESN": ("Esan in Nigeria", "Africa"),
    "ASW": ("African ancestry in the USA", "Admixed Americas"), "ACB": ("African Caribbean in Barbados", "Admixed Americas"),
    "CHB": ("Han Chinese in Beijing", "East Asia"), "JPT": ("Japanese in Tokyo", "East Asia"),
    "CHS": ("Southern Han Chinese", "East Asia"), "CDX": ("Chinese Dai in Xishuangbanna", "East Asia"),
    "KHV": ("Kinh in Ho Chi Minh City", "East Asia"),
    "GIH": ("Gujarati Indian in Houston", "South Asia"), "PJL": ("Punjabi in Lahore", "South Asia"),
    "BEB": ("Bengali in Bangladesh", "South Asia"), "STU": ("Sri Lankan Tamil in the UK", "South Asia"),
    "ITU": ("Indian Telugu in the UK", "South Asia"),
    "MXL": ("Mexican ancestry in Los Angeles", "Admixed Americas"), "PUR": ("Puerto Rican in Puerto Rico", "Admixed Americas"),
    "CLM": ("Colombian in Medellín", "Admixed Americas"), "PEL": ("Peruvian in Lima", "Admixed Americas"),
}
ORDER = list(POPULATIONS)
HOLDOUT_PER_POP = 2


def panel():
    with urllib.request.urlopen(urllib.request.Request(PANEL, headers={"User-Agent": "personal-dna-build"}), timeout=60) as response:
        lines = response.read().decode().splitlines()
    rows = [line.split("\t") for line in lines[1:] if line.strip()]
    return [(sample, pop) for sample, pop, *_ in rows]


def extract(positions_path, chrom, out_dir):
    wanted = set()
    with open(positions_path) as handle:
        for line in handle:
            c, p = line.split()
            if c == chrom:
                wanted.add(int(p))
    samples = panel()
    pop_of = dict(samples)
    held = {}
    for sample, pop in samples:
        held.setdefault(pop, [])
        if len(held[pop]) < HOLDOUT_PER_POP:
            held[pop].append(sample)
    held_samples = [s for pop in ORDER for s in held[pop]]
    process = subprocess.Popen(f"curl -sfL --retry 5 --retry-delay 20 '{VCF.format(chrom=chrom)}' | gzip -dc",
                               shell=True, stdout=subprocess.PIPE, bufsize=1 << 22)
    out = open(Path(out_dir) / f"chr{chrom}.tsv.part", "w")
    index = held_index = pop_index = None
    kept = 0
    for raw in process.stdout:
        if raw[:2] == b"##":
            continue
        if raw[:1] == b"#":
            header = raw.rstrip(b"\n").decode().split("\t")[9:]
            index = np.array([ORDER.index(pop_of[s]) if s not in held_samples else -1 for s in header])
            pop_index = index[index >= 0]
            mask = index >= 0
            held_index = [header.index(s) for s in held_samples]
            continue
        head = raw[:60].split(b"\t", 2)
        if int(head[1]) not in wanted:
            continue
        fields = raw.rstrip(b"\n").split(b"\t", 9)
        ref, alt, info = fields[3], fields[4], fields[7]
        if len(ref) != 1 or len(alt) != 1 or b"VT=SNP" not in info:
            continue
        genotypes = fields[9]
        if len(genotypes) != 4 * len(index) - 1:
            continue  # Not uniformly diploid phased calls.
        cells = np.frombuffer(genotypes + b"\t", dtype=np.uint8).reshape(-1, 4)
        dosage = (cells[:, 0] == 49).astype(np.int32) + (cells[:, 2] == 49)
        counts = np.bincount(pop_index, weights=dosage[mask], minlength=len(ORDER)).astype(int)
        totals = 2 * np.bincount(pop_index, minlength=len(ORDER))
        held_genotypes = "".join(str(int(dosage[i])) for i in held_index)
        out.write("\t".join([chrom, head[1].decode(), fields[2].decode(), ref.decode(), alt.decode(),
                             ",".join(map(str, counts)), ",".join(map(str, totals)), held_genotypes]) + "\n")
        kept += 1
    process.wait()
    out.close()
    if process.returncode != 0 or index is None:
        raise SystemExit(f"chr{chrom}: download or decompression failed")
    (Path(out_dir) / f"chr{chrom}.tsv.part").rename(Path(out_dir) / f"chr{chrom}.tsv")
    (Path(out_dir) / "holdout.json").write_text(json.dumps([[s, pop_of[s]] for s in held_samples]))
    print(f"chr{chrom}: kept {kept} of {len(wanted)} chip positions", flush=True)


def merge(directory, out_path):
    directory, out_path = Path(directory), Path(out_path)
    building = out_path.with_suffix(".building")
    building.unlink(missing_ok=True)
    db = sqlite3.connect(building)
    db.executescript("""
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE populations (code TEXT PRIMARY KEY, idx INTEGER, name TEXT, region TEXT);
        CREATE TABLE snps (id INTEGER PRIMARY KEY, chrom TEXT, pos INTEGER, rsid TEXT, ref TEXT, alt TEXT,
                           alt_counts TEXT, totals TEXT, holdout TEXT);
        CREATE TABLE holdout_samples (idx INTEGER PRIMARY KEY, sample TEXT, pop TEXT);
    """)
    db.executemany("INSERT INTO populations VALUES (?,?,?,?)",
                   [(code, i, name, region) for i, (code, (name, region)) in enumerate(POPULATIONS.items())])
    db.executemany("INSERT INTO holdout_samples VALUES (?,?,?)",
                   [(i, s, p) for i, (s, p) in enumerate(json.loads((directory / "holdout.json").read_text()))])
    total = 0
    for chrom in map(str, range(1, 23)):
        path = directory / f"chr{chrom}.tsv"
        if not path.exists():
            raise SystemExit(f"Missing {path}")
        with path.open() as handle:
            rows = [line.rstrip("\n").split("\t") for line in handle]
        db.executemany("INSERT INTO snps (chrom,pos,rsid,ref,alt,alt_counts,totals,holdout) VALUES (?,?,?,?,?,?,?,?)",
                       [(c, int(p), r, a, b, n, t, h) for c, p, r, a, b, n, t, h in rows])
        total += len(rows)
    db.execute("CREATE INDEX snps_position ON snps (chrom, pos)")
    db.executemany("INSERT INTO meta VALUES (?,?)", [
        ("source", "1000 Genomes Project phase 3 (release 20130502), GRCh37"), ("url", BASE),
        ("snps", str(total)), ("holdout_per_population", str(HOLDOUT_PER_POP))])
    db.commit()
    db.close()
    building.rename(out_path)
    print(f"Wrote {out_path} with {total} SNPs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("extract")
    one.add_argument("--positions", required=True)
    one.add_argument("--chrom", required=True)
    one.add_argument("--out", required=True)
    two = sub.add_parser("merge")
    two.add_argument("--dir", required=True)
    two.add_argument("--out", required=True)
    args = parser.parse_args()
    if args.command == "extract":
        extract(args.positions, args.chrom, args.out)
    else:
        merge(args.dir, args.out)


if __name__ == "__main__":
    sys.exit(main())
