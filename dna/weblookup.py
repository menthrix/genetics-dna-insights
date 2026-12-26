"""Public web lookup for one gene and one variant ID.

This process never opens the vault or the reference snapshot. It accepts only a
gene symbol and an rs number over a private Unix socket, and fetches only from a
fixed list of public sources. Nothing about the person's genotype reaches it.
"""

import argparse
import concurrent.futures
import html
import json
import os
import re
import socketserver
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .http_common import BoundedThreads, Handler

GENE = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,19}")
RSID = re.compile(r"rs[0-9]{1,12}")
ALLOWED_PREFIXES = ("https://medlineplus.gov/", "https://eutils.ncbi.nlm.nih.gov/", "https://www.ebi.ac.uk/europepmc/")
USER_AGENT = "personal-dna-lookup/1.0"
TAGS = re.compile(r"<[^>]+>")
SPACE = re.compile(r"\s+")
CACHE_SECONDS = 24 * 3600


def plain(text, limit):
    text = SPACE.sub(" ", html.unescape(TAGS.sub(" ", text or ""))).strip()
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + " …"


def validate(document):
    if not isinstance(document, dict) or set(document) - {"gene", "rsid"}:
        raise ValueError("Only a gene and a variant ID are accepted.")
    gene, rsid = document.get("gene", ""), document.get("rsid", "")
    if not isinstance(gene, str) or not isinstance(rsid, str):
        raise ValueError("The gene and variant ID must be text.")
    gene, rsid = gene.strip(), rsid.strip().lower()
    if gene and not GENE.fullmatch(gene) or rsid and not RSID.fullmatch(rsid) or not (gene or rsid):
        raise ValueError("The gene or variant ID is invalid.")
    return gene, rsid


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if newurl.startswith(ALLOWED_PREFIXES):
            return super().redirect_request(req, fp, code, msg, headers, newurl)
        raise ValueError("The source redirected off the allow list.")


OPENER = urllib.request.build_opener(NoRedirect)


def fetch_json(url, timeout=12):
    if not url.startswith(ALLOWED_PREFIXES):
        raise ValueError("The source is not on the allow list.")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with OPENER.open(request, timeout=timeout) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("The source answer is too large.")
    return json.loads(raw)


def medlineplus(gene):
    document = fetch_json(f"https://medlineplus.gov/download/genetics/gene/{urllib.parse.quote(gene.lower())}.json")
    parts = []
    for item in document.get("text-list", []):
        text = item.get("text", {}) if isinstance(item, dict) else {}
        if text.get("text-role") in ("function", "description"):
            parts.append(plain(text.get("html", ""), 1800))
    conditions = [entry.get("condition", {}).get("name", "") for entry in document.get("related-health-condition-list", [])
                  if isinstance(entry, dict)]
    conditions = [name for name in conditions if isinstance(name, str) and name][:8]
    if conditions:
        parts.append("Related health conditions: " + "; ".join(conditions) + ".")
    if not parts:
        return None
    return {"name": "MedlinePlus Genetics (U.S. National Library of Medicine)",
            "url": f"https://medlineplus.gov/genetics/gene/{urllib.parse.quote(gene.lower())}/",
            "text": plain(" ".join(parts), 2600)}


def ncbi_gene(gene):
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    term = urllib.parse.quote(f"{gene}[sym] AND human[orgn]")
    ids = fetch_json(f"{base}esearch.fcgi?db=gene&retmode=json&tool=personal-dna&term={term}")["esearchresult"]["idlist"]
    if not ids or not str(ids[0]).isdigit():
        return None
    gene_id = str(ids[0])
    summary = fetch_json(f"{base}esummary.fcgi?db=gene&retmode=json&tool=personal-dna&id={gene_id}")["result"][gene_id]
    text = plain(summary.get("summary", ""), 1600)
    if not text:
        return None
    return {"name": "NCBI Gene (RefSeq summary)", "url": f"https://www.ncbi.nlm.nih.gov/gene/{gene_id}",
            "text": f"{summary.get('description', '')}. {text}"}


def europe_pmc(gene, rsid):
    query = f'"{rsid}"' if rsid else f'"{gene}" AND (variant OR polymorphism)'
    url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&pageSize=5&resultType=core"
           f"&query={urllib.parse.quote(query)}")
    document = fetch_json(url, timeout=45)
    results = document.get("resultList", {}).get("result", [])
    if not results:
        return None
    lines = [f"{document.get('hitCount', len(results))} research papers mention {rsid or gene}. The most relevant:"]
    for paper in results[:5]:
        title = plain(paper.get("title", ""), 220)
        year = paper.get("pubYear", "")
        abstract = plain(paper.get("abstractText", ""), 380)
        lines.append(f"- {title} ({year}). {abstract}")
    return {"name": "Europe PMC (research papers)",
            "url": "https://europepmc.org/search?query=" + urllib.parse.quote(query),
            "text": "\n".join(lines)[:2800]}


class Lookup:
    def __init__(self):
        self.cache = {}
        self.lock = threading.Lock()

    def sources(self, gene, rsid):
        key = (gene.upper(), rsid)
        with self.lock:
            cached = self.cache.get(key)
            if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
                return cached[1]
        found, failed = [], []
        jobs = []
        if gene:
            jobs += [("MedlinePlus", lambda: medlineplus(gene)), ("NCBI Gene", lambda: ncbi_gene(gene))]
        jobs.append(("Europe PMC", lambda: europe_pmc(gene, rsid)))
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            futures = [(name, pool.submit(job)) for name, job in jobs]
            for name, future in futures:
                try:
                    if source := future.result():
                        found.append(source)
                except urllib.error.HTTPError as error:
                    if error.code != 404:
                        failed.append(name)
                except (OSError, ValueError, KeyError, TypeError, AttributeError):
                    failed.append(name)
        result = {"gene": gene, "rsid": rsid, "sources": found, "failed": failed}
        if not failed:
            with self.lock:
                if len(self.cache) > 500:
                    self.cache.clear()
                self.cache[key] = (time.monotonic(), result)
        return result


class LookupHandler(Handler):
    def setup(self):
        super().setup()
        self.connection.settimeout(60)

    def do_POST(self):
        if self.path != "/lookup":
            self.send_error(404)
            return
        try:
            gene, rsid = validate(self.json_body())
        except ValueError:
            self.json({"error": "Only a gene symbol and an rs number are accepted."}, 400)
            return
        self.json(self.server.lookup.sources(gene, rsid))


class LookupServer(BoundedThreads, socketserver.UnixStreamServer):
    pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", type=Path, required=True)
    options = parser.parse_args()
    os.umask(0o077)
    options.socket.unlink(missing_ok=True)
    with LookupServer(str(options.socket), LookupHandler) as server:
        server.lookup = Lookup()
        print("Public web lookup is listening on its private socket.", flush=True)
        try:
            server.serve_forever()
        finally:
            options.socket.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
