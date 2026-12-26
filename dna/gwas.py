"""Published trait associations (NHGRI-EBI GWAS Catalog) that match letters in the imported file."""

import math
import re
from pathlib import Path

TOPICS = ("sleep", "nutrition", "metabolism", "traits", "medication", "health")
PAGE = 30
COMPLEMENT = str.maketrans("ACGT", "TGCA")
UNIT_WORDS = re.compile(r"\b(increase|decrease|unit|sd|mg|mmol|cm|kg|years?|%)\b", re.I)


def attach(db, ref_dir):
    path = Path(ref_dir) / "gwas.sqlite"
    if not path.is_file():
        return False
    names = {row[1] for row in db.execute("PRAGMA database_list")}
    if "gw" not in names:
        db.execute("ATTACH DATABASE ? AS gw", (path.resolve().as_uri() + "?mode=ro&immutable=1",))
    return True


def palindromic(call):
    return len(call) == 2 and call[0] != call[1] and call[0].translate(COMPLEMENT) == call[1]


def strength(mlog, studies):
    if studies >= 3 and mlog >= 15:
        return ["Very strong", "ok", f"Found in {studies} separate studies, with very strong statistics."]
    if mlog >= 15 or studies >= 2:
        return ["Strong", "ok", f"Found in {studies} {'study' if studies == 1 else 'separate studies'}, with strong statistics."]
    return ["Moderate", "warn", "Found in one study at the standard significance level. Not yet confirmed by others."]


def effect_text(effect, ci, copies):
    try:
        value = float(effect)
    except ValueError:
        return "The study didn't report an effect size."
    if value <= 0:
        return "The study didn't report a usable effect size."
    if UNIT_WORDS.search(ci or ""):
        direction = "higher" if "decrease" not in ci.lower() else "lower"
        return (f"Each copy is linked to a slightly {direction} measured value (effect {value:g} per copy, {ci.strip()}). "
                "That is an average across many people, usually a small shift.")
    if .2 <= value <= 10:
        change = (value - 1) * 100
        word = "higher" if change >= 0 else "lower"
        return (f"Each copy is linked to about {abs(change):.0f}% {word} odds (odds ratio {value:g}). "
                + ("You have two copies." if copies == 2 else "You have one copy."))
    return f"Reported effect: {value:g}."


def matches(db, ref_dir, topic, offset=0, limit=PAGE):
    if topic not in TOPICS:
        raise ValueError("Unknown topic.")
    if not attach(db, ref_dir):
        return {"status": "missing", "items": [], "total": 0}
    pattern = f"%,{topic},%"
    base = """FROM gw.assoc a JOIN calls c ON c.marker = a.rsid
              WHERE a.topics LIKE ? AND c.status = 'valid' AND instr(c.call, a.allele) > 0"""
    rows = db.execute(f"""SELECT a.rsid, a.allele, a.trait, a.mapped_trait, a.mlog, a.studies, a.effect, a.ci, a.raf,
                                 a.pubmed, a.author, a.year, a.sample, a.gene, c.call, c.chrom, c.pos
                          {base} ORDER BY a.studies DESC, a.mlog DESC LIMIT ? OFFSET ?""",
                      (pattern, limit + 20, offset)).fetchall()
    total = db.execute(f"SELECT count(*) {base}", (pattern,)).fetchone()[0]
    items = []
    next_offset = offset
    for (rsid, allele, trait, mapped, mlog, studies, effect, ci, raf, pubmed, author, year, sample, gene,
         call, chrom, pos) in rows:
        next_offset += 1
        if palindromic(call):
            continue  # A/T or C/G: the strand can't be told apart, so the letter count is unsafe.
        copies = call.count(allele)
        try:
            frequency = float(raf)
        except ValueError:
            frequency = None
        items.append({
            "rsid": rsid, "allele": allele, "trait": trait, "mapped_trait": mapped, "gene": gene,
            "copies": copies, "genotype": call, "chrom": chrom, "pos": pos,
            "pvalue": f"1e-{math.floor(mlog)}" if mlog < 300 else "<1e-300", "studies": studies,
            "strength": strength(mlog, studies), "effect": effect_text(effect, ci, copies),
            "frequency": frequency if frequency is not None and 0 < frequency < 1 else None,
            "pubmed": pubmed if pubmed.isdigit() else None, "author": author, "year": year, "sample": sample,
        })
        if len(items) >= limit:
            break
    return {"status": "ready", "items": items, "total": total, "offset": offset, "next_offset": next_offset,
            "more": next_offset < total}
