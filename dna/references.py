"""Immutable reference snapshots built from public inputs in a separate process."""

import contextlib
import csv
import gzip
import hashlib
import io
import itertools
import json
import os
import re
import shutil
import sqlite3
import urllib.parse
import uuid
import zipfile
from pathlib import Path

from .importer import BASES, chromosome, position
from . import topics

SOURCE_HOSTS = {
    "ClinVar": {"ftp.ncbi.nlm.nih.gov", "www.ncbi.nlm.nih.gov"},
    "ClinGen": {"search.clinicalgenome.org", "www.clinicalgenome.org", "clinicalgenome.org",
                "genegraph.clinicalgenome.org"},
    "dbSNP": {"ftp.ncbi.nlm.nih.gov", "www.ncbi.nlm.nih.gov"},
    "GWAS Catalog": {"www.ebi.ac.uk", "ftp.ebi.ac.uk"},
    "gnomAD": {"gnomad.broadinstitute.org", "storage.googleapis.com", "gnomad-public-us-east-1.s3.amazonaws.com"},
    "ClinPGx": {"www.clinpgx.org", "api.clinpgx.org", "api.pharmgkb.org", "www.pharmgkb.org"},
    "CPIC": {"github.com", "api.github.com", "cpicpgx.org", "release-assets.githubusercontent.com",
             "files.cpicpgx.org", "codeload.github.com"},
    "PharmVar": {"www.pharmvar.org", "pharmvar.org"},
}
SOURCE_FORMATS = {
    "ClinVar": {"vcf", "clinvar-summary", "normalized"}, "dbSNP": {"vcf", "normalized"},
    "gnomAD": {"vcf", "normalized"}, "GWAS Catalog": {"gwas", "gwas-studies", "gwas-ancestry", "normalized"},
    "ClinGen": {"clingen", "normalized"}, "ClinPGx": {"normalized"},
    "CPIC": {"normalized"}, "PharmVar": {"normalized"},
}
PROFILES = {
    "Essential": {"ClinVar", "ClinGen", "GWAS Catalog"},
    "Advanced": set(SOURCE_HOSTS),
    "Research": set(SOURCE_HOSTS),
}
PROFILE_ORDER = {name: index for index, name in enumerate(PROFILES)}
SCHEMA = """
CREATE TABLE modules (
    id TEXT PRIMARY KEY, source TEXT NOT NULL, version TEXT NOT NULL,
    metadata TEXT NOT NULL
);
CREATE TABLE records (
    id INTEGER PRIMARY KEY, module TEXT NOT NULL, accession TEXT NOT NULL,
    build TEXT NOT NULL, chrom TEXT NOT NULL, pos INTEGER NOT NULL, rsid TEXT NOT NULL,
    ref TEXT NOT NULL, alts TEXT NOT NULL, effect TEXT NOT NULL,
    gene TEXT NOT NULL, trait TEXT NOT NULL, classification TEXT NOT NULL,
    rank INTEGER NOT NULL, data TEXT NOT NULL
);
CREATE INDEX by_position ON records(build,chrom,pos);
CREATE INDEX by_rsid ON records(rsid);
CREATE INDEX by_gene ON records(gene COLLATE NOCASE);
CREATE INDEX by_accession ON records(accession);
CREATE INDEX by_module ON records(module);
"""
RECORD = "INSERT INTO records VALUES (NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
RSID = re.compile(r"rs[1-9][0-9]{0,15}", re.I)
BUILD_PATTERN = re.compile(r"\b(?:GRCh3[78]|hg(?:19|38))(?=\W|$)", re.I)
REVIEW_RANK = {
    "practice_guideline": 4, "reviewed_by_expert_panel": 3,
    "criteria_provided,_multiple_submitters,_no_conflicts": 2,
    "criteria_provided,_single_submitter": 1,
    "criteria_provided,_conflicting_classifications": 1,
}
NCBI_LAST = {
    "GRCh37": (10, 11, 11, 11, 9, 11, 13, 10, 11, 10, 9, 11, 10, 8, 9, 9, 10, 9, 9, 10, 8, 10, 10, 9),
    "GRCh38": (11, 12, 12, 12, 10, 12, 14, 11, 12, 11, 10, 12, 11, 9, 10, 10, 11, 10, 10, 11, 9, 11, 11, 10),
}
SYNTHETIC_MODULE = {"id": "synthetic", "source": "Synthetic", "version": "fixture-1",
                    "release": "2026-01-01", "license": "Synthetic fixture",
                    "url": "", "sha256": "", "purpose": "Exercise deterministic matching."}


def safe_public_url(source, url):
    parts = urllib.parse.urlsplit(url)
    return (parts.scheme == "https" and parts.hostname in SOURCE_HOSTS.get(source, set())
            and not parts.username and not parts.password and parts.port in {443, None}
            and not parts.fragment)


def manifest(path, profile):
    items = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(items, list) or not items or len(items) > 64:
        raise ValueError("A manifest must list between 1 and 64 modules.")
    selected = []
    used = set()
    for item in items:
        module_id, source = item["id"], item["source"]
        if not re.fullmatch(r"[a-z0-9_-]{1,48}", module_id) or module_id in used:
            raise ValueError("Module identifiers must be unique and use letters, digits, _ or -.")
        used.add(module_id)
        if source not in SOURCE_FORMATS:
            raise ValueError("Unrecognized public reference source.")
        tier = item.get("minimum_profile", "Essential" if source in PROFILES["Essential"] else "Advanced")
        if tier not in PROFILE_ORDER:
            raise ValueError("Invalid minimum profile.")
        if source not in PROFILES[profile] or PROFILE_ORDER[profile] < PROFILE_ORDER[tier]:
            continue
        if not safe_public_url(source, item["url"]) or item["format"] not in SOURCE_FORMATS[source]:
            raise ValueError("A module URL or format is outside the permitted source list.")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}", item["file"]):
            raise ValueError("Module files must use a plain filename.")
        if not re.fullmatch(r"[0-9a-f]{64}", item["sha256"]):
            raise ValueError("A module SHA-256 digest is required.")
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", item["release"]):
            raise ValueError("A module release date is required.")
        if any(not isinstance(item[f], str) or not item[f].strip() for f in ("version", "license", "purpose")):
            raise ValueError("Module version, license and purpose are required.")
        for field in ("download_bytes", "expanded_bytes", "index_bytes", "peak_ram_bytes"):
            if type(item[field]) is not int or item[field] <= 0:
                raise ValueError("Positive download, disk and RAM estimates are required.")
        if item.get("build", "") not in {"", "GRCh37", "GRCh38"}:
            raise ValueError("Unsupported module assembly.")
        selected.append(item)
    if not selected:
        raise ValueError("The chosen profile has no modules in this manifest.")
    return selected


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_chrom(text, build):
    if match := re.fullmatch(r"NC_0{4}([0-9]{2})\.([0-9]+)", text):
        index, version = map(int, match.groups())
        if build in NCBI_LAST and 1 <= index <= 24 and NCBI_LAST[build][index - 1] == version:
            return chromosome(str(index))
        return None
    if text == "NC_012920.1":
        return "MT"
    return chromosome(text)


@contextlib.contextmanager
def input_text(path, max_bytes):
    with contextlib.ExitStack() as stack:
        if path.suffix in {".gz", ".bgz"}:
            stream = stack.enter_context(gzip.open(path, "rb"))
        elif path.suffix == ".zip":
            archive = stack.enter_context(zipfile.ZipFile(path))
            members = [entry for entry in archive.infolist() if not entry.is_dir()]
            if len(members) != 1 or members[0].file_size > max_bytes:
                raise ValueError("Select a single reference table within its expanded-size estimate.")
            stream = stack.enter_context(archive.open(members[0]))
        else:
            stream = stack.enter_context(path.open("rb"))

        def lines():
            remaining = max_bytes
            first = True
            while raw := stream.readline(2_000_001):
                remaining -= len(raw)
                if remaining < 0 or len(raw) > 2_000_000:
                    raise ValueError("A reference exceeded its line or expanded-size limit.")
                yield raw.decode("utf-8-sig" if first else "utf-8")
                first = False
        yield lines()


def record(item, accession, *, build="", chrom="", pos=0, rsid="", ref="", alts="", effect="",
           gene="", trait="", classification="", rank=0, data=None):
    if not accession or len(accession) > 500:
        raise ValueError("A reference record lacks a bounded accession.")
    serialized = json.dumps(data or {}, ensure_ascii=False, separators=(",", ":"))
    if len(serialized.encode("utf-8")) > 16_384:
        raise ValueError("A source record exceeded the per-record evidence size limit.")
    return (item["id"], accession, build, chrom, pos, rsid.lower(), ref, alts, effect, gene, trait,
            classification, rank, serialized)


def vcf_rows(item, lines):
    build = item.get("build", "")
    if not build:
        raise ValueError("VCF modules require an explicitly named assembly.")
    seen_builds = set()
    for line in lines:
        if line.startswith(("##reference=", "##assembly=", "##contig=")):
            for match in BUILD_PATTERN.finditer(line):
                seen_builds.add("GRCh37" if "37" in match.group() or "19" in match.group() else "GRCh38")
        if line.startswith("#CHROM\t"):
            break
        if not line.startswith("#"):
            raise ValueError("VCF data is missing its header.")
    else:
        raise ValueError("VCF data is missing its header.")
    if seen_builds and seen_builds != {build}:
        raise ValueError("VCF and manifest assembly disagree.")
    for line in lines:
        if line.startswith("#"):
            continue
        parts = line.rstrip("\r\n").split("\t", 8)
        if len(parts) < 8:
            raise ValueError("Malformed VCF record.")
        label, coord, ids, ref, alt, _, filters, info = parts[:8]
        chrom, pos = read_chrom(label, build), position(coord)
        if not chrom or not pos or len(ref) != 1 or not set(ref) <= BASES:
            continue
        alleles = alt.split(",")
        if any(len(allele) != 1 or allele not in BASES or allele == ref for allele in alleles):
            continue
        fields = dict(tuple(pair.split("=", 1)) if "=" in pair else (pair, True) for pair in info.split(";"))
        rsid = next((name.lower() for name in ids.split(";") if RSID.fullmatch(name)), "")
        source = item["source"]
        base = {"build": build, "chrom": chrom, "pos": pos, "rsid": rsid, "ref": ref, "alts": alt}
        if source == "ClinVar":
            # ClinVar INFO annotations are record-level. Never assign them to individual alternate alleles.
            if len(alleles) != 1 or not ids.isdecimal():
                continue
            review = str(fields.get("CLNREVSTAT", "")).lower()
            classify = str(fields.get("CLNSIG", ""))
            rs = str(fields.get("RS", "")).split("|")
            base["rsid"] = f"rs{rs[0]}" if len(rs) == 1 and rs[0].isdecimal() else ""
            genes = ",".join(gene.split(":")[0] for gene in str(fields.get("GENEINFO", "")).split("|"))
            yield record(item, f"ClinVar Variation ID {ids}", **base, effect=alt, gene=genes,
                         trait=str(fields.get("CLNDN", "")).replace("_", " "),
                         classification=classify, rank=REVIEW_RANK.get(review, 0),
                         data={"review": review, "condition_ids": fields.get("CLNDISDB", ""),
                               "conflicting_submissions": fields.get("CLNSIGCONF", ""),
                               "allele_id": fields.get("ALLELEID", ""), "variation_id": ids,
                               "vcf_filter": filters, "germline_info": fields})
        elif source == "gnomAD":
            if filters != "PASS" or len(alleles) != 1:
                continue
            freqs = {key: value for key, value in fields.items()
                     if re.fullmatch(r"(?:AF|AN|AC)(?:_[a-z0-9_]+)?", key, re.I)}
            yield record(item, f"{build}:{chrom}:{pos}:{ref}:{alt}", **base, effect=alt,
                         classification="Population frequency", data={"frequencies": freqs, "filter": filters})
        elif rsid:
            yield record(item, rsid, **base, classification="Reference alleles",
                         data={"current_rsid": rsid, "vcf_filter": filters})


def table_rows(item, lines):
    fmt = item["format"]
    if fmt == "clingen":
        for line in lines:
            if "GENE SYMBOL" in line.upper() and "CLASSIFICATION" in line.upper():
                lines = itertools.chain([line], lines)
                break
        else:
            raise ValueError("ClinGen CSV header was not found.")
    reader = csv.DictReader(lines, delimiter="," if fmt == "clingen" else "\t")
    if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
        raise ValueError("Missing or repeated reference columns.")
    headers = set(reader.fieldnames)
    required = {
        "gwas": {"STRONGEST SNP-RISK ALLELE", "CHR_ID", "CHR_POS", "DISEASE/TRAIT", "PUBMEDID"},
        "gwas-studies": {"STUDY ACCESSION"},
        "gwas-ancestry": {"STUDY ACCESSION"},
        "clinvar-summary": {"Assembly", "Chromosome", "PositionVCF", "ReferenceAlleleVCF",
                            "AlternateAlleleVCF", "VariationID", "ReviewStatus"},
        "normalized": {"accession", "build", "chrom", "position", "rsid", "ref", "alts", "effect",
                       "gene", "trait", "classification"},
        "clingen": set(),
    }[fmt]
    if not required <= headers:
        raise ValueError("Reference table is missing required columns.")
    for row in reader:
        if None in row or None in row.values():
            raise ValueError("Reference table row does not match the header.")
        if fmt == "gwas":
            match = re.fullmatch(r"(rs[1-9][0-9]{0,15})-([ACGT])", row["STRONGEST SNP-RISK ALLELE"], re.I)
            chrom, pos = chromosome(row["CHR_ID"]), position(row["CHR_POS"])
            build = item.get("build", "")
            if not (match and chrom and pos and build):
                continue
            study = row.get("STUDY ACCESSION") or f"PMID {row['PUBMEDID']}"
            yield record(item, f"{study}:{match[1].lower()}:{match[2].upper()}", build=build,
                         chrom=chrom, pos=pos, rsid=match[1], effect=match[2].upper(),
                         gene=row.get("MAPPED_GENE", ""), trait=row["DISEASE/TRAIT"],
                         classification="Statistical association", data=row)
        elif fmt in {"gwas-studies", "gwas-ancestry"}:
            if row["STUDY ACCESSION"] and len(row["STUDY ACCESSION"]) <= 90:
                yield record(item, row["STUDY ACCESSION"], trait=row.get("DISEASE/TRAIT", ""),
                             classification=fmt, data=row)
        elif fmt == "clinvar-summary":
            build, chrom, pos = row["Assembly"], chromosome(row["Chromosome"]), position(row["PositionVCF"])
            ref, alt = row["ReferenceAlleleVCF"], row["AlternateAlleleVCF"]
            if (build not in NCBI_LAST or (item.get("build") and build != item["build"])
                    or not chrom or not pos or ref not in BASES or alt not in BASES or ref == alt):
                continue
            review = row["ReviewStatus"].lower().replace(" ", "_")
            allelic_status = row.get("GermlineClassification") or row.get("ClinicalSignificance", "")
            rs = row.get("RS# (dbSNP)", "")
            yield record(item, f"ClinVar Variation ID {row['VariationID']}", build=build, chrom=chrom, pos=pos,
                         rsid=f"rs{rs}" if rs.isdecimal() and int(rs) > 0 else "",
                         ref=ref, alts=alt, effect=alt, gene=row.get("GeneSymbol", ""),
                         trait=row.get("PhenotypeList", "").replace("|", " · "), classification=allelic_status,
                         rank=REVIEW_RANK.get(review, 0), data=row | {"review": review})
        elif fmt == "clingen":
            columns = {key.strip().upper(): value for key, value in row.items()}
            gene, condition = columns.get("GENE SYMBOL", ""), columns.get("DISEASE LABEL", "")
            identifier = columns.get("MONDO ID", "") or columns.get("DISEASE ID", "")
            if gene and condition and identifier:
                panel = columns.get("GCEP", "") or columns.get("EXPERT PANEL", "")
                yield record(item, f"{gene}:{identifier}:{panel}", gene=gene, trait=condition,
                             classification=columns.get("CLASSIFICATION", ""), data=row)
        else:
            build = row["build"]
            chrom = chromosome(row["chrom"]) if build else ""
            pos = position(row["position"]) if build else 0
            ref, alts, effect, rsid = (row[key].strip() for key in ("ref", "alts", "effect", "rsid"))
            if build and (build != item.get("build") or not chrom or not pos):
                raise ValueError("A normalized locus has incompatible coordinates or assembly.")
            if rsid and not RSID.fullmatch(rsid):
                raise ValueError("A normalized record has an invalid rsID.")
            if ref and (len(ref) != 1 or ref not in BASES):
                raise ValueError("A normalized REF is not a single base.")
            if alts and (not ref or any(len(a) != 1 or a not in BASES or a == ref for a in alts.split(","))):
                raise ValueError("A normalized ALT list is invalid.")
            if effect and (len(effect) != 1 or effect not in BASES or (ref and effect not in {ref, *alts.split(",")})):
                raise ValueError("A normalized effect allele is invalid.")
            rank = REVIEW_RANK.get(row.get("review", "").lower(), 0) if item["source"] == "ClinVar" else 0
            yield record(item, row["accession"], build=build, chrom=chrom, pos=pos, rsid=rsid,
                         ref=ref, alts=alts, effect=effect, gene=row["gene"], trait=row["trait"],
                         classification=row["classification"], rank=rank, data=row)


def open_snapshot(path):
    location = path.resolve().as_uri() + "?mode=ro&immutable=1"
    connection = sqlite3.connect(location, uri=True)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA query_only=ON")
    connection.execute("PRAGMA trusted_schema=OFF")
    return connection


def build_snapshot(items, inputs, destination, synthetic=False):
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}")
    staged_topics = tmp.with_name(tmp.name + ".topics.json")
    db = sqlite3.connect(tmp)
    try:
        db.execute("PRAGMA cache_size=-32768")
        db.execute("PRAGMA temp_store=FILE")
        db.executescript(SCHEMA)
        for item in items:
            db.execute("INSERT INTO modules VALUES (?,?,?,?)", (item["id"], item["source"], item["version"],
                                                               json.dumps(item)))
            if synthetic:
                db.executemany(RECORD, synthetic_rows(item))
                continue
            path = inputs / item["file"]
            if path.is_symlink() or path.resolve().parent != inputs.resolve():
                raise ValueError("A module input escapes the public input directory.")
            if path.stat().st_size > item["download_bytes"] or sha256(path) != item["sha256"]:
                raise ValueError(f"{item['id']}: download size or SHA-256 failed validation.")
            before = db.total_changes
            with input_text(path, item["expanded_bytes"]) as lines:
                reader = vcf_rows if item["format"] == "vcf" else table_rows
                db.executemany(RECORD, reader(item, lines))
            if db.total_changes == before:
                raise ValueError(f"{item['id']}: the reference contains no supported records.")
        db.commit()
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("The new snapshot failed SQLite integrity validation.")
        topics.publish(staged_topics, topics.collect(db))
        db.close()
        os.chmod(tmp, 0o644)
        with tmp.open("rb") as stream:
            os.fsync(stream.fileno())
        if destination.exists():
            previous = destination.with_name("previous.sqlite")
            new_link = tmp.with_suffix(".previous")
            os.link(destination, new_link)
            os.replace(new_link, previous)
        os.replace(tmp, destination)
        os.replace(staged_topics, topics.index_path(destination))
        descriptor = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    finally:
        db.close()
        tmp.unlink(missing_ok=True)
        staged_topics.unlink(missing_ok=True)


def synthetic_rows(item):
    examples = [
        ("DEMO-0001", "1", 10001, "rs999900001", "A", "G", "GXTEST1", "Caffeine metabolism", "Demo association", 1),
        ("DEMO-0002", "1", 10002, "rs999900002", "C", "T", "GXTEST2", "Sleep duration", "Demo association", 2),
        ("DEMO-0003", "2", 20001, "rs999900003", "A", "G", "GXTEST3", "Lactose digestion", "Demo association", 3),
        ("DEMO-0004", "2", 20002, "rs999900004", "A", "C", "GXTEST4", "Lactose digestion", "Demo association", 1),
        ("DEMO-0005", "3", 30001, "rs999900005", "T", "C", "GXTEST5", "Hair texture", "Demo conflict", 0),
        ("DEMO-0006", "X", 40001, "rs999900006", "G", "A", "GXTEST6", "Population frequency", "Demo frequency", 0),
        ("DEMO-0007", "7", 50001, "rs999900007", "C", "T", "GXTEST7", "Medication response", "Demo research", 0),
    ]
    for accession, chrom, pos, rsid, ref, alt, gene, trait, strength, rank in examples:
        yield record(item, accession, build="GRCh38", chrom=chrom, pos=pos, rsid=rsid, ref=ref, alts=alt,
                     effect=alt, gene=gene, trait=trait, classification=strength, rank=rank,
                     data={"notice": "Invented for testing. Contains no scientific claims."})
