"""Check the ancestry estimate on reference people who were left out of the allele counts.

Usage: python3 infra/validate_ancestry.py references/ancestry.sqlite
Writes the summary into the reference's meta table (key "validation") so the app can show it.
"""

import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dna import population  # noqa: E402


def main(path):
    reference = population.load_reference(path)
    region_of = {code: region for region, codes in population.REGIONS.items() for code in codes}
    rows, right, europe_right, europe_total = [], 0, 0, 0
    tested = [(idx, sample, pop) for idx, sample, pop in reference["holdout"] if pop in region_of]
    for idx, sample, pop in tested:
        result = population.estimate(reference, population.holdout_lookup(path, idx))
        top = result["regions"][0]
        truth = region_of[pop]
        right += top["name"] == truth
        share = next(item["share"] for item in result["regions"] if item["name"] == truth)
        line = {"sample": sample, "pop": pop, "true_region": truth, "top": top["name"], "true_share": share}
        if truth == "Europe" and result["europe"]:
            closest = next(code for code, (name, _) in reference["names"].items() if name == result["europe"]["closest"])
            europe_total += 1
            europe_right += closest == pop
            line["europe_closest"] = closest
        rows.append(line)
        print(json.dumps(line))
    shares = sorted(row["true_share"] for row in rows)
    summary = {
        "people": len(rows), "top_region_correct": right,
        "median_share_of_true_region": round(shares[len(shares) // 2], 3), "lowest_share_of_true_region": round(shares[0], 3),
        "europe_people": europe_total, "europe_closest_correct": europe_right,
    }
    print(json.dumps(summary))
    db = sqlite3.connect(path)
    db.execute("INSERT OR REPLACE INTO meta VALUES ('validation', ?)", (json.dumps(summary),))
    db.commit()
    db.close()


if __name__ == "__main__":
    main(sys.argv[1])
