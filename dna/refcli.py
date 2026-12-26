"""Download and build public snapshots. This process has no vault mount."""

import argparse
import fcntl
import json
import os
import shutil
import sys
import urllib.request
from pathlib import Path

from . import references


class Redirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, source):
        self.source = source

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not references.safe_public_url(self.source, newurl):
            raise ValueError("A reference redirected outside the allowed public sources.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def ram_available():
    memory = Path("/proc/meminfo").read_text()
    available = next(int(line.split()[1]) * 1024 for line in memory.splitlines() if line.startswith("MemAvailable:"))
    maximum = Path("/sys/fs/cgroup/memory.max")
    current = Path("/sys/fs/cgroup/memory.current")
    if maximum.is_file() and (limit := maximum.read_text().strip()).isdigit():
        available = min(available, max(0, int(limit) - int(current.read_text().strip())))
    return available


def plan(items, inputs, output):
    input_free = shutil.disk_usage(inputs).free
    output_free = shutil.disk_usage(output).free
    ram = ram_available()
    downloads = sum(item["download_bytes"] for item in items)
    indexes = sum(item["index_bytes"] for item in items)
    shared_disk = inputs.stat().st_dev == output.stat().st_dev
    fits = input_free >= downloads and output_free >= indexes and ram >= max(item["peak_ram_bytes"] for item in items)
    if shared_disk:
        fits = fits and output_free >= downloads + indexes
    return {"modules": items, "input_free_bytes": input_free, "reference_free_bytes": output_free,
            "available_ram_bytes": ram, "download_bytes": downloads,
            "expanded_bytes": sum(item["expanded_bytes"] for item in items),
            "index_bytes": indexes, "fits_estimates": fits}


def fetch(item, directory):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), Redirects(item["source"]))
    path = directory / item["file"]
    if path.is_file() and not path.is_symlink() and references.sha256(path) == item["sha256"]:
        return
    temporary = path.with_name("." + path.name + ".partial")
    try:
        temporary.unlink(missing_ok=True)
        with opener.open(item["url"], timeout=45) as response, temporary.open("xb") as target:
            limit = item["download_bytes"]
            advertised = response.headers.get("Content-Length")
            if advertised and int(advertised) > limit:
                raise ValueError("The server advertised a download larger than its estimate.")
            while block := response.read(1024 * 1024):
                limit -= len(block)
                if limit < 0:
                    raise ValueError("The download exceeded its estimate.")
                target.write(block)
            target.flush()
            os.fsync(target.fileno())
        if references.sha256(temporary) != item["sha256"]:
            raise ValueError("The download failed SHA-256 verification.")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "fetch", "build"))
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profile", choices=references.PROFILES, default="Essential")
    parser.add_argument("--accept-estimates", action="store_true")
    args = parser.parse_args()
    args.inputs.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    items = references.manifest(args.manifest, args.profile)
    with (args.output / ".update.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        estimates = plan(items, args.inputs, args.output)
        if args.action == "plan":
            print(json.dumps(estimates, indent=2))
            return
        if not args.accept_estimates:
            parser.error("Review the plan and pass --accept-estimates.")
        if args.action == "fetch":
            if not estimates["fits_estimates"]:
                parser.error("The estimates exceed available disk or RAM.")
            for item in items:
                fetch(item, args.inputs)
        else:
            if estimates["reference_free_bytes"] < estimates["index_bytes"] or estimates["available_ram_bytes"] < max(
                    item["peak_ram_bytes"] for item in items):
                parser.error("The index estimates exceed available disk or RAM.")
            references.build_snapshot(items, args.inputs, args.output / "current.sqlite")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"Public reference operation failed. {error}")
