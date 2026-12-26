"use strict";

const $ = (id) => document.getElementById(id);
const number = new Intl.NumberFormat("en"); // i18n.js turns numbers into German notation
const views = {
  overview: ["Overview", "Import quality, measured markers, and reference status."],
  ask: ["Ask My DNA", "Explore your measured markers and trace each finding to its evidence."],
  variants: ["Variant Explorer", "Look up measured genotypes and inspect their call quality."],
  insights: ["Genetic Insights", "Explore evidence by topic."],
  evidence: ["Evidence Explorer", "Inspect the installed source records and the basis for each match."],
  research: ["Research Discovery", "Review additions and changes since the previous reference release."],
  system: ["System Monitor", "Check local hardware, model activity, storage, and isolation."],
};
const topics = {
  metabolism: "Metabolism", nutrition: "Nutrition", sleep: "Sleep", traits: "Physical traits",
  medication: "Medication research", health: "Genetic health", population: "Population genetics",
};
const topicExplanations = {
  metabolism: "DNA changes studied for how the body processes substances, including caffeine and sugars.",
  nutrition: "DNA changes studied for how the body uses nutrients, including milk sugars and vitamins.",
  sleep: "DNA changes studied in connection with sleep and the body clock.",
  traits: "DNA changes studied for physical traits such as hair, eye color, and pigmentation.",
  medication: "Research on how DNA changes can affect a response to medication. Ask your prescriber before changing medication.",
  health: "DNA changes with public classifications for health conditions and disease risk.",
  population: "Where your DNA comes from: an ancestry estimate compared with reference groups from around the world, and your father's line.",
};
const geneNotes = {
  GALT: "GALT helps your body process galactose, a sugar that is part of the sugar in milk.",
  G6PD: "G6PD helps protect red blood cells from damage.",
  CFTR: "CFTR helps control the movement of salt and water in cells.",
};
const suggestions = {
  en: ["What variants are present in my data?", "What has been studied about caffeine metabolism?", "Which variants have evidence related to lactose digestion?", "What are the limits of my measured markers?"],
  it: ["Quali varianti sono presenti nei miei dati?", "Quali studi riguardano il metabolismo della caffeina?", "Quali varianti sono associate al lattosio?", "Quali marcatori sono stati misurati?"],
  de: ["Welche Varianten sind in meinen Daten vorhanden?", "Was ist über den Koffeinstoffwechsel bekannt?", "Welche Varianten wurden mit Laktose in Verbindung gebracht?", "Welche Marker wurden gemessen?"],
};
let status = null;
let view = "overview";
let activeTopic = "report";
let variantOffset = 0;
let healthOffset = 0;
let working = false;
let profile = "main";
try { profile = localStorage.getItem("dna-profile") || "main"; } catch { /* private mode: main profile */ }

function el(tag, value, css) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = String(value);
  if (css) node.className = css;
  return node;
}

function erase(id) { $(id).replaceChildren(); }

function keyValues(parent, object) {
  const list = el("dl", undefined, "kv");
  for (const [label, value] of Object.entries(object)) {
    if (value === undefined || value === null || value === "") continue;
    list.append(el("dt", label), el("dd", value));
  }
  parent.append(list);
}

function bytes(value) {
  if (!Number.isFinite(value)) return "Unavailable";
  if (value < 1024 ** 2) return `${number.format(Math.round(value / 1024))} KiB`;
  const gb = value >= 1024 ** 3;
  return `${(value / 1024 ** (gb ? 3 : 2)).toFixed(1)} ${gb ? "GiB" : "MiB"}`;
}

async function request(path, data, options) {
  const init = data === undefined ? { headers: {} } : {
    method: "POST",
    headers: { ...(options || { "Content-Type": "application/json" }) },
    body: options ? data : JSON.stringify(data),
  };
  init.headers["X-Profile"] = profile;
  const response = await fetch(path, { ...init, credentials: "same-origin", cache: "no-store" });
  const result = await response.json();
  if (response.status === 401 && result.signin) {
    location.assign("/login");
    throw Error("Sign in with your passkey.");
  }
  if (!response.ok) throw Error(result.error || "The local operation failed.");
  return result;
}

async function task(label, action) {
  if (working) return;
  working = true;
  $("insight-filter").disabled = true;
  $("error").hidden = true;
  $("progress").textContent = label;
  $("progress").hidden = false;
  try {
    await action();
  } catch (error) {
    $("error").textContent = error.message || "The local operation failed.";
    $("error").hidden = false;
  } finally {
    working = false;
    $("insight-filter").disabled = false;
    $("progress").hidden = true;
  }
}

function webExplainBox(gene, rsid, condition) {
  const section = el("section", undefined, "card-section web-explain");
  section.append(el("h3", "Explain with web search"));
  const sent = [gene, rsid].filter(Boolean).join(" and ");
  section.append(el("p", `Searches MedlinePlus, NCBI Gene and Europe PMC, then the local AI explains what they say. Only ${sent} leave the server, never your DNA letters or your file.`, "web-note"));
  const row = el("div", undefined, "web-row");
  const language = el("select");
  for (const [value, label] of [["it", "Italiano"], ["en", "English"], ["de", "Deutsch"]]) {
    const option = el("option", label);
    option.value = value;
    language.append(option);
  }
  language.value = $("language")?.value === "en" ? "it" : $("language")?.value || "it";
  const button = el("button", "Search and explain", "secondary");
  button.type = "button";
  const output = el("div", undefined, "web-output");
  button.addEventListener("click", async () => {
    button.disabled = true;
    output.replaceChildren(el("p", "Searching public sources and writing the explanation. This can take up to a minute…", "web-note"));
    try {
      const result = await request("/api/web-explain", { gene: gene || "", rsid: rsid || "", condition, language: language.value });
      output.replaceChildren();
      if (result.explanation) {
        output.append(el("p", "AI summary of the sources below. It can contain mistakes, so check the sources before relying on it.", "web-warning"));
        const written = el("p", result.explanation, "web-summary");
        written.translate = false;
        output.append(written);
        if (result.points?.length) {
          const list = el("ul", undefined, "web-points");
          list.translate = false;
          for (const point of result.points) list.append(el("li", point));
          output.append(list);
        }
      } else if (result.sources?.length) {
        output.append(el("p", result.busy ? "The local AI is busy or didn't answer. Try again in a moment, or read the sources directly." : "The local AI isn't available. You can read the sources directly.", "web-warning"));
      } else {
        output.append(el("p", "The public sources had nothing about this gene or variant.", "web-warning"));
      }
      if (result.sources?.length) {
        const list = el("ul", undefined, "web-sources");
        for (const source of result.sources) {
          const link = el("a", source.name);
          link.href = source.url;
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          const item = el("li");
          item.append(link);
          list.append(item);
        }
        output.append(el("h4", "Sources"), list);
      }
      if (result.failed?.length) output.append(el("p", `Couldn't reach: ${result.failed.join(", ")}.`, "web-note"));
    } catch (error) {
      output.replaceChildren(el("p", error.message || "The web search failed.", "web-warning"));
    } finally {
      button.disabled = false;
    }
  });
  row.append(language, button);
  section.append(row, output);
  return section;
}

function renderOverview() {
  const report = status.report;
  $("mode").textContent = status.demo ? "Synthetic demo" : "Offline worker";
  $("import-form").hidden = status.demo;
  $("load-demo").hidden = !status.demo;
  $("delete").hidden = !report;
  $("import-description").textContent = status.demo
    ? "Load invented markers and evidence to try the workflow."
    : "CSV, TSV, TXT or ZIP. The vault retains the original upload and its SHA-256 digest.";
  const fmt = (value) => number.format(value || 0);
  const pct = (part, whole) => whole ? `${(100 * part / whole).toFixed(part / whole > 0.995 && part !== whole ? 2 : 1)}%` : "—";
  const originText = { header: "From file header", "user-declared": "Selected at import", conflict: "Header conflict", unknown: "Not detected" };
  const chromosomes = status.chromosomes || {};
  const rows = report?.quality?.rows || report?.unique_loci || 0;
  const valid = report?.statuses?.valid || 0;
  const matching = status.modules.filter((module) => !module.build || module.build === report?.build);

  erase("metrics");
  const strandKnown = report && report.strand !== "unknown";
  for (const [label, value, note, tone] of [
    ["Markers in file", fmt(rows), report ? `${fmt(report.unique_loci)} unique marker IDs` : "No file imported"],
    ["Usable calls", fmt(valid), report ? `${pct(valid, rows)} of rows` : ""],
    ["Genome build", report?.build || "Pending", report ? originText[report.build_origin] || report.build_origin : "", report && report.build_origin !== "header" ? "warn" : ""],
    ["Strand", strandKnown ? report.strand[0].toUpperCase() + report.strand.slice(1) : report ? "Unknown" : "Pending",
      report ? originText[report.strand_origin] || report.strand_origin : "", report && report.strand_origin !== "header" ? "warn" : ""],
    ["ClinVar match set", matching.length ? matching.map((module) => module.release).filter((v, i, a) => a.indexOf(v) === i).join(", ") : "None",
      matching.length ? `${matching.length} of ${status.modules.length} installed modules apply` : `${status.modules.length} modules installed`, matching.length ? "" : "warn"],
  ]) {
    const card = el("article", undefined, `metric ${tone || ""}`);
    card.append(el("span", label), el("strong", value));
    if (note) card.append(el("small", note));
    $("metrics").append(card);
  }

  erase("quality-bar"); erase("quality-legend");
  const statusLabels = { valid: "Usable", missing: "No call", indel: "Insertion / deletion", uncertain_ploidy: "Uncertain copy number",
    unexpected_ploidy: "Unexpected single letter", conflict: "Conflicting rows", partial: "Partial call", ambiguous_call: "Unreadable call",
    malformed: "Malformed row", conflicting_columns: "Conflicting columns" };
  const statusHelp = { valid: "Two clear letters (or one on a single-copy chromosome). Used for matching.",
    missing: "The chip gave no reading here.", indel: "Reported as I/D. The app does not interpret these.",
    uncertain_ploidy: "Two letters on Y, MT or XY. Copy number cannot be confirmed, so these are held back." };
  const statusCounts = { ...(report?.statuses || {}) };
  if (report?.quality?.malformed) statusCounts.malformed = report.quality.malformed;
  const ordered = Object.entries(statusCounts).sort(([a, x], [b, y]) => (a === "valid" ? -1 : b === "valid" ? 1 : y - x));
  $("quality-total").textContent = report ? `${fmt(rows)} rows` : "";
  $("quality-bar").setAttribute("aria-label", ordered.map(([key, count]) => `${statusLabels[key] || key}: ${fmt(count)}`).join(", ") || "No data");
  ordered.forEach(([key, count], index) => {
    const segment = el("span", undefined, `seg s${Math.min(index, 4)}`);
    segment.style.flexGrow = String(Math.max(count, rows / 400));
    segment.title = `${statusLabels[key] || key}: ${fmt(count)}`;
    $("quality-bar").append(segment);
    const item = el("li");
    const head = el("div", undefined, "legend-head");
    const name = el("span"); name.append(el("i", undefined, `swatch s${Math.min(index, 4)}`), statusLabels[key] || key.replaceAll("_", " "));
    head.append(name, el("strong", `${fmt(count)} · ${pct(count, rows)}`));
    item.append(head);
    if (statusHelp[key]) item.append(el("small", statusHelp[key]));
    $("quality-legend").append(item);
  });
  if (!report) $("quality-legend").append(el("li", "Import a file to see its call quality."));

  erase("checks");
  const checks = [];
  if (report) {
    checks.push(report.build_origin === "header"
      ? ["ok", "Genome build declared in file", `The header names ${report.build}. Positions are compared against ${report.build} references only.`]
      : ["warn", "Genome build not from file header", `Build ${report.build} came from: ${originText[report.build_origin] || report.build_origin}.`]);
    checks.push(report.strand_origin === "header"
      ? ["ok", "Strand declared in file", `Calls are read on the ${report.strand} strand.`]
      : ["warn", "Strand not recognised", "The importer did not read a strand from the header. A/T and C/G markers cannot be oriented and are skipped during matching, and no match can reach the highest-priority tier."]);
    const auto = Object.entries(chromosomes).filter(([key]) => /^\d+$/.test(key))
      .reduce((sum, [, item]) => ({ het: sum.het + item.heterozygous, two: sum.two + item.two_letter }), { het: 0, two: 0 });
    const x = chromosomes.X;
    if (x && x.two_letter && auto.two) {
      const xRate = x.heterozygous / x.two_letter, autoRate = auto.het / auto.two;
      if (xRate < autoRate / 10) checks.push(["warn", "X calls look single-copy",
        `Only ${pct(x.heterozygous, x.two_letter)} of X calls are mixed, against ${pct(auto.het, auto.two)} on other chromosomes. The file writes them as two letters, and they are counted as usable two-copy calls. Treat X-linked results as one copy.`]);
      else checks.push(["ok", "X calls look two-copy", `${pct(x.heterozygous, x.two_letter)} of X calls are mixed (other chromosomes: ${pct(auto.het, auto.two)}).`]);
    }
    const y = chromosomes.Y;
    if (y?.rows) checks.push(["info", "Y chromosome measured but not used", `${fmt(y.rows)} Y rows are in the file. None are used for matching because their copy number cannot be confirmed.`]);
    const unused = status.modules.filter((module) => module.build && module.build !== report.build);
    if (unused.length) checks.push(["info", `${unused.length} installed module${unused.length > 1 ? "s" : ""} not used`,
      `${unused.map((m) => `${m.source} ${m.build}`).join(", ")} is for a different build. Without dbSNP installed, no cross-build mapping happens.`]);
    checks.push(["ok", "Original file retained", `SHA-256 ${report.sha256.slice(0, 12)}… is stored with the original upload and can be re-checked from any result card.`]);
    if (report.duplicate_rows) checks.push(["warn", "Duplicate rows", `${fmt(report.duplicate_rows)} duplicate rows were merged.`]);
  }
  const warnings = checks.filter(([tone]) => tone === "warn").length;
  $("checks-summary").textContent = report ? (warnings ? `${warnings} to review` : "All clear") : "";
  if (!checks.length) $("checks").append(el("li", "Import a file to run the checks."));
  for (const [tone, title, detail] of checks) {
    const item = el("li", undefined, `check ${tone}`);
    item.append(el("span", tone === "ok" ? "✓" : tone === "warn" ? "!" : "i", "check-icon"));
    const body = el("div"); body.append(el("strong", title), el("small", detail));
    item.append(body);
    $("checks").append(item);
  }

  erase("coverage");
  const coverage = report?.coverage || {};
  const order = [...Array.from({ length: 22 }, (_, index) => String(index + 1)), "X", "Y", "XY", "MT"];
  const shown = order.filter((key) => /^\d+$/.test(key) || key === "X" || key === "Y" || (chromosomes[key]?.rows || coverage[key]));
  const totals = shown.map((key) => chromosomes[key]?.rows ?? coverage[key] ?? 0);
  const peak = Math.max(1, ...totals);
  $("coverage").style.setProperty("--cols", String(shown.length));
  if (!report) $("coverage").append(el("p", "Import a file to see coverage."));
  else shown.forEach((key, index) => {
    const total = totals[index], usable = coverage[key] || 0, held = Math.max(0, total - usable);
    const column = el("div", undefined, "col");
    column.title = `Chromosome ${key}: ${fmt(total)} rows, ${fmt(usable)} usable, ${fmt(held)} held back`;
    column.setAttribute("role", "img");
    column.setAttribute("aria-label", column.title);
    const track = el("div", undefined, "col-track");
    const stack = el("div", undefined, "col-stack");
    stack.style.height = `${(100 * total) / peak}%`;
    const usableBar = el("span", undefined, "usable"); usableBar.style.flexGrow = String(usable);
    const heldBar = el("span", undefined, "held"); heldBar.style.flexGrow = String(held);
    stack.append(heldBar, usableBar);
    track.append(stack);
    column.append(el("small", total >= 1000 ? `${Math.round(total / 1000)}k` : fmt(total), "col-value"), track, el("span", key, "col-label"));
    $("coverage").append(column);
  });

  erase("report");
  if (report) {
    const details = el("details", undefined, "details");
    details.append(el("summary", "Import quality report"));
    keyValues(details, {
      "Assembly source": report.build_origin, "Strand": report.strand,
      "Strand source": report.strand_origin, "Duplicate rows": report.duplicate_rows,
      "SHA-256": report.sha256,
      ...Object.fromEntries(Object.entries(report.quality).map(([key, count]) => [key.replaceAll("_", " "), number.format(count)])),
    });
    $("report").append(details);
  }

  erase("releases");
  if (!status.modules.length) $("releases").append(el("p", "No reference snapshot installed."));
  for (const module of status.modules) {
    const details = el("details", undefined, "details");
    const summary = el("summary");
    const used = !module.build || module.build === report?.build;
    summary.append(`${module.source} ${module.build || ""} · ${module.release}`,
      el("span", used ? "Used for your file" : "Not used: different build", `tag ${used ? "ok" : "muted"}`));
    details.append(summary);
    keyValues(details, { Version: module.version, License: module.license, Purpose: module.purpose,
      "Official source": module.url, "SHA-256": module.sha256, "NCBI MD5": module.upstream_md5 });
    $("releases").append(details);
  }
  const sources = [...new Set(status.modules.map(({ source }) => source))];
  const selection = $("source").value;
  $("source").replaceChildren(new Option("All sources", ""), ...sources.map((source) => new Option(source, source)));
  if (sources.includes(selection)) $("source").value = selection;
}

function namedConditions(text) {
  return text.split("|").map((name) => name.replaceAll("_", " ").trim())
    .filter((name) => name && !/^(?:not (?:provided|specified|reported|applicable|available)|unspecified|unknown|n\/a|\.)$/i.test(name));
}

function plainInsight(record) {
  const observation = record.observation;
  const detected = observation.status === "matched" && observation.effect_detected === true;
  const statusText = detected ? "Reported in your file" :
    observation.status === "matched" ? "Allele absent in your call" :
    observation.status === "unmeasured" ? "Spot absent from your file" : "Match unavailable";
  const file = detected
    ? `Your consumer DNA file reports the letter ${observation.effect_allele} here. A clinical test can confirm the reading.`
    : observation.status === "matched"
      ? "Your file measured this spot and did not show the letter described in this record."
      : observation.status === "unmeasured"
        ? "Your DNA file has no reading at this spot."
        : "The app could not confirm a match in your DNA file.";
  const clinical = record.source === "ClinVar";
  const classification = record.classification.replaceAll("_", " ").toLowerCase();
  const category = clinical ? record.category : undefined;
  let meaning = "This is a published reference entry. Its relevance depends on the evidence and the particular DNA change.";
  let guidance = "This entry alone gives no reason to change your care.";
  if (category === "pathogenic") {
    meaning = "ClinVar reports that this change can contribute to a health condition. The exact condition and how it is inherited require a separate check.";
    if (detected) guidance = record.verification?.prioritized
      ? "Worth discussing with a doctor or genetic counselor. Ask about independent clinical confirmation."
      : "Treat this as a preliminary reading. Ask a clinician to confirm it before using it for health decisions.";
  } else if (category === "risk") {
    meaning = "ClinVar reports a link to a health condition. This record leaves your individual chance of developing it unknown.";
  } else if (category === "drug_response") {
    meaning = "ClinVar records that this variant can change how your body handles specific medicines, listed under Linked conditions. It matters only if you take or are prescribed one of them.";
    guidance = "Mention it to your doctor or pharmacist before starting one of the listed medicines. Don't change current medication on your own.";
  } else if (category === "conflicting") {
    meaning = "ClinVar submitters disagree about what this DNA change means.";
  } else if (category === "research" || record.source === "GWAS Catalog") {
    meaning = "Researchers reported a statistical link. This entry leaves your personal risk unknown.";
    if (category === "research") meaning += " The ClinVar summary leaves the direction of risk for this allele unclear.";
  } else if (clinical && /^(?:likely )?benign(?:\s*\/\s*(?:likely )?benign)?$/.test(classification)) {
    meaning = "ClinVar reports that this change is harmless or likely harmless for the condition reviewed.";
  } else if (clinical && classification.includes("uncertain significance")) {
    meaning = "There is too little evidence to know whether this change affects health.";
  }
  return { statusText, file, meaning, guidance };
}


const consequenceText = {
  missense_variant: "Changes one building block (amino acid) of the protein. The effect ranges from none to serious, depending on where it falls.",
  nonsense: "Creates an early stop signal, so the protein is usually cut short and often stops working.",
  stop_gained: "Creates an early stop signal, so the protein is usually cut short and often stops working.",
  stop_lost: "Removes the protein's stop signal, so the protein comes out longer than normal.",
  start_lost: "Damages the signal where the protein starts, which can stop it being made.",
  initiator_codon_variant: "Damages the signal where the protein starts, which can stop it being made.",
  frameshift_variant: "Shifts how the gene is read, which usually breaks the protein.",
  synonymous_variant: "Swaps a DNA letter without changing the protein. Usually harmless.",
  intron_variant: "Sits inside the gene but outside the part that codes for the protein. Usually a small or no effect.",
  splice_donor_variant: "Sits where the gene's message is cut and re-joined, and can disrupt the protein.",
  splice_acceptor_variant: "Sits where the gene's message is cut and re-joined, and can disrupt the protein.",
  splice_region_variant: "Sits near where the gene's message is cut and re-joined. It may or may not disrupt the protein.",
  "3_prime_UTR_variant": "Sits in a control region after the protein-coding part. It can change how much protein is made, not the protein itself.",
  "5_prime_UTR_variant": "Sits in a control region before the protein-coding part. It can change how much protein is made, not the protein itself.",
  "non-coding_transcript_variant": "Sits in a part of the gene's RNA that does not make protein.",
  upstream_gene_variant: "Sits just before the gene, possibly in a region that switches it on or off.",
  downstream_gene_variant: "Sits just after the gene.",
  no_sequence_alteration: "ClinVar lists no change to the DNA sequence for this record.",
};
const reviewStars = {
  practice_guideline: [4, "Professional practice guideline"],
  reviewed_by_expert_panel: [3, "Reviewed by an expert panel"],
  "criteria_provided,_multiple_submitters,_no_conflicts": [2, "Several labs agree, each with stated criteria"],
  "criteria_provided,_conflicting_classifications": [1, "Labs disagree"],
  "criteria_provided,_single_submitter": [1, "One lab, with stated criteria"],
};

function percent(value) {
  if (value >= 0.995 && value < 1) return "over 99%";
  if (value >= 0.1) return `${Math.round(value * 100)}%`;
  if (value >= 0.001) return `${(value * 100).toFixed(1)}%`;
  return `${(value * 100).toPrecision(1)}%`;
}

function variantFacts(record) {
  const info = record.record?.germline_info || {};
  const observation = record.observation;
  const frequencies = [["AF_EXAC", "ExAC"], ["AF_TGP", "1000 Genomes"], ["AF_ESP", "ESP"]]
    .filter(([key]) => info[key] !== undefined && Number.isFinite(Number(info[key])))
    .map(([key, name]) => [Number(info[key]), name]);
  const [frequency, cohort] = frequencies[0] || [undefined, undefined];
  const band = frequency === undefined ? "unknown" : frequency >= 0.05 ? "common" : frequency >= 0.01 ? "uncommon"
    : frequency >= 0.001 ? "rare" : "very rare";
  const consequences = (info.MC || "").split(",").map((item) => item.split("|").pop()).filter(Boolean);
  const [stars, reviewLabel] = reviewStars[info.CLNREVSTAT || record.record?.review] || [0, "No stated criteria"];
  const submissions = (info.CLNSIGSCV || "").split("|").filter(Boolean).length;
  const votes = (info.CLNSIGCONF || "").split("|").map((part) => part.match(/^(.+?)_?\((\d+)\)$/))
    .filter(Boolean).map(([, label, count]) => [label.replaceAll("_", " "), Number(count)]);
  const copies = observation.forward_genotype && observation.effect_allele
    ? [...observation.forward_genotype].filter((letter) => letter === observation.effect_allele).length : undefined;
  return { frequency, cohort, band, consequences, stars, reviewLabel, submissions, votes, copies,
    chromosome: record.chrom, conditions: namedConditions(record.trait) };
}

function carrierShare(facts) {
  if (facts.frequency === undefined) return {};
  const af = facts.frequency;
  const carriers = 1 - (1 - af) ** 2;
  const likeYou = facts.copies === 2 ? af ** 2 : facts.copies === 1 ? 2 * af * (1 - af) : undefined;
  return { carriers, likeYou };
}

function peopleShare(value) {
  if (value >= 0.095) return `${percent(value)} of people`;
  return `1 in ${number.format(Math.round(1 / value))} people`;
}

const PSEUDOAUTOSOMAL = { GRCh37: [[60001, 2699520], [154931044, 155260560]], GRCh38: [[10001, 2781479], [155701383, 156030895]] };

function xCopyCheck() {
  const chromosomes = status?.chromosomes || {};
  const auto = Object.entries(chromosomes).filter(([key]) => /^\d+$/.test(key))
    .reduce((sum, [, item]) => ({ het: sum.het + item.heterozygous, two: sum.two + item.two_letter }), { het: 0, two: 0 });
  const x = chromosomes.X;
  if (!x?.two_letter || !auto.two) return undefined;
  const xRate = x.heterozygous / x.two_letter, autoRate = auto.het / auto.two;
  return { singleCopy: xRate < autoRate / 10, xRate, autoRate };
}

// A mixed (two different letters) reading on X outside the pseudoautosomal regions is impossible with one X copy.
function impossibleXCall(record, facts) {
  if (facts.chromosome !== "X" || facts.copies !== 1) return undefined;
  const regions = PSEUDOAUTOSOMAL[record.build] || PSEUDOAUTOSOMAL.GRCh37;
  if (regions.some(([start, end]) => record.pos >= start && record.pos <= end)) return undefined;
  const check = xCopyCheck();
  return check?.singleCopy ? check : undefined;
}

function trustRatings(record, facts) {
  const sexChromosome = ["X", "Y", "XY", "MT"].includes(facts.chromosome);
  let reading;
  if (facts.band === "common" || facts.band === "uncommon") {
    reading = ["High", "ok", "Consumer DNA chips agree with lab sequencing more than 99% of the time for variants this common."];
  } else if (facts.band === "rare") {
    reading = ["Moderate", "warn", "Chip accuracy drops for rarer variants. A clinical test should confirm this before you rely on it."];
  } else {
    reading = ["Low", "bad", "For very rare variants, most consumer-chip calls are false. In a large UK Biobank study (Weedon et al., BMJ 2021), only about 1 in 6 such calls was confirmed by sequencing."];
  }
  if (sexChromosome) {
    reading[2] += " This is on the X chromosome, where your file doesn't show copy number reliably.";
    if (reading[0] === "High") reading = ["Moderate", "warn", reading[2]];
  }
  const xError = impossibleXCall(record, facts);
  if (xError) {
    reading = ["Likely chip error", "bad", `Automatic check: your X chromosome reads as one copy (only ${percent(xError.xRate)} of your X readings are mixed, against ${percent(xError.autoRate)} on other chromosomes). With one copy, a mixed reading like this one can't be real, so the chip most likely misread this spot.`];
  }
  const lactaseNote = record.lactase ? " ClinVar has no formal review for this marker, but its link to adult milk digestion is one of the best-established findings in human genetics." : "";
  const evidenceWord = record.lactase ? "Well established" : ["Very weak", "Weak", "Solid", "Strong", "Very strong"][facts.stars] || "Very weak";
  const evidence = [evidenceWord, record.lactase || facts.stars >= 2 ? "ok" : facts.stars === 1 ? "warn" : "bad",
    `${facts.reviewLabel} (ClinVar ${facts.stars} of 4 stars). Solid or better means several labs or experts checked what this variant does.${lactaseNote}`];
  let verdict;
  if (xError) verdict = undefined;
  else if (reading[0] === "High" && evidence[1] === "ok") verdict = ["✓ Trustworthy", "ok", "The chip read it correctly and its meaning is well checked."];
  else if (reading[0] === "High") verdict = ["Indication only", "warn", "The chip read it correctly, but what it does is not well checked."];
  else if (evidence[1] === "ok") verdict = ["Needs a lab test", "warn", "What it does is well checked, but the chip often misreads variants like this one."];
  else verdict = ["Not trustworthy", "bad", "Both the chip reading and the meaning are uncertain."];
  let agreement;
  if (facts.votes.length) {
    const total = facts.votes.reduce((sum, [, count]) => sum + count, 0);
    const [topLabel, topCount] = [...facts.votes].sort((a, b) => b[1] - a[1])[0];
    agreement = [`${Math.round((100 * topCount) / total)}%`, "bad",
      `${topCount} of ${total} labs say "${topLabel}". Full split: ${facts.votes.map(([label, count]) => `${label} ${count}`).join(", ")}.`];
  } else if (facts.stars >= 2) {
    agreement = ["100%", "ok", facts.submissions > 1 ? `All ${facts.submissions} submissions agree on the classification.`
      : "One authoritative submission (such as a guideline or expert panel), with no disagreement."];
  } else {
    agreement = ["1 lab", "warn", facts.submissions > 1 ? `${facts.submissions} submissions, without stated criteria from several labs.` : "Only one submission, so there's no second opinion."];
  }
  return { reading, evidence, agreement, verdict };
}

function addFileRecheck(parent, record) {
  if (!record.build || (!record.rsid && !record.observation.marker)) return;
  const feedback = el("p");
  feedback.setAttribute("role", "status");
  const button = el("button", "Recheck original file", "secondary");
  button.type = "button";
  button.addEventListener("click", async () => {
    button.disabled = true;
    feedback.textContent = "Reading this marker from your original file locally…";
    try {
      const { id, accession, version, build } = record;
      const reply = await request("/api/recheck-record", { id, accession, version, build });
      const messages = {
        agrees: "The original file passed its integrity check. Re-reading this marker reproduced the imported call. Clinical confirmation is still a separate test.",
        no_call: "The original file passed its integrity check. This marker was absent.",
        conflicting: "The original file has conflicting rows for this marker.",
        differs: "The original file and the stored call differ. Review the import before relying on this result.",
        integrity_failed: "The stored file failed its integrity check. Re-import a trusted copy before relying on any result.",
        reference_changed: "The reference changed since this card was opened. Refresh the dashboard and try again.",
        unavailable: "This file check is unavailable.",
      };
      feedback.textContent = messages[reply.status] || messages.unavailable;
      if (reply.genotype && reply.status === "agrees") {
        feedback.textContent += ` Original call: ${reply.genotype}.`;
        if (record.observation.observed_genotype && reply.genotype !== record.observation.observed_genotype) {
          feedback.textContent += " Refresh this card to see the current import.";
        }
      }
    } catch (error) {
      feedback.textContent = error.message || "The local file check failed.";
    } finally {
      button.disabled = false;
    }
  });
  const row = el("div", undefined, "actions wrap");
  row.append(button, feedback);
  parent.append(row);
}

function renderRecord(parent, record, { plain = false } = {}) {
  const box = el("details", undefined, "details");
  const conditions = namedConditions(record.trait);
  let technical = box;
  if (plain) {
    const insight = plainInsight(record);
    const facts = variantFacts(record);
    const trust = record.source === "ClinVar" ? trustRatings(record, facts) : undefined;
    const gene = record.gene.split(/[,;|]/)[0]?.trim();
    const categoryLabel = { pathogenic: "Disease-causing", risk: "Risk factor", drug_response: "Medicine response", lactase: "Milk digestion", research: "Association", conflicting: "Labs disagree", other: "Other" }[record.category];
    const label = harmlessOnly(record) ? "Harmless" : categoryLabel;
    const summary = el("summary", undefined, "insight-summary");
    const heading = el("span", undefined, "insight-title");
    const title = el("strong", gene || "Variant");
    if (label) title.append(" ", el("span", label.toLowerCase().replace(/^\w/, (c) => c.toUpperCase()), "kind"));
    heading.append(title, el("small", facts.conditions.slice(0, 2).join(", ") || insight.statusText));
    summary.append(heading);
    const observed = record.observation.status;
    const inYourDna = (observed === "matched" && record.observation.effect_detected === true) || (record.lactase && observed === "matched");
    const absence = inYourDna ? undefined
      : observed === "matched" ? ["You don't carry it", "Your chip tested this spot and you have the usual letters, not this variant."]
      : observed === "unmeasured" ? ["Not tested in your DNA", "Your chip never tested this spot, so your file says nothing about it either way."]
      : ["No usable reading", "Your file has no reading the app can use at this spot."];
    const badges = el("span", undefined, "badges");
    if (absence) badges.append(el("span", absence[0], "badge muted"));
    else if (trust) {
      if (trust.verdict) {
        const verdict = el("span", trust.verdict[0], `badge verdict ${trust.verdict[1]}`);
        verdict.title = trust.verdict[2];
        badges.append(verdict);
      }
      badges.append(el("span", trust.reading[0].includes("error") ? `⚠ ${trust.reading[0]}` : `Reading ${trust.reading[0].toLowerCase()}`, `badge ${trust.reading[1]}`));
    }
    if (trust) badges.append(el("span", `Evidence ${trust.evidence[0].toLowerCase()}`, `badge ${absence ? "muted" : trust.evidence[1]}`));
    if (inYourDna && !record.lactase) {
      const { carriers } = carrierShare(facts);
      const known = carriers > 0;
      const band = `${facts.band[0].toUpperCase()}${facts.band.slice(1)}`;
      const common = el("span", known ? `${band} · ${peopleShare(carriers)} carry it` : "Rarity unknown", "badge common");
      common.title = known ? `Share of people who carry this DNA letter (at least one copy), from the ${facts.cohort} population study. Carrying it is not the same as having the condition.`
        : "ClinVar lists no population frequency for this variant.";
      badges.append(common);
    }
    if (badges.childNodes.length) summary.append(badges);
    box.append(summary);
    if (absence) {
      const banner = el("p", undefined, "absence-banner");
      banner.append(el("strong", `Not in your DNA results. `), absence[1] + " This card describes a public record only.");
      box.append(banner);
    }

    const what = el("section", undefined, "card-section");
    what.append(el("h3", "What it is"));
    const geneNames = Object.entries(record.gene_names || {});
    keyValues(what, {
      Gene: geneNames.length ? geneNames.map(([symbol, [name]]) => `${symbol}: ${name}`).join("; ") : record.gene,
      "The change": record.lactase
        ? "Sits inside the neighbouring MCM6 gene, in a stretch that works as the on/off switch for the LCT gene, which makes lactase (the enzyme that digests milk sugar)."
        : facts.consequences.map((term) => consequenceText[term] || term.replaceAll("_", " ")).join(" ") || undefined,
      "Linked conditions": facts.conditions.join("; ") || "No specific condition listed",
      "ClinVar says": record.classification.replaceAll("_", " ").replaceAll("|", " / "),
    });
    const note = record.gene.split(/[,;|]/).map((symbol) => geneNotes[symbol.trim()]).find(Boolean);
    if (note) what.append(el("p", note));
    box.append(what);

    const yours = el("section", undefined, "card-section");
    yours.append(el("h3", "Your result"));
    let copyText = facts.copies === 2 ? `Two copies of the variant letter ${record.observation.effect_allele} (${record.observation.forward_genotype}), one from each parent.`
      : facts.copies === 1 ? `One copy of the variant letter ${record.observation.effect_allele} (${record.observation.forward_genotype}). Your other copy has the usual letter.`
      : insight.file;
    const lactaseText = [
      `No copy of the "milk-tolerant" letter ${record.observation.effect_allele} (${record.observation.forward_genotype}). People with this result usually make less lactase after childhood, so lactose intolerance as an adult is likely.`,
      `One copy of the "milk-tolerant" letter ${record.observation.effect_allele} (${record.observation.forward_genotype}). One copy is usually enough to keep digesting milk as an adult.`,
      `Two copies of the "milk-tolerant" letter ${record.observation.effect_allele} (${record.observation.forward_genotype}). You most likely keep digesting milk as an adult.`,
    ];
    if (record.lactase) copyText = lactaseText[facts.copies ?? 0] || copyText;
    const onX = facts.chromosome === "X";
    const xError = impossibleXCall(record, facts);
    const xNote = xError
      ? ` Automatic check: this can't be right. Your X chromosome reads as one copy, and one copy can hold only one letter, not a mix (${record.observation.forward_genotype}). The chip most likely misread this spot, so treat this variant as not found.`
      : onX && facts.copies === 1
      ? ` This is on the X chromosome. A mixed reading (${record.observation.forward_genotype}) only makes sense with two X copies. If your other X calls look single-copy (see Overview → Data checks), this reading is more likely a chip error.`
      : onX ? " This is on the X chromosome. If you have one X, the file's two letters stand for a single copy." : "";
    const { carriers, likeYou } = carrierShare(facts);
    keyValues(yours, {
      "Your file shows": (xError ? `A mixed reading (${record.observation.forward_genotype}): one variant letter ${record.observation.effect_allele} and one usual letter.` : copyText) + xNote,
      "How common": facts.frequency === undefined ? "No population frequency in ClinVar. Usually this means the variant is rare."
        : `${percent(facts.frequency)} of DNA copies in the ${facts.cohort} population study have this letter (${facts.band}). About ${percent(carriers)} of people carry at least one copy`
          + (likeYou === undefined ? "." : `, and about ${percent(likeYou)} have ${facts.copies === 2 ? "two copies" : "one copy"}, like you.`)
          + (facts.frequency >= 0.5 ? " So this is the usual version of this spot, not a rare change." : "")
          + (record.category === "pathogenic"
            ? " This counts who carries the DNA letter. For a disease-causing variant this rare, the key question is whether the chip read it correctly: see \"How much to trust it\" below."
            : " This counts who carries the DNA letter, not who has the condition: carrying it usually just shifts the odds a little, or does nothing at all."),
    });
    box.append(yours);

    if (trust) {
      const trustBox = el("section", undefined, "card-section");
      trustBox.append(el("h3", absence ? "How solid the public record is" : "How much to trust it"));
      const grid = el("div", undefined, "trust-grid");
      if (trust.verdict && !absence) {
        const overall = el("p", undefined, `verdict-line ${trust.verdict[1]}`);
        overall.append(el("strong", `Overall: ${trust.verdict[0].replace("✓ ", "")}. `), trust.verdict[2]);
        trustBox.append(overall);
      }
      const cells = [["Is the reading right?", trust.reading], ["How strong is the evidence?", trust.evidence], ["Do labs agree?", trust.agreement]];
      for (const [label, [value, tone, detail]] of absence ? cells.slice(1) : cells) {
        const cell = el("div", undefined, `trust ${tone}`);
        cell.append(el("span", label), el("strong", value), el("small", detail));
        grid.append(cell);
      }
      trustBox.append(grid);
      box.append(trustBox);
    }

    let meaning = insight.meaning;
    if (record.category === "risk" && facts.frequency >= 0.05) {
      meaning += ` It is carried by about ${percent(carriers)} of people, so on its own it says very little about your personal risk.`;
    }
    if (record.category === "pathogenic" && xError) {
      meaning = "If this reading were real, it would mean a change known to cause this condition. But the automatic check above shows the reading is almost certainly a chip error.";
    } else if (record.category === "pathogenic") {
      meaning += " Some conditions need two copies (recessive) and others need only one (dominant). ClinVar's summary doesn't say which applies here.";
    }
    let guidance = insight.guidance;
    if (xError) guidance = "Nothing urgent. If you want certainty, a standard blood or lab test for this gene settles it" + (gene === "G6PD" ? ": ask your doctor for a G6PD enzyme test (\"dosaggio G6PD\")." : ".");
    if (record.lactase) {
      meaning = "This spot next to the LCT gene, the gene for lactase (the enzyme that digests milk sugar), is the main reason some adults can digest milk and others can't. In people of non-European ancestry, other nearby variants can also keep lactase working.";
      guidance = facts.copies ? "Nothing to do." : "Not dangerous. If milk gives you bloating or stomach aches, lactose-free milk, yogurt and hard cheese are usually fine. A doctor can confirm lactose intolerance with a simple breath test.";
    }
    const next = el("section", undefined, "card-section");
    next.append(el("h3", "What it means for you"));
    keyValues(next, { Meaning: meaning, "What to do": guidance,
      "Look it up": `${record.accession} on the ClinVar website (or search ${record.rsid}).` });
    box.append(next);
    if (gene || record.rsid) box.append(webExplainBox(gene, record.rsid, facts.conditions[0] || ""));

    technical = el("details", undefined, "technical-details");
    technical.append(el("summary", "Technical details and source fields"));
    box.append(technical);
  } else {
    box.append(el("summary", [record.gene, record.rsid, conditions[0], record.source].filter(Boolean).join(" · ")));
  }
  const observation = record.observation;
  const isClinVar = record.source === "ClinVar";
  addFileRecheck(plain ? box : technical, record);
  keyValues(technical, {
    "Source record": record.accession, "Database release": `${record.version} · ${record.release}`,
    "Gene": record.gene, "Conditions listed by the source": conditions.join(" · "),
    "Classification": record.classification.replaceAll("_", " "),
    "Clinical review status": record.source === "ClinVar" ? (record.record.review || "Unavailable").replaceAll("_", " ") : undefined,
    "Classification scope": record.verification?.scope,
    "Reference → alternate": record.ref && record.alts ? `${record.ref} → ${record.alts}` : "",
    "Exact variant notation": record.verification?.hgvs,
    "Submission IDs": record.verification?.submissions,
    "Reference position": record.build ? `${record.build} chr${record.chrom}:${record.pos}` : "",
    "Variant": record.rsid, "Consumer-file genotype": observation.observed_genotype,
    "Observed position": observation.observed_locus, "Assembly mapping": observation.assembly_mapping,
    "Forward-strand call": observation.forward_genotype, "Matching status": observation.status.replaceAll("_", " "),
    "Strand evidence": observation.forward_genotype && observation.strand_basis === "unknown"
      ? "Uniquely inferred from the reference alleles" : undefined,
    [isClinVar ? "ClinVar variant allele" : "Effect allele"]: observation.effect_allele || record.effect,
    [isClinVar ? "Variant allele in your file" : "Effect allele in your file"]: observation.effect_detected === undefined ? "Match unavailable" :
      (observation.effect_detected ? "Detected" : "Absent in this call"),
    "Limitations": record.warning,
  });
  const original = el("details");
  original.append(el("summary", "Source fields"),
    el("pre", JSON.stringify({ ...record.record, ...(record.study_context?.length ? { study_context: record.study_context } : {}) }, null, 2)));
  technical.append(original);
  parent.append(box);
}

function renderRecords(id, records, empty = "No records matched the current filters.") {
  erase(id);
  if (!records?.length) $(id).append(el("p", empty));
  for (const record of records || []) renderRecord($(id), record);
}

const ALL_TRUSTED = "all-trusted";
const ESTIMATED = "estimated";
const REPORT = "report";
let includeHarmless = false;
let hideMedicine = false;

function harmlessOnly(record) {
  const terms = record.classification.toLowerCase().replaceAll("_", " ").split(/[\/;|]/).map((term) => term.trim()).filter(Boolean);
  return terms.length > 0 && terms.every((term) => term === "benign" || term === "likely benign");
}

async function trustedForTopic(topic) {
  const items = [];
  for (let offset = 0; ; offset += 30) {
    const result = await request("/api/health-check", { offset, topic, followup: false, trusted: true, include_benign: includeHarmless });
    if (result.status !== "ready") return { status: result.status, items };
    items.push(...result.items);
    if (offset + result.page_size >= result.total) return { status: "ready", items, usable: result.usable_calls };
  }
}

async function renderAllTrusted(panel) {
  panel.replaceChildren(el("p", "Every topic in one place, showing only results you can rely on: the chip reading is reliable (the variant is in 1% of people or more and isn't on X or Y) and the evidence for what it does is Solid or better (every card here is marked ✓ Trustworthy). A variant listed under more than one topic appears in each.", "section-gap"));
  const makeToggle = (checked, text, apply) => {
    const toggle = el("label", undefined, "toggle");
    const box = el("input");
    box.type = "checkbox";
    box.checked = checked;
    box.addEventListener("change", () => task("Collecting trusted results from every topic…", async () => {
      apply(box.checked);
      await renderAllTrusted(panel);
    }));
    toggle.append(box, el("span", text));
    return toggle;
  };
  panel.append(
    makeToggle(includeHarmless, "Also show reliable harmless results (classified benign). These confirm that a spot in a known gene is fine.", (value) => { includeHarmless = value; }),
    makeToggle(hideMedicine, "Hide medicine responses. Leaves out the Medication research topic and every \"Medicine response\" card, so only health, traits and lifestyle results remain.", (value) => { hideMedicine = value; }));
  const overview = el("div", undefined, "topic-counts");
  panel.append(overview);
  const groups = [];
  for (const [topic, label] of Object.entries(topics)) {
    if (hideMedicine && topic === "medication") continue;
    $("progress").textContent = `Collecting trusted results: ${label}…`;
    const result = await trustedForTopic(topic);
    if (result.status !== "ready") {
      panel.append(el("p", "Import your DNA file and install ClinVar to see trusted results."));
      return;
    }
    groups.push([topic, label, hideMedicine ? result.items.filter((item) => item.category !== "drug_response") : result.items]);
  }
  for (const [topic, label, items] of groups) {
    const chip = el("a", undefined, `topic-count${items.length ? "" : " empty"}`);
    chip.href = `#trusted-${topic}`;
    chip.append(el("strong", number.format(items.length)), el("span", label));
    overview.append(chip);
    const section = el("section", undefined, "trusted-group");
    section.id = `trusted-${topic}`;
    section.append(el("h2", `${label} (${number.format(items.length)})`, "section-gap"), el("p", topicExplanations[topic]));
    if (!items.length) section.append(el("p", "No trusted results in this topic.", "empty-note"));
    const notable = items.filter((record) => !harmlessOnly(record));
    const harmless = items.filter(harmlessOnly);
    if (harmless.length && notable.length) section.append(el("h3", `Worth knowing (${notable.length})`, "group-label"));
    for (const record of notable) renderRecord(section, record, { plain: true });
    if (harmless.length) {
      section.append(el("h3", `Reliable and harmless (${harmless.length})`, "group-label ok"));
      for (const record of harmless) renderRecord(section, record, { plain: true });
    }
    panel.append(section);
  }
}

async function renderInsights() {
  const filter = $("insight-filter").value;
  const panel = $("insight-results");
  $("insight-filter").closest("label").hidden = [ALL_TRUSTED, ESTIMATED, REPORT, "population"].includes(activeTopic);
  if (activeTopic === ALL_TRUSTED) {
    await renderAllTrusted(panel);
    return;
  }
  if (activeTopic === REPORT) {
    await renderReport(panel);
    return;
  }
  if (activeTopic === ESTIMATED) {
    await renderEstimates(panel);
    return;
  }
  if (activeTopic === "population") {
    await renderPopulation(panel);
    return;
  }
  await renderClinvarTopic(panel, filter);
  if (filter === "mine" && healthOffset === 0) await renderGwas(panel, activeTopic);
}

const shareText = (value) => value < .005 ? "under 1%" : `${Math.round(value * 100)}%`;

function shareBars(rows) {
  const list = el("div", undefined, "share-bars");
  for (const row of rows) {
    const line = el("div", undefined, `share-row${row.share < .005 ? " faint" : ""}`);
    const track = el("span", undefined, "share-track");
    const fill = el("span", undefined, "share-fill");
    fill.style.setProperty("--share", `${Math.max(row.share * 100, .4)}%`);
    track.append(fill);
    line.append(el("span", row.name, "share-name"), track, el("span", shareText(row.share), "share-value"));
    list.append(line);
  }
  return list;
}

const likelyText = (value) => value >= .995 ? "over 99%" : `${Math.round(value * 100)}%`;

function estimateCard(item) {
  const card = el("article", undefined, `estimate ${item.sensitive ? "private" : item.level}`);
  const head = el("div", undefined, "estimate-head");
  head.append(el("h3", item.title));
  card.append(head);
  const result = item.sensitive ? el("details", undefined, "estimate-hidden") : card;
  if (item.sensitive) {
    head.append(el("span", "Hidden until you open it", "badge muted"));
    card.append(el("p", item.what), el("p", "Some people prefer not to know this result. Relatives may share it."), result);
    result.append(el("summary", "Show my result"));
  }
  const verdict = el("p", undefined, "estimate-verdict");
  verdict.append(el("strong", item.verdict), el("span", `${likelyText(item.probability)} likely`, `badge ${{ act: "bad", note: "warn", ok: "ok" }[item.level]}`));
  const track = el("span", undefined, "share-track");
  const fill = el("span", undefined, "share-fill");
  fill.style.setProperty("--share", `${item.probability * 100}%`);
  track.append(fill);
  result.append(verdict, track);
  keyValues(result, {
    "What it is": item.sensitive ? undefined : item.what,
    "What it means": item.means,
    "What to do": item.todo,
    "How sure": `This answer was right for ${item.tested_right} of ${item.tested} reference people in the test. It uses ${item.markers} markers around the gene. In the reference group, ${shareText(item.share)} of people have this type.`,
  });
  return card;
}

function reportCard(item) {
  const card = el("article", undefined, `estimate ${item.sensitive ? "private" : item.level}`);
  card.id = `report-${item.id}`;
  const head = el("div", undefined, "estimate-head");
  head.append(el("h3", item.title));
  card.append(head);
  const result = item.sensitive ? el("details", undefined, "estimate-hidden") : card;
  const tag = el("span", item.tag, `badge ${{ act: "bad", note: "warn", ok: "ok" }[item.level]}`);
  if (item.sensitive) {
    head.append(el("span", "Hidden until you open it", "badge muted"));
    card.append(el("p", item.what), el("p", "Some people prefer not to know this result. Relatives may share it."), result);
    result.append(el("summary", "Show my result"), tag);
  } else head.append(tag);
  keyValues(result, {
    "What it is": item.sensitive ? undefined : item.what,
    "What your genes say": item.genes || `Estimated from nearby markers, ${likelyText(item.probability)} likely.`,
    "What it means": item.means,
    "What to do": item.todo,
  });
  return card;
}

const REPORT_PROBLEMS = {
  empty: "Import your DNA file from Overview first.",
  few: "This file has too few of the letters the report needs.",
  strand: "This file seems to use the other DNA strand, so a report could be wrong. No report is shown.",
};

async function renderReport(panel) {
  const result = await request("/api/report", { language: dnaLanguage.current });
  panel.replaceChildren(el("h2", "Your DNA in plain words", "section-gap"));
  if (result.status !== "ready") {
    panel.append(el("p", REPORT_PROBLEMS[result.status], "empty-note"));
    return;
  }
  const caveat = el("p", undefined, "absence-banner");
  caveat.append(el("strong", "Not a diagnosis."), " ", "Consumer chips make mistakes, and genes are only part of the picture. Confirm anything important with a clinical test.");
  panel.append(caveat);
  const items = new Map(result.sections.flatMap((section) => section.items).map((item) => [item.id, item]));
  if (result.first.length) {
    const box = el("section", undefined, "report-first");
    box.append(el("h3", "Look at these first"));
    const list = el("ul");
    for (const id of result.first) {
      const row = el("li"), link = el("a", items.get(id).title);
      link.href = `#report-${id}`;
      row.append(link, " ", el("span", items.get(id).tag));
      list.append(row);
    }
    box.append(list);
    panel.append(box);
  }
  for (const section of result.sections) {
    panel.append(el("h3", section.title, "report-section"));
    // Estimates that found nothing are folded away, so they don't bury the rest
    const quiet = section.items.filter((item) => item.probability && item.level === "ok" && !item.sensitive);
    for (const item of section.items) if (!quiet.includes(item)) panel.append(reportCard(item));
    if (quiet.length) {
      const fold = el("details", undefined, "report-quiet");
      fold.append(el("summary", `More estimates, nothing to act on (${quiet.length})`));
      for (const item of quiet) fold.append(reportCard(item));
      panel.append(fold);
    }
  }
  if (!result.ancestry) panel.append(el("p", "Your ancestry couldn't be estimated, so topics that depend on it are left out.", "empty-note"));
  if (result.estimates !== "ready") panel.append(el("p", "Results that need an estimate, such as Alzheimer's (APOE), appear once the estimates for this file are calculated.", "empty-note"));
}

async function renderEstimates(panel) {
  const result = await request("/api/estimates", {});
  panel.replaceChildren(el("h2", "Estimated from nearby markers", "section-gap"));
  if (result.status !== "ready") {
    panel.append(el("p", result.status === "empty" ? "Import your DNA file from Overview first." : "No estimates have been calculated for this file yet.", "empty-note"));
    return;
  }
  panel.append(el("p", "Your chip didn't read these DNA letters. They are worked out from the letters around them, because neighbouring DNA is usually inherited together. Only answers that are at least 50% likely are shown."));
  const caveat = el("p", undefined, "absence-banner");
  caveat.append(el("strong", "Estimates, not measurements. "), "The percentage says how likely it is that you have this type, not how likely you are to get a disease. Confirm anything important with a clinical test.");
  panel.append(caveat);
  // A hidden result must not give itself away by the group it is in, so it gets its own place at the top.
  const groups = [
    [null, result.items.filter((item) => item.sensitive)],
    ["Worth knowing", result.items.filter((item) => !item.sensitive && item.level !== "ok")],
    ["Probably nothing to worry about", result.items.filter((item) => !item.sensitive && item.level === "ok")],
  ];
  for (const [label, items] of groups) {
    if (!items.length) continue;
    if (label) panel.append(el("h3", `${label} (${items.length})`, `group-label${label === "Worth knowing" ? "" : " ok"}`));
    for (const item of items) panel.append(estimateCard(item));
  }
  if (result.unsure.length) {
    const left = el("p", undefined, "empty-note");
    left.append(el("span", "Left out because no answer reached 50%:"));
    for (const title of result.unsure) left.append(" ", el("span", title, "badge muted"));
    panel.append(left);
  }
}

async function renderPopulation(panel) {
  panel.replaceChildren(el("p", topicExplanations.population, "section-gap"));
  const result = await request("/api/population", {});
  if (result.status !== "ready") {
    panel.append(el("p", "Import your DNA file from Overview first.", "empty-note"));
    return;
  }

  const ancestry = el("section", undefined, "population-block");
  ancestry.append(el("h2", "Ancestry estimate"));
  const a = result.ancestry;
  if (!a) {
    ancestry.append(el("p", "The reference data for this estimate (1000 Genomes Project) is still being prepared on the server. Come back to this tab once it's ready.", "empty-note"));
  } else if (!a.regions.length) {
    ancestry.append(el("p", "Too few of your markers overlap the reference data to make an estimate.", "empty-note"));
  } else {
    ancestry.append(el("p", `Your DNA compared with ${number.format(a.markers_used)} markers whose letters differ most between world regions. Each share is how much of your DNA fits each region's reference group best.`));
    ancestry.append(shareBars(a.regions));
    if (a.europe) {
      ancestry.append(el("h3", "Within Europe"));
      ancestry.append(el("p", `The European share split across the five European reference groups, using ${number.format(a.europe.markers_used)} markers chosen to tell them apart. The single group your DNA fits best is ${a.europe.closest}.`));
      ancestry.append(shareBars(a.europe.groups));
    }
    const limits = el("details", undefined, "technical-details");
    const check = a.validation;
    limits.append(el("summary", "How reliable is this?"));
    if (check) limits.append(el("p", `Tested on ${check.people} reference people who were left out when building the reference: the top region was right for ${check.top_region_correct} of ${check.people}, and their true region got a median share of ${Math.round(check.median_share_of_true_region * 100)}%. Within Europe, the closest group was right for ${check.europe_closest_correct} of ${check.europe_people} Europeans.`));
    limits.append(
      el("p", "Region-level shares (Europe, Africa, East Asia, South Asia, the Americas) are dependable to within a few percent. The split within Europe is much rougher: neighbouring groups share most of their DNA, so read it as \"which direction\" rather than exact figures. Shares under about 2% are often noise."),
      el("p", "The reference groups are the 1000 Genomes Project samples: Tuscany (Italy), Spain, Britain, Finland and northwestern-European Americans in Utah for Europe, and comparable groups for the other regions. There's no reference group for the Middle East, North Africa or the Balkans, so DNA from there gets spread across the nearest groups, usually southern Europe and South Asia. Testing companies often use many more reference groups, so their numbers will differ."));
    ancestry.append(limits);
  }
  panel.append(ancestry);

  const father = el("section", undefined, "population-block");
  father.append(el("h2", "Father's line (Y chromosome)"));
  const y = result.y;
  if (!y || !y.haplogroup) {
    father.append(el("p", y && y.tested ? "Your Y markers don't point clearly to one branch of the tree." : "Your file has no usable Y chromosome markers. People with two X chromosomes have no Y, so there's no father's line to read.", "empty-note"));
  } else {
    const head = el("div", undefined, "haplogroup");
    head.append(el("strong", y.haplogroup), el("span", `part of haplogroup ${y.broad}`));
    father.append(head);
    father.append(el("p", "Your Y chromosome passes from father to son almost unchanged, so it traces one single line: your father, his father, and so on back thousands of years. Each branch of the tree is defined by DNA letters that changed once in one man and were inherited by all his male-line descendants."));
    if (y.description) father.append(el("p", y.description));
    const path = el("ol", undefined, "hg-path");
    for (const node of y.path) path.append(el("li", node));
    father.append(el("h3", "Branches along your line"), path);
    keyValues(father, {
      Evidence: `${number.format(y.derived_on_path)} of your Y markers confirm this path and ${number.format(y.against_on_path)} contradict it (out of ${number.format(y.tested)} Y markers the chip read).`,
      "Defining markers": y.terminal_markers.join(", "),
      Limits: "A consumer chip reads only a few thousand Y markers, so this is as deep as it can go. A dedicated Y-DNA test (such as Big Y or a full genome) can split this branch further.",
      Reference: y.reference,
    });
  }
  panel.append(father);

  const mother = el("section", undefined, "population-block");
  mother.append(el("h2", "Mother's line (mitochondrial DNA)"));
  mother.append(el("p", result.mt.markers
    ? "Mitochondrial markers are present but the mother's-line analysis isn't installed yet."
    : "Not possible with this file. The mother's line is read from mitochondrial DNA, and your file contains no mitochondrial markers at all (some companies leave them out of the download). A test that includes mtDNA, or a full genome, would be needed.", "empty-note"));
  panel.append(mother);
}

async function renderGwas(panel, topic, offset = 0, container = null) {
  let list = container;
  if (!list) {
    const section = el("section", undefined, "population-block");
    section.append(el("h2", "Published research studies"));
    section.append(el("p", "Results from the GWAS Catalog: large studies that compared the DNA of thousands of people to find letters that are slightly more common in people with a trait. Only results at the standard bar for genome-wide studies (p below 5 × 10⁻⁸) are kept, and only letters you actually have are shown."));
    const caveat = el("p", undefined, "absence-banner");
    caveat.append(el("strong", "Small effects. "), "Each letter here shifts the average by a tiny amount across a big group. Most traits depend on thousands of letters plus lifestyle, so one result doesn't say whether you have the trait.");
    section.append(caveat);
    list = el("div");
    section.append(list);
    panel.append(section);
  }
  const result = await request("/api/gwas", { topic, offset });
  if (result.status === "missing") {
    list.append(el("p", "The GWAS Catalog isn't installed on the server.", "empty-note"));
    return;
  }
  if (!result.items.length && !offset) {
    list.append(el("p", "None of your letters match a significant study result in this topic.", "empty-note"));
    return;
  }
  for (const item of result.items) {
    const box = el("details", undefined, "details");
    const summary = el("summary", undefined, "insight-summary");
    const heading = el("span", undefined, "insight-title");
    const title = el("strong", item.trait);
    heading.append(title, el("small", [item.gene?.split(/[,;-]/)[0]?.trim(), item.rsid].filter(Boolean).join(", ")));
    const badges = el("span", undefined, "badges");
    const strength = el("span", `Evidence ${item.strength[0].toLowerCase()}`, `badge ${item.strength[1]}`);
    strength.title = item.strength[2];
    badges.append(strength, el("span", item.copies === 2 ? "2 copies" : "1 copy", "badge common"));
    summary.append(heading, badges);
    box.append(summary);
    const body = el("section", undefined, "card-section");
    const frequency = item.frequency === null ? undefined
      : `${Math.round(item.frequency * 100)}% of DNA copies in the studied group had ${item.allele}${item.frequency > .5 ? ", so it's the more common letter there" : ""}.`;
    keyValues(body, {
      "Your file shows": `${item.copies === 2 ? "Two copies" : "One copy"} of ${item.allele} (${item.genotype}), the letter the study linked to this trait.`,
      "Size of the effect": item.effect,
      "How strong the evidence is": `${item.strength[2]} Best p-value ${item.pvalue}.`,
      "How common": frequency,
      "Studied group": item.sample || undefined,
      Gene: item.gene || "Between genes",
    });
    const link = item.pubmed ? el("a", `${item.author || "Study"}${item.year ? `, ${item.year}` : ""} on PubMed`) : null;
    if (link) {
      link.href = `https://pubmed.ncbi.nlm.nih.gov/${item.pubmed}/`;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      const cite = el("p");
      cite.append(link);
      body.append(cite);
    }
    box.append(body);
    list.append(box);
  }
  const old = list.querySelector(".gwas-more");
  if (old) old.remove();
  if (result.more) {
    const more = el("div", undefined, "actions gwas-more");
    const button = el("button", `Show more (${number.format(result.total - result.next_offset)} left)`, "secondary");
    button.addEventListener("click", () => task("Matching study results locally…", () => renderGwas(panel, topic, result.next_offset, list)));
    more.append(button);
    list.append(more);
  }
}

async function renderClinvarTopic(panel, filter) {
  panel.replaceChildren(el("p", topicExplanations[activeTopic], "section-gap"));
  const glossary = el("details", undefined, "technical-details");
  glossary.append(el("summary", "What do the codes mean?"),
    el("p", "A gene name such as RET identifies a stretch of DNA that makes one protein. An rs number identifies one spot in DNA, and letters such as C and T are the DNA letters at that spot. Each card rates trust three ways: whether the consumer chip read the letter correctly (based on how rare the variant is), how well checked its meaning is (Very weak, Weak, Solid, Strong, Very strong), and how many labs agree. The first badge sums it up: ✓ Trustworthy, Indication only, Needs a lab test or Not trustworthy."));
  panel.append(glossary);
  if (filter === "reference") {
    const { items } = await request("/api/evidence", { topic: activeTopic });
    panel.append(el("p", "These are public ClinVar records for this topic, listed whether or not they are in your DNA. Most are not. Cards marked \"Not in your DNA\" describe the record only. To see only what your file contains, choose \"My detected variants\"."));
    if (!items.length) panel.append(el("p", "No records for this topic in the installed references."));
    for (const record of items) renderRecord(panel, record, { plain: true });
    return;
  }
  const result = await request("/api/health-check", {
    offset: healthOffset, topic: activeTopic, followup: filter === "followup", trusted: filter === "trusted",
  });
  const messages = {
    needs_import: "Import your DNA file from Overview to compare your calls with ClinVar.",
    needs_user_import: "Import your own DNA file to see matches.",
    needs_assembly: "The app needs the genome version used by your DNA file. Check the file’s source information before choosing one.",
    needs_clinvar: "ClinVar must be installed for your file’s genome version.",
  };
  if (result.status !== "ready") {
    panel.append(el("p", messages[result.status] || "The comparison is unavailable."));
    return;
  }
  panel.append(el("p", `Checked ${number.format(result.usable_calls)} usable readings in your imported file against ClinVar.`));
  if (filter === "trusted") panel.append(el("p", "Trusted only: the variant is common enough (1% or more) for the chip reading to be reliable, sits outside the X and Y chromosomes, has at least 2 ClinVar review stars, and isn't classified purely as benign. Confirm anything you act on with a clinical test."));
  if (!result.total) {
    panel.append(el("p", filter === "followup" ? "No matches met the higher-review criteria for this topic." :
      filter === "trusted" ? "Nothing in this topic is both reliably read and well reviewed, apart from variants classified as benign." :
      "No detected matches for this topic in your file and the installed references."));
    panel.append(el("p", "Some DNA changes may be missing from the test or reference database."));
    return;
  }
  const sections = {
    lactase: "Milk digestion (lactase)",
    pathogenic: "Pathogenic or likely pathogenic in ClinVar",
    risk: "Reported links to health risk",
    drug_response: "Medicine response",
    conflicting: "Evidence disagrees",
    research: "Research associations",
    other: "Other reported classifications",
  };
  for (const [category, label] of Object.entries(sections)) {
    const records = result.items.filter((item) => item.category === category);
    if (!records.length) continue;
    panel.append(el("h2", `${label} (${number.format(result.totals[category])})`, "section-gap"));
    for (const record of records) renderRecord(panel, record, { plain: true });
  }
  if (result.total > result.page_size) {
    panel.append(el("p", `Showing records ${result.offset + 1}–${result.offset + result.items.length} of ${result.total}.`));
    const actions = el("div", undefined, "actions");
    for (const [label, step, disabled] of [
      ["Previous", -result.page_size, result.offset === 0],
      ["Next", result.page_size, result.offset + result.page_size >= result.total],
    ]) {
      const button = el("button", label, "secondary");
      button.disabled = disabled;
      button.addEventListener("click", () => task("Comparing measured calls locally…", async () => {
        healthOffset += step;
        await renderInsights();
      }));
      actions.append(button);
    }
    panel.append(actions);
  }
}

async function variantPage() {
  const filters = Object.fromEntries(new FormData($("variant-form")));
  filters.chrom = filters.chrom.toUpperCase();
  filters.genotype = [...filters.genotype.toUpperCase()].sort().join("");
  const { items } = await request("/api/calls", { ...filters, offset: variantOffset });
  erase("variant-results");
  if (!items.length) $("variant-results").append(el("p", "No measured calls matched."));
  else {
    const wrap = el("div", undefined, "table-wrap");
    const table = el("table");
    const head = table.createTHead().insertRow();
    for (const item of ["Marker", "Chromosome", "Position", "Genotype", "Call quality"]) {
      const field = el("th", item);
      field.scope = "col";
      head.append(field);
    }
    const body = table.createTBody();
    for (const item of items) {
      const row = body.insertRow();
      for (const field of [item.marker, item.chrom, number.format(item.pos), item.call || "—", item.status.replaceAll("_", " ")]) row.insertCell().textContent = field;
      const link = el("button", item.marker, "secondary");
      link.addEventListener("click", async () => {
        $("evidence-form").reset();
        $("evidence-form").elements.rsid.value = item.marker;
        await navigate("evidence");
      });
      row.cells[0].replaceChildren(link);
    }
    wrap.append(table);
    $("variant-results").append(wrap);
  }
  $("prev").disabled = variantOffset === 0;
  $("next").disabled = items.length < 75;
}

function addQuestion(parent, text, callback) {
  const button = el("button", text, "secondary");
  button.translate = false;
  button.addEventListener("click", callback || (() => { $("question").value = text; $("question").focus(); }));
  parent.append(button);
}

function setSuggestions(items) {
  $("suggestions").replaceChildren();
  for (const question of items) addQuestion($("suggestions"), question);
}

function renderAnswer(question, answer) {
  erase("conversation");
  const asked = el("article", question, "message");
  asked.translate = false;
  $("conversation").append(asked);
  const reply = el("article", undefined, "response");
  reply.lang = answer.language;
  if (answer.evidence_version !== 1) {
    reply.append(el("p", "This answer was saved before the current evidence checks. Ask the question again to update it."));
    $("conversation").append(reply);
    setSuggestions(suggestions[$("language").value]);
    return;
  }
  reply.append(el("p", answer.summary));
  if (answer.synthetic) reply.append(el("p", "Synthetic data and invented evidence.", "notice"));
  if (answer.coverage) keyValues(reply, {
    "Valid markers": number.format(answer.coverage.statuses.valid || 0),
    "Unique loci": number.format(answer.coverage.unique_loci), Assembly: answer.coverage.build,
  });
  for (const record of answer.evidence) renderRecord(reply, record, { plain: true });
  $("conversation").append(reply);
  setSuggestions(answer.followups);
}

async function renderView() {
  if (view === "overview") return;
  if (view === "ask") {
    const { items } = await request("/api/history");
    erase("history");
    setSuggestions(suggestions[$("language").value]);
    for (const entry of items) addQuestion($("history"), entry.question, () => renderAnswer(entry.question, entry.result));
    if (items.length && !$("conversation").hasChildNodes()) renderAnswer(items[0].question, items[0].result);
  }
  if (view === "variants") await variantPage();
  if (view === "insights") {
    $("topics").replaceChildren();
    const report = el("button", "My report", activeTopic === REPORT ? "" : "secondary");
    report.setAttribute("aria-pressed", String(activeTopic === REPORT));
    report.addEventListener("click", () => task("Writing your report…", async () => {
      activeTopic = REPORT;
      healthOffset = 0;
      await renderView();
    }));
    $("topics").append(report);
    for (const [topic, label] of Object.entries(topics)) {
      const button = el("button", label, topic === activeTopic ? "" : "secondary");
      button.setAttribute("aria-pressed", String(topic === activeTopic));
      button.addEventListener("click", () => task("Retrieving local evidence…", async () => {
        activeTopic = topic;
        healthOffset = 0;
        await renderView();
      }));
      $("topics").append(button);
    }
    const allTrusted = el("button", "★ All trusted", activeTopic === ALL_TRUSTED ? "trusted-tab active" : "secondary trusted-tab");
    allTrusted.setAttribute("aria-pressed", String(activeTopic === ALL_TRUSTED));
    allTrusted.addEventListener("click", () => task("Collecting trusted results from every topic…", async () => {
      activeTopic = ALL_TRUSTED;
      healthOffset = 0;
      await renderView();
    }));
    const estimated = el("button", "Estimated", activeTopic === ESTIMATED ? "" : "secondary");
    estimated.setAttribute("aria-pressed", String(activeTopic === ESTIMATED));
    estimated.addEventListener("click", () => task("Loading estimates…", async () => {
      activeTopic = ESTIMATED;
      healthOffset = 0;
      await renderView();
    }));
    $("topics").append(estimated, allTrusted);
    await renderInsights();
  }
  if (view === "evidence") {
    const result = await request("/api/evidence", Object.fromEntries(new FormData($("evidence-form"))));
    renderRecords("evidence-results", result.items);
  }
  if (view === "research") {
    const result = await request("/api/research", {});
    renderRecords("research-results", result.items, result.previous ? "No verified changes were found." :
      "Install two reference snapshots to compare releases.");
  }
  if (view === "system") {
    const hardware = await request("/api/hardware");
    erase("system-info");
    const active = status.model.active || [];
    keyValues($("system-info"), {
      "Worker network": status.network, "CPU threads visible": status.cpus,
      "Host RAM": bytes(status.ram.MemTotal), "Available RAM": bytes(status.ram.MemAvailable),
      "Vault usage": bytes(status.vault_bytes), "Vault free space": bytes(status.vault_free),
      "Reference snapshots": Object.entries(status.references).map(([name, size]) => `${name} ${bytes(size)}`).join(", ") || "None",
      "Selected model": status.model.configured || "Deterministic mode",
      "Loaded models": active.map((item) => `${item.name} · ${bytes(item.size_vram)} VRAM`).join(", ") || "None",
      "Installed local models": status.model.models.map((item) => `${item.name} ${item.details.quantization_level || ""}`).join(", ") || "None visible",
      "Inference speed": status.model.tokens_per_second ? `${status.model.tokens_per_second} tokens/s` : "Awaiting inference",
      "Last prompt context": status.model.prompt_tokens ? `${status.model.prompt_tokens} of ${status.model.context_limit} tokens` : "Awaiting inference",
      "Offline ClamAV": status.clamav ? "Enabled" : "Disabled",
    });
    for (const gpu of hardware.gpus) keyValues($("system-info"), {
      GPU: gpu.name, "Compute capability": gpu.compute_cap, Driver: gpu.driver,
      VRAM: `${gpu.used_mib} / ${gpu.vram_mib} MiB`, Utilization: `${gpu.utilization}%`,
    });
    if (!hardware.gpus.length) $("system-info").append(el("p", "NVIDIA metrics are unavailable on the gateway host."));
  }
}

function renderProfiles() {
  const select = $("profile");
  const known = status.profiles || [];
  select.replaceChildren(...known.map(({ id, label }) => new Option(label, id)));
  select.value = status.profile;
  $("profile-pick").hidden = known.length < 2;
  document.title = status.profile === "main" ? "Personal DNA Intelligence" : `${known.find(({ id }) => id === status.profile)?.label} · Personal DNA Intelligence`;
}

async function refresh() {
  try {
    status = await request("/api/status");
  } catch (error) {
    if (profile === "main") throw error;
    profile = "main";
    try { localStorage.setItem("dna-profile", profile); } catch { /* not remembered */ }
    status = await request("/api/status");
  }
  renderProfiles();
  renderOverview();
  await renderView();
}

// Phones: a bottom tab bar within thumb reach instead of a sideways-scrolling strip at the top.
const MOBILE_TABS = [["overview", "Overview"], ["ask", "Ask"], ["insights", "Insights"], ["variants", "Variants"]];
const MORE_VIEWS = ["evidence", "research", "system"];

function closeMore() {
  const sheet = $("more-sheet");
  if (!sheet || sheet.hidden) return;
  sheet.hidden = true;
  $("more-button").setAttribute("aria-expanded", "false");
}

function buildMobileBar() {
  const bar = el("nav", undefined, "mobile-bar");
  bar.setAttribute("aria-label", "Sections");
  for (const [key, label] of MOBILE_TABS) {
    const button = el("button", label);
    button.type = "button";
    button.dataset.view = key;
    if (key === view) button.setAttribute("aria-current", "page");
    button.addEventListener("click", () => navigate(key));
    bar.append(button);
  }
  const more = el("button", "More");
  more.type = "button";
  more.id = "more-button";
  more.setAttribute("aria-expanded", "false");
  more.setAttribute("aria-controls", "more-sheet");
  bar.append(more);

  const sheet = el("nav");
  sheet.id = "more-sheet";
  sheet.setAttribute("aria-label", "More sections");
  sheet.hidden = true;
  for (const key of MORE_VIEWS) {
    const button = el("button", views[key][0]);
    button.type = "button";
    button.dataset.view = key;
    button.addEventListener("click", () => navigate(key));
    sheet.append(button);
  }
  const passkeys = el("a", "Passkeys");
  passkeys.href = "/login";
  const lock = el("button", "Lock");
  lock.type = "button";
  lock.className = "sheet-lock";
  lock.addEventListener("click", lockNow);
  sheet.append(el("hr"), passkeys, lock);

  more.addEventListener("click", (event) => {
    event.stopPropagation();
    const open = sheet.hidden;
    sheet.hidden = !open;
    more.setAttribute("aria-expanded", String(open));
  });
  document.addEventListener("click", (event) => { if (!sheet.contains(event.target)) closeMore(); });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeMore(); });
  document.body.append(sheet, bar);
}

async function navigate(name) {
  if (working) return;
  view = name;
  for (const key of Object.keys(views)) $(key).hidden = key !== name;
  for (const button of document.querySelectorAll("nav button")) {
    if (button.dataset.view === name) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  }
  closeMore();
  $("more-button")?.classList.toggle("current", MORE_VIEWS.includes(name));
  [$("page-title").textContent, $("page-subtitle").textContent] = views[name];
  $("page-title").focus();
  await task("Loading local data…", renderView);
}

for (const button of document.querySelectorAll("nav button")) button.addEventListener("click", () => navigate(button.dataset.view));
async function lockNow() {
  await fetch("/auth/logout", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}", credentials: "same-origin" });
  location.assign("/login");
}
$("lock").addEventListener("click", lockNow);
buildMobileBar();
function followLanguage() {
  const { current } = dnaLanguage;
  $("language").value = current;
  setSuggestions(suggestions[current]);
  for (const select of document.querySelectorAll(".web-explain select")) select.value = current === "de" ? "de" : "it";
  if (view === "insights" && activeTopic === REPORT) task("Writing your report…", () => renderReport($("insight-results")));
}
document.addEventListener("dna-language", followLanguage);
followLanguage();
$("refresh").addEventListener("click", () => task("Refreshing system status…", refresh));
$("profile").addEventListener("change", () => {
  const chosen = $("profile").value;
  if (working) { $("profile").value = profile; return; }
  profile = chosen;
  try { localStorage.setItem("dna-profile", profile); } catch { /* not remembered */ }
  healthOffset = 0; variantOffset = 0;
  erase("conversation"); erase("history");
  task("Switching profile…", refresh);
});
$("insight-filter").addEventListener("change", () => task("Filtering local results…", async () => {
  healthOffset = 0;
  await renderInsights();
}));
$("import-form").addEventListener("submit", (event) => {
  event.preventDefault();
  task("Validating and importing the local file…", async () => {
    const [file] = $("file").files;
    if (!file) return;
    if (status.report && !confirm(dnaLanguage.text("Replace the current DNA dataset and clear its conversation history?"))) return;
    await request("/api/import", file, {
      "Content-Type": "application/octet-stream", "X-File-Extension": file.name.match(/\.[^.]+$/)?.[0] || "",
      "X-Genome-Build": $("build").value, "X-Genotype-Strand": $("strand").value,
      "X-Replace-Dataset": status.report ? "yes" : "no",
    });
    $("import-form").reset();
    erase("conversation");
    await refresh();
  });
});
$("load-demo").addEventListener("click", () => task("Loading synthetic data…", async () => {
  await request("/api/demo", {});
  erase("conversation");
  await refresh();
}));
$("delete").addEventListener("click", () => {
  if (!confirm(dnaLanguage.text("Permanently delete the imported dataset and conversation history from this vault?"))) return;
  task("Deleting local data…", async () => {
    await request("/api/delete", { confirm: "DELETE" });
    erase("conversation");
    erase("history");
    await refresh();
  });
});
$("question-form").addEventListener("submit", (event) => {
  event.preventDefault();
  task("Retrieving and verifying local evidence…", async () => {
    const question = $("question").value.trim();
    const reply = await request("/api/ask", { question, language: $("language").value });
    $("question").value = "";
    await renderView();
    renderAnswer(question, reply);
  });
});
$("language").addEventListener("change", () => setSuggestions(suggestions[$("language").value]));
$("variant-form").addEventListener("submit", (event) => {
  event.preventDefault();
  task("Searching measured genotypes…", async () => { variantOffset = 0; await variantPage(); });
});
$("prev").addEventListener("click", () => task("Loading calls…", async () => { variantOffset -= 75; await variantPage(); }));
$("next").addEventListener("click", () => task("Loading calls…", async () => { variantOffset += 75; await variantPage(); }));
$("evidence-form").addEventListener("submit", (event) => {
  event.preventDefault();
  task("Searching reference records…", renderView);
});
task("Connecting to the local workspace…", refresh);
