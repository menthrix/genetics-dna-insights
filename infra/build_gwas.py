"""Build references/gwas.sqlite from the NHGRI-EBI GWAS Catalog associations file.

Keeps genome-wide significant single-SNP associations (p < 5e-8) with a stated risk allele,
merges the same SNP, allele and trait across studies, and tags each with dashboard topics.

  python3 build_gwas.py --zip gwas-catalog-associations_ontology-annotated-full.zip --out gwas.sqlite
"""

import argparse
import csv
import hashlib
import io
import re
import sqlite3
import zipfile
from pathlib import Path

URL = "https://ftp.ebi.ac.uk/pub/databases/gwas/releases/latest/gwas-catalog-associations_ontology-annotated-full.zip"
SIGNIFICANT = 7.3  # -log10(5e-8)
TOPIC_WORDS = {
    "sleep": ("sleep", "insomnia", "chronotype", "morning person", "circadian", "narcolepsy", "napping", "snoring",
              "daytime dozing", "restless legs"),
    "nutrition": ("vitamin", "lactose", "milk intake", "milk consumption", "dairy", "coffee", "caffeine", "alcohol consumption", "alcohol drinking", "tea consumption",
                  "dietary", "diet ", "food", "folate", "ferritin", "iron levels", "serum iron", "omega-3", "bitter taste",
                  "taste", "salt intake", "sugar intake", "fish oil", "selenium", "zinc", "magnesium", "calcium levels"),
    "metabolism": ("body mass index", "bmi", "obesity", "cholesterol", "ldl", "hdl", "triglyceride", "lipid",
                   "glucose", "insulin", "hba1c", "glycated", "type 2 diabetes", "uric acid", "urate", "gout", "metabolic",
                   "waist", "body fat", "adiposity", "caffeine metabolism", "liver enzyme", "alanine aminotransferase"),
    "traits": ("height", "hair", "eye color", "eye colour", "iris", "skin", "freckl", "tanning", "sunburn", "baldness",
               "male-pattern", "pigment", "earlobe", "facial", "nose", "unibrow", "eyebrow", "handedness", "voice",
               "teeth", "tooth", "myopia", "refractive", "hand grip", "lean body mass"),
    "medication": ("drug response", "drug-induced", "-induced", "treatment response", "response to treatment", "statin use", "statin response", "statin therapy",
                   "warfarin", "clopidogrel", "adverse drug", "pharmacokinetic", "drug metabolism"),
}
DISEASE_URI = re.compile(r"MONDO_|HP_|Orphanet_|DOID_")
# Lab-only molecular panels (single lipid species, metabolite ratios, protein levels) and breast-milk composition
# say little to a person and would crowd out readable traits, so they get no topic.
LAB_PANEL = re.compile(r"triacylglycerol|phosphatidyl|sphingomyelin|ceramide|lysophosph|plasmalogen|\(model \d\)|"
                       r"metabolite|metabolon|ratio of|to .* ratio|protein levels|olink|somascan|human milk|oligosaccharide|"
                       r"cholesteryl ester \d|diacylglycerol|glycerophospho|induced protein|\.\d+\.\d+\)", re.I)
ALLELE = re.compile(r"^(rs\d+)-([ACGT])$")


def topics_for(trait, mapped, uris):
    if LAB_PANEL.search(trait):
        return []
    text = f" {trait} {mapped} ".lower()
    found = [name for name, words in TOPIC_WORDS.items() if any(word in text for word in words)]
    if mapped.lower().startswith("response to") and "medication" not in found:
        found.append("medication")  # the catalog maps drug-response traits as "response to <drug>"
    if DISEASE_URI.search(uris) and "medication" not in found:
        found.append("health")
    return found


def build(zip_path, out_path):
    zip_path, out_path = Path(zip_path), Path(out_path)
    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    merged = {}
    kept_rows = 0
    with zipfile.ZipFile(zip_path) as archive:
        name = archive.namelist()[0]
        with archive.open(name) as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="replace"), delimiter="\t")
            for row in reader:
                try:
                    mlog = float(row["PVALUE_MLOG"])
                except ValueError:
                    continue
                match = ALLELE.match(row["STRONGEST SNP-RISK ALLELE"].strip())
                if mlog < SIGNIFICANT or not match or row["SNPS"].strip() != match[1]:
                    continue
                rsid, allele = match[1], match[2]
                trait = row["DISEASE/TRAIT"].strip()
                mapped = row["MAPPED_TRAIT"].strip()
                key = (rsid, allele, (mapped or trait).lower())
                kept_rows += 1
                entry = merged.get(key)
                study = row["PUBMEDID"] or row["STUDY ACCESSION"]  # count papers, not per-trait study records
                if entry is None:
                    entry = merged[key] = {"studies": set(), "best": None, "rsid": rsid, "allele": allele,
                                           "mapped": mapped}
                entry["studies"].add(study)
                if entry["best"] is None or mlog > entry["best"][0]:
                    entry["best"] = (mlog, row)
    building = out_path.with_suffix(".building")
    building.unlink(missing_ok=True)
    db = sqlite3.connect(building)
    db.executescript("""
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE assoc (id INTEGER PRIMARY KEY, rsid TEXT NOT NULL, allele TEXT NOT NULL, trait TEXT, mapped_trait TEXT,
            topics TEXT, mlog REAL, studies INTEGER, effect TEXT, ci TEXT, raf TEXT, pubmed TEXT, author TEXT, year TEXT,
            sample TEXT, gene TEXT, accession TEXT);
    """)
    rows = []
    for entry in merged.values():
        mlog, best = entry["best"]
        rows.append((entry["rsid"], entry["allele"], best["DISEASE/TRAIT"].strip()[:300], entry["mapped"][:300],
                     "," + ",".join(topics_for(best["DISEASE/TRAIT"].strip(), entry["mapped"], best["MAPPED_TRAIT_URI"])) + ",",
                     round(mlog, 2), len(entry["studies"]),
                     best["OR or BETA"].strip()[:40], best["95% CI (TEXT)"].strip()[:120], best["RISK ALLELE FREQUENCY"].strip()[:20],
                     best["PUBMEDID"].strip(), best["FIRST AUTHOR"].strip()[:80], best["DATE"][:4],
                     best["INITIAL SAMPLE SIZE"].strip()[:200], best["MAPPED_GENE"].strip()[:120], best["STUDY ACCESSION"].strip()))
    db.executemany("""INSERT INTO assoc (rsid,allele,trait,mapped_trait,topics,mlog,studies,effect,ci,raf,pubmed,author,year,
                      sample,gene,accession) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", rows)
    db.execute("CREATE INDEX assoc_rsid ON assoc (rsid)")
    db.executemany("INSERT INTO meta VALUES (?,?)", [
        ("source", "NHGRI-EBI GWAS Catalog"), ("url", URL), ("file", zip_path.name), ("sha256", digest),
        ("rule", "p < 5e-8, single SNP with a stated risk allele; same SNP, allele and trait merged across studies"),
        ("rows_kept", str(kept_rows)), ("associations", str(len(rows)))])
    db.commit()
    db.execute("VACUUM")
    db.close()
    building.rename(out_path)
    print(f"Kept {kept_rows} significant rows as {len(rows)} merged associations -> {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    build(args.zip, args.out)
