"""Estimates DNA letters that the chip did not read, from the letters around them. Runs on the host, never in the engine.

  python3 -B infra/build_estimates.py fetch    --panel FILE           downloads public 1000 Genomes regions (sends no personal data)
  python3 -B infra/build_estimates.py estimate --panel FILE --vault DIR --profile main --region EUR

Method: the person's letters are compared with pairs of phased reference haplotypes (Li and Stephens model). The stated
probability is the lower of the model's own probability and how often the same answer was right for reference people
who were left out in turn, weighted to how common each type is in that population.
Needs numpy. Results go to <vault>/estimates/<dataset sha256>.json, so a new upload never shows old estimates.
"""
import os
for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_name] = "1"
import argparse
import collections
import gzip
import itertools
import json
import multiprocessing
import pickle
import random
import re
import sqlite3
import struct
import urllib.request
import zlib
from pathlib import Path

import numpy as np

BASE = "https://ftp.1000genomes.ebi.ac.uk/vol1/ftp/release/20130502/"
HLA = "https://ftp.1000genomes.ebi.ac.uk/vol1/ftp/data_collections/HLA_types/20181129_HLA_types_full_1000_Genomes_Project_panel.txt"
WINDOW = 150_000

# id: chromosome, position (GRCh37), and the letters that define each haplotype class: (position, ref, alt) -> class.
SITES = {
    "apoe": ("19", 45411941, [((45411941, "T", "C"), "e4"), ((45412079, "C", "T"), "e2")], "e3"),
    "abo": ("9", 136131322, [((136131322, "G", "T"), "B"), ((136132908, "T", "TC"), "A")], "O"),
    "hbs": ("11", 5248232, [((5248232, "T", "A"), "1")], "0"),
    "hbc": ("11", 5248233, [((5248233, "C", "T"), "1")], "0"),
    "apol1_g2": ("22", 36662041, [((36662041, "AATAATT", "A"), "1")], "0"),
    "g6pd_a": ("X", 153764217, [((153764217, "C", "T"), "1")], "0"),
    "hsd17b13": ("4", 88231392, [((88231392, "T", "TA"), "1")], "0"),
    "prostate_8q24": ("8", 128074815, [((128074815, "A", "T"), "1")], "0"),
    "ccr5": ("3", 46414943, [((46414943, "TACAGTCAGTATCAATTCTGGAAGAATTTCCAG", "T"), "1")], "0"),
    "hfe_c282y": ("6", 26093141, [((26093141, "G", "A"), "1")], "0"),
    "arms2": ("10", 124214448, [((124214448, "G", "T"), "1")], "0"),
    "serpina1_z": ("14", 94844947, [((94844947, "C", "T"), "1")], "0"),
    "mc1r_r151c": ("16", 89986117, [((89986117, "C", "T"), "1")], "0"),
    "mc1r_r160w": ("16", 89986144, [((89986144, "C", "T"), "1")], "0"),
    "actn3": ("11", 66328095, [((66328095, "T", "C"), "1")], "0"),
    "fut2": ("19", 49206674, [((49206674, "G", "A"), "1")], "0"),
    "covid_3p21": ("3", 45909024, [((45909024, "A", "G"), "1")], "0"),
    "cftr_f508": ("7", 117199644, [((117199644, "ATCT", "A"), "1")], "0"),
    "gjb2_35delg": ("13", 20763685, [((20763685, "AC", "A"), "1")], "0"),
    "coriander": ("11", 6889648, [((6889648, "C", "A"), "1")], "0"),
    "pcsk9_c679x": ("1", 55529215, [((55529215, "C", "A"), "1")], "0"),
}
# id: position of the gene on chromosome 6, locus in the HLA table, allele prefixes
HLA_SITES = {
    "hla_b27": (31323300, "B", ("27",)), "hla_b51": (31323300, "B", ("51",)), "hla_c06": (31238200, "C", ("06:02",)),
    "hla_dq25": (32630000, "DQB1", ("02:01",)), "hla_dq8": (32630000, "DQB1", ("03:02",)),
    "hla_drb1_15": (32552000, "DRB1", ("15:01", "15:03")), "hla_drb1_04": (32552000, "DRB1", ("04:01", "04:04", "04:05", "04:08")),
}


def download(url, first=None, last=None):
    headers = {"Range": f"bytes={first}-{last}"} if first is not None else {}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=600) as response:
        return response.read()


def blocks(raw):
    at = 0
    while at + 18 < len(raw):
        size = struct.unpack("<H", raw[at + 16:at + 18])[0] + 1
        if at + size > len(raw):
            return
        yield zlib.decompress(raw[at + 18:at + size - 8], -15)
        at += size


def fetch_region(names, chrom, start, end):
    name = next(value for value in names if value.startswith(f"ALL.chr{chrom}."))
    index = gzip.decompress(download(BASE + name + ".tbi"))
    at = 36 + struct.unpack("<8i", index[4:36])[7]
    bins, at = struct.unpack("<i", index[at:at + 4])[0], at + 4
    wanted, chunks = {0}, []
    for shift, base in ((26, 1), (23, 9), (20, 73), (17, 585), (14, 4681)):
        wanted |= set(range(base + (start >> shift), base + (end >> shift) + 1))
    for _ in range(bins):
        number, count = struct.unpack("<Ii", index[at:at + 8])
        at += 8
        for _ in range(count):
            if number in wanted:
                chunks.append(struct.unpack("<QQ", index[at:at + 16]))
            at += 16
    count, at = struct.unpack("<i", index[at:at + 4])[0], at + 4
    linear = struct.unpack(f"<{count}Q", index[at:at + 8 * count])
    low = linear[min(start >> 14, count - 1)]
    chunks = [chunk for chunk in chunks if chunk[1] > low]
    # Large parent bins can point far past the region: stop at the first linear offset after it.
    stop = min([value for value in linear[(end >> 14) + 2:] if value] or [max(c[1] for c in chunks)])
    raw = download(BASE + name, low >> 16, (min(max(c[1] for c in chunks), stop) >> 16) + 70_000)
    header = next(line for line in b"".join(blocks(download(BASE + name, 0, 400_000))).decode("latin1").split("\n") if line.startswith("#CHROM"))
    lines = (line for line in b"".join(blocks(raw)).decode("latin1").split("\n"))
    kept = []
    for line in lines:
        head = line[:300].split("\t", 5)
        if len(head) > 5 and head[0] == chrom and head[1].isdigit() and start <= int(head[1]) <= end:
            kept.append(line)
    return header.split("\t")[9:], kept


def haplotypes(cells, code):
    values = []
    for cell in cells:
        pair = cell.split(":")[0].split("|")
        values += [int(part == code) if part != "." else 0 for part in (pair if len(pair) == 2 else pair + ["9"])]
    return np.array(values, dtype=np.int8)


def fetch(target):
    names = sorted(set(re.findall(r'href="(ALL\.chr[^"]+?\.genotypes\.vcf\.gz)"', download(BASE).decode())))
    people = {}
    for line in download(BASE + "integrated_call_samples_v3.20130502.ALL.panel").decode().split("\n")[1:]:
        cells = line.split()
        if len(cells) >= 4:
            people[cells[0]] = (cells[2], cells[3])
    table = [line.split("\t") for line in download(HLA).decode().replace("\r", "").split("\n") if line]
    typed = {row[2]: dict(zip(table[0], row)) for row in table[1:]}
    genes = {key: (site[0], site[1]) for key, site in SITES.items()} | {key: ("6", site[0]) for key, site in HLA_SITES.items()}
    regions = pickle.loads(target.read_bytes()) if target.exists() else {}
    for key, (chrom, pos) in genes.items():
        if key in regions:
            continue
        samples, lines = fetch_region(names, chrom, pos - WINDOW, pos + WINDOW)
        definitions = SITES[key][2] if key in SITES else []
        position, letters, rows, classes = [], [], [], {}
        for line in lines:
            cells = line.split("\t")
            if len(cells) != len(samples) + 9 or "|" not in cells[-1] and chrom != "X":
                continue  # last line of the download, cut off
            here, ref, alts = int(cells[1]), cells[3], cells[4].split(",")
            for (dpos, dref, dalt), name in definitions:
                if here == dpos and ref == dref and dalt in alts:
                    classes[name] = haplotypes(cells[9:], str(alts.index(dalt) + 1))
            if len(ref) == 1 and len(alts) == 1 and len(alts[0]) == 1 and alts[0] in "ACGT":
                row = haplotypes(cells[9:], "1")
                if row.sum() >= 15:
                    position.append(here)
                    letters.append((ref, alts[0]))
                    rows.append(row)
        if len(classes) != len(definitions):
            print("missing in reference, skipped:", key, flush=True)
            continue
        entry = {"chrom": chrom, "pos": pos, "samples": samples, "people": [people.get(s, ("", "")) for s in samples],
                 "position": np.array(position), "letters": letters, "rows": np.packbits(np.array(rows), axis=1),
                 "classes": classes, "definitions": definitions}
        if key in HLA_SITES:
            _, locus, prefixes = HLA_SITES[key]
            entry["dosage"] = np.array([lab_copies(typed.get(s), locus, prefixes) for s in samples])
        regions[key] = entry
        target.write_bytes(pickle.dumps(regions))
        print(key, len(position), "sites", {name: int(row.sum()) for name, row in classes.items()}, flush=True)


def lab_copies(person, locus, prefixes):
    """Copies of an HLA type from the lab table. -1 when the person has no lab result, so they are left out."""
    values = [(person or {}).get(f"HLA-{locus} {n}", "").strip() for n in (1, 2)]
    return sum(value.startswith(prefixes) for value in values) if all(values) else -1


def phase_dosage(rows, dosage):
    """The HLA table is unphased: give a single copy to the haplotype that looks more like other carriers'."""
    count = rows.shape[1]
    signs = rows.astype(np.float32) * 2 - 1
    alike = signs.T @ signs
    for person in range(count // 2):
        alike[2 * person:2 * person + 2, 2 * person:2 * person + 2] = -1e9
    near = np.argsort(-alike, axis=1)[:, :12]
    weight = np.repeat(dosage / 2, 2).astype(np.float32)
    for _ in range(25):
        score = weight[near].mean(1) + 1e-3
        for person in np.flatnonzero(dosage == 1):
            pair = score[2 * person:2 * person + 2]
            weight[2 * person:2 * person + 2] = pair / pair.sum()
    result = np.repeat(dosage == 2, 2).astype(np.int8)
    for person in np.flatnonzero(dosage == 1):
        result[2 * person + int(weight[2 * person + 1] > weight[2 * person])] = 1
    return result


WORK = {}
ERROR = .004


def posterior(key, observed, leave_out=None):
    work = WORK[key]
    rows, position, klass, target = work["rows"], work["position"], work["klass"], work["pos"]
    count, names = rows.shape[1], work["names"]
    allowed = np.ones(count, dtype=np.float32)
    if leave_out is not None:
        allowed[list(leave_out)] = 0
    single = work["haploid"]
    mask = allowed if single else allowed[:, None] * allowed[None, :]
    e = ERROR
    table = [[(1 - e) ** 2, 2 * e * (1 - e), e * e], [e * (1 - e), 1 - 2 * e * (1 - e), e * (1 - e)], [e * e, 2 * e * (1 - e), (1 - e) ** 2]]

    def move(state, distance):
        change = 1 - np.exp(-8e-4 * max(distance, 1) / count)
        state = state / state.sum()
        if single:
            return ((1 - change) * state + change / count).astype(np.float32) * mask
        across = state.sum(1)[:, None] + state.sum(0)[None, :]
        return ((1 - change) ** 2 * state + change * (1 - change) / count * across + change * change / count ** 2).astype(np.float32) * mask

    def sweep(order):
        state, last = mask.copy(), target
        for step, i in enumerate(order):
            if step:
                state = move(state, abs(int(position[i]) - last))
            if single:
                state = state * np.where(rows[i] == observed[i], 1 - e, e).astype(np.float32)
            else:
                state = state * np.array([table[k][observed[i]] for k in range(3)], dtype=np.float32)[rows[i][:, None] + rows[i][None, :]]
            last = int(position[i])
        return move(state, abs(target - last))

    before = [i for i in range(len(position)) if position[i] <= target]
    after = [i for i in range(len(position))[::-1] if position[i] > target]
    state = sweep(before) * sweep(after)
    state = state / state.sum()
    if single:
        return {names[k]: float(state[klass == k].sum()) for k in range(len(names))}
    member = np.array([(klass == k) for k in range(len(names))], dtype=np.float32)
    pairs = member @ state @ member.T
    return {names[a] + "/" + names[b]: float(pairs[a, b] + (pairs[b, a] if a != b else 0))
            for a, b in itertools.combinations_with_replacement(range(len(names)), 2)}


def grouped(key, probabilities):
    """Blood groups: A/A and O/A are both group A."""
    if key != "abo":
        return probabilities
    result = collections.Counter()
    for pair, value in probabilities.items():
        result[blood_group(pair)] += value
    return dict(result)


def blood_group(pair):
    letters = set(pair.split("/")) - {"O"}
    return "/".join(sorted(letters)) if len(letters) == 2 else next(iter(letters), "O")


def job(task):
    key, truth, probabilities = compare(task)
    return key, blood_group(truth) if truth and key == "abo" else truth, grouped(key, probabilities)


def compare(task):
    key, person = task
    work = WORK[key]
    if person is None:
        return key, None, posterior(key, work["mine"])
    if work["haploid"]:
        return key, work["names"][work["klass"][person]], posterior(key, work["rows"][:, person], (person,))
    pair = (2 * person, 2 * person + 1)
    truth = "/".join(work["names"][k] for k in sorted((work["klass"][pair[0]], work["klass"][pair[1]])))
    return key, truth, posterior(key, work["rows"][:, pair[0]] + work["rows"][:, pair[1]], pair)


def estimate(panel, vault, profile, region, people, workers, only=()):
    path = vault / "vault.sqlite" if profile == "main" else vault / "profiles" / f"{profile}.sqlite"
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    sha = db.execute("SELECT sha256 FROM dataset").fetchone()[0]
    random.seed(7)
    tasks, truth_share, measured = [], {}, {}
    mixed, total = db.execute("SELECT sum(substr(call,1,1)<>substr(call,2,1)),count(*) FROM calls WHERE chrom='X' AND status='valid' AND length(call)=2").fetchone()
    one_x = total and mixed / total < .05
    for key, entry in pickle.loads(panel.read_bytes()).items():
        if only and key not in only or entry["chrom"] == "X" and not one_x:
            continue
        chosen = np.array([i for i, (group, _) in enumerate(entry["people"]) if group == region and ("dosage" not in entry or entry["dosage"][i] >= 0)])
        columns = np.stack([2 * chosen, 2 * chosen + 1], 1).ravel()
        haploid = entry["chrom"] == "X"
        if haploid:  # one X per man, both for women
            columns = np.array([c for i in chosen for c in ((2 * i,) if entry["people"][i][1] == "male" else (2 * i, 2 * i + 1))])
        rows = np.unpackbits(entry["rows"], axis=1)[:, :2 * len(entry["samples"])].astype(np.int8)
        calls = dict(db.execute("SELECT pos,call FROM calls WHERE chrom=? AND pos BETWEEN ? AND ? AND status='valid'",
                                (entry["chrom"], entry["pos"] - WINDOW, entry["pos"] + WINDOW)))
        keep, mine, skip = [], [], {d[0][0] for d in entry["definitions"] if len(entry["definitions"]) == 1}
        for i, (pos, (ref, alt)) in enumerate(zip(entry["position"], entry["letters"])):
            call = calls.get(int(pos))
            if call and len(call) == 2 and set(call) <= {ref, alt}:
                if int(pos) in skip:
                    measured[key] = call
                    continue
                if haploid and call[0] != call[1]:
                    continue
                keep.append(i)
                mine.append(call.count(alt) // (2 if haploid else 1))
        if key in measured or len(keep) < 12:
            print(key, "read directly by the chip" if key in measured else "too few markers", flush=True)
            continue
        rows = rows[keep][:, columns]
        if "dosage" in entry:
            near = np.abs(entry["position"][keep] - entry["pos"]) < 100_000
            klass, names = phase_dosage(rows[near], entry["dosage"][chosen]), ["0", "1"]
        else:
            klass, names = np.zeros(len(columns), dtype=np.int64), [SITES[key][3]]
            for name in reversed([d[1] for d in entry["definitions"]]):  # earlier definitions win (ABO: B before A)
                names.append(name)
                klass[entry["classes"][name][columns] == 1] = len(names) - 1
            if key == "abo":  # a B letter without the working gene is still O
                klass[entry["classes"]["A"][columns] == 0] = 0
        WORK[key] = {"rows": rows, "position": entry["position"][keep], "klass": klass, "names": names, "pos": entry["pos"],
                     "mine": np.array(mine), "haploid": haploid}
        units = len(columns) if haploid else len(chosen)
        truths = [names[klass[i]] if haploid else "/".join(names[k] for k in sorted((klass[2 * i], klass[2 * i + 1]))) for i in range(units)]
        if key == "abo":
            truths = [blood_group(value) for value in truths]
        truth_share[key] = collections.Counter(truths)
        groups = collections.defaultdict(list)
        for i, value in enumerate(truths):
            groups[value].append(i)
        for members in groups.values():
            random.shuffle(members)
            tasks += [(key, i) for i in members[:people]]
        tasks.append((key, None))
    results = collections.defaultdict(list)
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        for done, (key, truth, probabilities) in enumerate(pool.imap_unordered(job, tasks, chunksize=2), 1):
            results[key].append((truth, probabilities))
            if done % 400 == 0:
                print(done, "/", len(tasks), flush=True)
    folder = vault / "estimates"
    output = folder / f"{sha}.json"
    items = json.loads(output.read_text(encoding="utf-8"))["items"] if only and output.is_file() else {}
    for key, rows in results.items():
        model = next(p for truth, p in rows if truth is None)
        answer = max(model, key=model.get)
        tested = [(truth, max(p, key=p.get)) for truth, p in rows if truth is not None]
        size = collections.Counter(truth for truth, _ in tested)
        # Everyone of a type counts for as many people as that type has in the population.
        right = wrong = 0.0
        for truth, guess in tested:
            if guess == answer:
                weight = truth_share[key][truth] / size[truth]
                right, wrong = right + weight * (truth == guess), wrong + weight * (truth != guess)
        accuracy = right / (right + wrong + 1)  # one imaginary miss, so few examples never give 100%
        same = [truth == guess for truth, guess in tested if guess == answer]
        items[key] = {"answer": answer, "probability": round(min(model[answer], accuracy), 4), "model": round(model[answer], 4),
                      "tested": len(same), "tested_right": sum(same), "markers": len(WORK[key]["mine"]),
                      "share": round(truth_share[key][answer] / sum(truth_share[key].values()), 4)}
        print(key, items[key], flush=True)
    folder.mkdir(mode=0o700, exist_ok=True)
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps({"region": region, "reference_people": int(sum(g == region for g, _ in entry["people"])), "items": items}), encoding="utf-8")
    temporary.chmod(0o600)
    temporary.replace(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("fetch", "estimate"))
    parser.add_argument("--panel", type=Path, required=True)
    parser.add_argument("--vault", type=Path)
    parser.add_argument("--profile", default="main")
    parser.add_argument("--region", choices=("EUR", "AFR", "AMR", "EAS", "SAS"))
    parser.add_argument("--people", type=int, default=60)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--only", nargs="*", default=(), help="recalculate only these ids and keep the rest")
    options = parser.parse_args()
    if options.action == "fetch":
        fetch(options.panel)
    else:
        estimate(options.panel, options.vault, options.profile, options.region, options.people, options.workers, options.only)
