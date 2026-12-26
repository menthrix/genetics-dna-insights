"""Read-only evidence retrieval and conservative SNP matching."""

import json
import re

from . import importer

from .topics import ASCII_LOWER, SOURCE_FILTERS, TOPICS
from .topics import lookup as lookup_topic

RECORD_FIELDS = """
    SELECT r.id,r.module,r.accession,r.build,r.chrom,r.pos,r.rsid,r.ref,r.alts,r.effect,
           r.gene,r.trait,r.classification,r.rank,r.data,m.source,m.version,m.metadata
    FROM refs.records r JOIN refs.modules m ON m.id=r.module
"""
# Disease names such as "retinitis pigmentosa" or "xeroderma pigmentosum" are not physical traits.
DISEASE_PIGMENT = re.compile(r"pigment(?:osa|osum|ary|ed)\b")
# Lactase persistence is informative whether or not the persistence allele is present.
LACTASE = "lactase persistence"
GENE_NAMES = {}  # symbol -> [official full name, gene type]; loaded by the worker from the reference mount
CLINICAL_WARNING = "An independent clinical test is needed to confirm a consumer-file genotype."
HEALTH_PAGE_SIZE = 30
HEALTH_CLASSES = {
    "pathogenic": {"pathogenic", "likely pathogenic"},
    "risk": {"established risk allele", "likely risk allele", "pathogenic, low penetrance",
             "likely pathogenic, low penetrance", "risk factor"},
    "research": {"association"},
}


def attach(db, path, schema="refs"):
    if not path.is_file():
        return False
    if schema not in {"refs", "previous"}:
        raise ValueError("Invalid snapshot slot.")
    db.execute(f"ATTACH DATABASE ? AS {schema}", (path.resolve().as_uri() + "?mode=ro&immutable=1",))
    return True


def modules(db):
    return [json.loads(row[0]) for row in db.execute("SELECT metadata FROM refs.modules ORDER BY id")]


def literal(value):
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def matching_gene_labels(db, gene):
    """Find whole symbols in the compact index, including multi-gene annotations."""
    symbol = gene.translate(ASCII_LOWER)
    labels = db.execute("SELECT DISTINCT gene COLLATE NOCASE FROM refs.records INDEXED BY by_gene")
    return [label for label, in labels if symbol in label.replace(" ", "").translate(ASCII_LOWER).split(",")]


def get_calls(db, query):
    sql = "SELECT marker,chrom,pos,call,status FROM calls WHERE 1=1"
    values = []
    for key, field in (("rsid", "marker"), ("chrom", "chrom"), ("genotype", "call"), ("status", "status")):
        if value := query.get(key):
            sql += f" AND {field}=?"
            values.append(value.lower() if key == "rsid" else value)
    offset = int(query.get("offset", 0))
    if not 0 <= offset <= 1_200_000:
        raise ValueError("Invalid results offset.")
    return [dict(row) for row in db.execute(sql + " ORDER BY marker,chrom,pos LIMIT 75 OFFSET ?",
                                           [*values, offset])]


def select_records(db, report, *, rsid="", gene="", trait="", topic="", source="", classification="",
                   personal=False, recent=False, offset=0, limit=30):
    sql = RECORD_FIELDS
    values = []
    filters = []
    if rsid:
        sql = sql.replace("FROM refs.records r", "FROM refs.records r INDEXED BY by_rsid", 1)
    if personal:
        if not report or report["build"] == "unknown":
            return []
        if rsid:
            sql += " JOIN calls c ON c.marker=r.rsid AND c.chrom=r.chrom AND c.pos=r.pos"
            filters.append("r.build=?")
        else:
            # Use measured positions to probe the reference index. Starting from the
            # entire genome assembly can exhaust the request budget before ranking.
            sql = sql.replace(
                "FROM refs.records r",
                """FROM calls c CROSS JOIN refs.records r INDEXED BY by_position
                   ON r.build=? AND r.chrom=c.chrom AND r.pos=c.pos AND (r.rsid='' OR r.rsid=c.marker)""",
                1,
            )
        filters.extend(["c.status='valid'", "m.source<>'dbSNP'"])
        values.append(report["build"])
    if recent:
        filters.append("""
            NOT EXISTS (SELECT 1 FROM previous.records p JOIN previous.modules old ON old.id=p.module
                        WHERE old.source=m.source AND p.accession=r.accession AND p.build=r.build
                          AND p.chrom=r.chrom AND p.pos=r.pos AND p.effect=r.effect AND p.data=r.data
                          AND p.classification=r.classification AND p.rank=r.rank)
        """)
    if rsid:
        filters.append("r.rsid=?")
        values.append(rsid.lower())
    if gene:
        if personal or rsid:
            filters.append("(',' || replace(r.gene,' ','') || ',') LIKE ? ESCAPE '\\' COLLATE NOCASE")
            values.append("%," + literal(gene) + ",%")
        else:
            labels = matching_gene_labels(db, gene)
            if not labels:
                return []
            sql = sql.replace("FROM refs.records r", "FROM refs.records r INDEXED BY by_gene", 1)
            filters.append("r.gene COLLATE NOCASE IN (" + ",".join("?" for _ in labels) + ")")
            values.extend(labels)
    if trait:
        filters.append("r.trait LIKE ? ESCAPE '\\' COLLATE NOCASE")
        values.append("%" + literal(trait) + "%")
    if source:
        filters.append("m.source=?")
        values.append(source)
    if classification:
        filters.append("r.classification LIKE ? ESCAPE '\\' COLLATE NOCASE")
        values.append("%" + literal(classification) + "%")
    if topic in TOPICS:
        index = None
        if not any((personal, recent, rsid, gene, trait, source, classification)):
            index = lookup_topic(db, topic, limit, offset)
        if index is not None:
            if not index:
                return []
            filters.append("r.id IN (" + ",".join("?" for _ in index) + ")")
            values.extend(index)
        else:
            terms = TOPICS[topic]
            names = sorted(SOURCE_FILTERS.get(topic, ()))
            fragments = ["r.trait LIKE ? ESCAPE '\\' COLLATE NOCASE"] * len(terms)
            values.extend("%" + literal(word) + "%" for word in terms)
            if names:
                fragments.append("m.source IN (" + ",".join("?" for _ in names) + ")")
                values.extend(names)
            filters.append("(" + " OR ".join(fragments) + ")")
    sql += " WHERE " + " AND ".join(filters) if filters else ""
    sql = sql.replace("SELECT r.id", "SELECT DISTINCT r.id", 1) if personal else sql
    rows = db.execute(sql + " ORDER BY r.rank DESC,r.id LIMIT ? OFFSET ?", [*values, limit, offset])
    return [result(db, row, report) for row in rows]


def raw_reference(db, row):
    bindings = (row["build"], row["chrom"], row["pos"], row["rsid"], row["rsid"])
    options = db.execute("""
        SELECT DISTINCT r.ref,r.alts FROM refs.records r JOIN refs.modules m ON m.id=r.module
        WHERE m.source='dbSNP' AND r.build=? AND r.chrom=? AND r.pos=? AND r.ref<>''
          AND (r.rsid=? OR ?='') LIMIT 3
    """, bindings).fetchall()
    return tuple(options[0]) if len(options) == 1 else ("", "")


def assembly_mapping(db, row, report):
    """Map unique dbSNP placements with identical or complementary allele sets."""
    if not row["rsid"] or report["build"] == "unknown":
        return None
    snp_modules = [item[0] for item in db.execute("SELECT id FROM refs.modules WHERE source='dbSNP'")]
    if not snp_modules:
        return None
    placeholders = ",".join("?" for _ in snp_modules)
    sql = """
        SELECT DISTINCT r.chrom,r.pos,r.ref,r.alts FROM refs.records r INDEXED BY by_rsid
        WHERE r.rsid=? AND r.build=? AND r.ref<>'' AND r.module IN ({}) LIMIT 2
    """.format(placeholders)
    originals = db.execute(sql, (row["rsid"], report["build"], *snp_modules)).fetchall()
    targets = db.execute(sql, (row["rsid"], row["build"], *snp_modules)).fetchall()
    if len(originals) != 1 or len(targets) != 1:
        return None
    original, target = originals[0], targets[0]
    if (target["chrom"], target["pos"]) != (row["chrom"], row["pos"]) or original["chrom"] != target["chrom"]:
        return None
    old_alleles = {original["ref"], *original["alts"].split(",")}
    new_alleles = {target["ref"], *target["alts"].split(",")}
    if frozenset(old_alleles) in importer.AMBIGUOUS:
        return None
    if old_alleles == new_alleles and original["ref"] == target["ref"]:
        return original, False
    if ({allele.translate(importer.COMPLEMENT) for allele in old_alleles} == new_alleles
            and original["ref"].translate(importer.COMPLEMENT) == target["ref"]):
        return original, True
    return None


def observation(db, row, report):
    source = row["source"]
    if not row["build"]:
        return {"status": "context_only"}
    if not report or report["build"] == "unknown":
        return {"status": "assembly_unverified"}
    lookup = row["chrom"], row["pos"]
    mapping = None
    if report["build"] != row["build"]:
        mapping = assembly_mapping(db, row, report)
        if not mapping:
            return {"status": "assembly_unverified"}
        lookup = mapping[0]["chrom"], mapping[0]["pos"]
    if row["rsid"]:
        calls = db.execute("SELECT * FROM calls WHERE marker=?", (row["rsid"],)).fetchall()
    else:
        calls = db.execute("SELECT * FROM calls WHERE chrom=? AND pos=? LIMIT 3", (row["chrom"], row["pos"])).fetchall()
    compatible = [call for call in calls if (call["chrom"], call["pos"]) == lookup]
    if not compatible:
        return {"status": "coordinate_conflict" if calls else "unmeasured"}
    if len(compatible) != 1 or compatible[0]["status"] == "conflict":
        return {"status": "conflict"}
    call = compatible[0]
    if call["status"] != "valid":
        return {"status": call["status"]}
    basic = {"observed_genotype": call["call"], "marker": call["marker"],
             "observed_locus": f"{report['build']} chr{call['chrom']}:{call['pos']}"}
    if report["strand_origin"] == "conflict":
        return basic | {"status": "strand_metadata_conflict"}
    if source == "dbSNP":
        return basic | {"status": "identity_only"}
    if source in {"ClinPGx", "CPIC", "PharmVar"}:
        return basic | {"status": "pgx_context_only"}
    ref, alts, effect = row["ref"], row["alts"].split(",") if row["alts"] else [], row["effect"]
    db_ref, db_alts = raw_reference(db, dict(row) | {"rsid": row["rsid"] or call["marker"]})
    if db_ref and ref and (db_ref != ref or not set(alts) <= set(db_alts.split(","))):
        return basic | {"status": "reference_conflict"}
    if source == "GWAS Catalog" and not ref:
        # The Catalog's reported effect is not asserted to be forward. A unique orientation
        # can only be inferred using a coordinate- and identifier-matched biallelic dbSNP record.
        ref, alts = db_ref, db_alts.split(",") if db_alts else []
        if not ref or len(alts) != 1 or frozenset((ref, *alts)) in importer.AMBIGUOUS:
            return basic | {"status": "effect_orientation_unverified"}
        possible = {ref, *alts}
        candidates = {effect, effect.translate(importer.COMPLEMENT)} & possible
        if len(candidates) != 1:
            return basic | {"status": "effect_orientation_unverified"}
        effect = next(iter(candidates))
    if not effect or not ref or (source == "gnomAD" and not row["rsid"] and not db_ref):
        return basic | {"status": "reference_unverified"}
    if mapping:
        original, flip = mapping
        normalized = importer.forward_call(call["call"], report["strand"], original["ref"], original["alts"].split(","))
        if normalized and flip:
            normalized = "".join(sorted(normalized.translate(importer.COMPLEMENT)))
        if normalized and not set(normalized) <= {ref, *alts}:
            normalized = None
        basic["assembly_mapping"] = "Unique dbSNP placements on both assemblies"
    else:
        normalized = importer.forward_call(call["call"], report["strand"], ref, alts)
    if not normalized:
        return basic | {"status": "alleles_unverified"}
    if len(normalized) == 1 and effect != normalized:
        return basic | {"status": "ploidy_unverified", "forward_genotype": normalized}
    return basic | {"status": "matched", "forward_genotype": normalized,
                    "effect_detected": effect in normalized, "effect_allele": effect,
                    "call_copies": len(normalized), "strand_basis": report["strand_origin"]}


def result(db, row, report):
    data = json.loads(row["data"])
    item = {key: row[key] for key in ("id", "accession", "source", "version", "build", "chrom", "pos", "rsid",
                                     "ref", "alts", "effect", "gene", "trait", "classification", "rank")}
    item["observation"] = observation(db, row, report)
    item["release"] = json.loads(row["metadata"])["release"]
    item["record"] = data
    symbols = [part.strip() for part in re.split(r"[,;|]", row["gene"]) if part.strip()]
    item["gene_names"] = {symbol: GENE_NAMES[symbol] for symbol in symbols[:6] if symbol in GENE_NAMES}
    if row["source"] == "ClinVar":
        item["category"] = health_category(row["classification"]) or "other"
        item["warning"] = ("Research association. The reference summary supplies no allele-specific direction "
                           "or estimate of risk.") if item["category"] == "research" else CLINICAL_WARNING
        item["verification"] = clinvar_verification(item, report)
    if row["source"] in {"ClinPGx", "CPIC", "PharmVar"}:
        item["warning"] = "Educational evidence. Phasing, required sites and copy number are unverified."
    if row["source"] == "GWAS Catalog":
        study = data.get("STUDY ACCESSION")
        if study:
            item["study_context"] = [
                json.loads(entry[0]) for entry in db.execute("""
                    SELECT data FROM refs.records
                    WHERE accession=? AND classification IN ('gwas-studies','gwas-ancestry') LIMIT 4
                """, (study,))
            ]
    return item


def source_record(db, key, report):
    item = db.execute(RECORD_FIELDS + " WHERE r.id=?", (key,)).fetchone()
    return result(db, item, report) if item else None


def classification_terms(classification):
    return {term.strip() for term in re.split(r"[/;|]", classification.lower().replace("_", " ")) if term.strip()}


def health_category(classification):
    terms = classification_terms(classification)
    if any(term.startswith("conflicting ") for term in terms):
        return "conflicting"
    named = next((name for name, classifications in HEALTH_CLASSES.items() if terms & classifications), None)
    return named or ("drug_response" if "drug response" in terms else None)


def trusted(item, include_benign=False):
    """Reliable consumer-chip reading, at least two ClinVar review stars, and (unless asked) not purely benign."""
    info = item["record"].get("germline_info", {})
    frequency = None
    for key in ("AF_EXAC", "AF_TGP", "AF_ESP"):
        try:
            frequency = float(info[key])
            break
        except (KeyError, ValueError):
            continue
    benign_only = classification_terms(item["classification"]) <= {"benign", "likely benign"}
    return (frequency is not None and frequency >= 0.01 and item["chrom"].isdigit()
            and item["rank"] >= 2 and (include_benign or not benign_only))


def clinvar_verification(item, report):
    """Keep the match, the public annotation, and clinical confirmation distinct."""
    data = item["record"]
    vcf = data.get("germline_info", {})
    observation = item["observation"]
    cautions = []
    pure_pathogenic = classification_terms(item["classification"]) <= HEALTH_CLASSES["pathogenic"]
    conflicting = data.get("conflicting_submissions") not in (None, "", ".")
    if item["category"] == "pathogenic":
        if item["rank"] < 3:
            cautions.append("ClinVar shows neither an expert panel nor a practice guideline for this classification.")
        if conflicting or not pure_pathogenic:
            cautions.append("The submitted classifications are mixed or have reported conflicts.")
    if observation["status"] == "matched":
        if observation.get("strand_basis") != "header":
            cautions.append("The file header did not independently declare the strand used for this match.")
        if report["build_origin"] != "header":
            cautions.append("The genome version was selected at import.")
        if item["chrom"] in {"X", "Y", "XY", "MT"}:
            cautions.append("The consumer call leaves chromosome copy count and dosage unresolved.")
        if observation.get("assembly_mapping"):
            cautions.append("The file and the reference use different genome versions.")
    prioritized = (item["category"] == "pathogenic" and observation.get("effect_detected") is True
                   and not cautions)
    return {"prioritized": prioritized, "cautions": cautions,
            "scope": "Variant-level classification. Check the separate ClinVar record for the specific condition.",
            "hgvs": vcf.get("CLNHGVS", ""), "submissions": vcf.get("CLNSIGSCV", "")}


def review_measured_health(db, report, *, reference_ready, offset=0, topic="health", followup=False,
                           only_trusted=False, include_benign=False):
    """Review measured biallelic SNP calls against the matching ClinVar assembly."""
    if not report:
        return {"status": "needs_import"}
    if report["synthetic"]:
        return {"status": "needs_user_import"}
    if report["build"] not in {"GRCh37", "GRCh38"}:
        return {"status": "needs_assembly"}
    releases = sorted({item["version"] for item in modules(db)
                       if item["source"] == "ClinVar" and item.get("build", "") in {"", report["build"]}}) if reference_ready else []
    if not releases:
        return {"status": "needs_clinvar"}

    # Drive the indexed lookup from measured calls. Ranking public reference records
    # before doing the join can hide matches or time out on multi-million-row releases.
    sql = RECORD_FIELDS.replace("m.metadata", "m.metadata,c.call AS file_call", 1).replace(
        "FROM refs.records r",
        """FROM calls c CROSS JOIN refs.records r INDEXED BY by_position
           ON r.build=? AND r.chrom=c.chrom AND r.pos=c.pos AND r.rsid=c.marker""",
        1,
    )
    rows = db.execute(sql + """
        WHERE c.status='valid' AND m.source='ClinVar' AND length(r.ref)=1
          AND length(r.alts)=1 AND r.alts=r.effect AND r.ref<>r.alts
        ORDER BY r.rank DESC,r.id
    """, (report["build"],))
    items = []
    seen = set()
    totals = dict.fromkeys((*HEALTH_CLASSES, "conflicting", "drug_response", "lactase", "other"), 0)
    terms = TOPICS[topic]
    for row in rows:
        category = health_category(row["classification"]) or "other"
        label = row["trait"].translate(ASCII_LOWER)
        # Only the association records for lactase persistence itself; other variants merely list it as a condition.
        lactase = (topic == "nutrition" and LACTASE in label
                   and "association" in classification_terms(row["classification"]))
        if lactase:
            category = "lactase"
        if topic != "health":
            match_label = DISEASE_PIGMENT.sub("", label) if topic == "traits" else label
            drug = topic == "medication" and category == "drug_response"
            if not drug and not lactase and not any(term in match_label for term in terms):
                continue
        if (followup and (category != "pathogenic" or row["rank"] < 3)) or (
                topic == "health" and category in {"other", "drug_response"}):
            continue
        normalized = importer.forward_call(row["file_call"], report["strand"], row["ref"], [row["effect"]])
        if not normalized or (row["effect"] not in normalized and not lactase):
            continue
        variant = (row["accession"], row["chrom"], row["pos"], row["effect"], row["classification"])
        if variant in seen:
            continue
        item = result(db, row, report)
        observation = item["observation"]
        measured = observation.get("effect_detected") is True or (lactase and observation.get("status") == "matched")
        if not measured or (followup and not item["verification"]["prioritized"]):
            continue
        if only_trusted and not trusted(item, include_benign):
            continue
        seen.add(variant)
        totals[category] += 1
        if offset < len(seen) <= offset + HEALTH_PAGE_SIZE:
            items.append(item | {"category": category, "lactase": lactase})
    return {"status": "ready", "assembly": report["build"], "strand": report["strand"],
            "usable_calls": report["statuses"].get("valid", 0), "releases": releases,
            "totals": totals, "total": len(seen), "offset": offset, "page_size": HEALTH_PAGE_SIZE, "items": items}


def evidence_terms(question, topic):
    marker = re.search(r"\brs[1-9][0-9]{0,15}\b", question, re.I)
    genes = [name for name in re.findall(r"\b[A-Z][A-Z0-9-]{1,14}\b", question)
             if name not in {"DNA", "SNP", "GWAS", "AI", "CSV", "RNA", "ALL", "THE"}]
    if marker:
        return {"rsid": marker.group().lower()}
    if genes:
        return {"gene": genes[0]}
    if topic in TOPICS:
        return {"topic": topic}
    lowered = question.lower()
    for name in ("medication", "sleep", "nutrition", "traits", "population", "health", "metabolism"):
        words = TOPICS[name]
        if any(word in lowered for word in words):
            return {"topic": name}
    return {}
