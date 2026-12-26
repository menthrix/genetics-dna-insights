"""Import a file already on the server directly through the app's local socket."""

import argparse
import json
import sys
from pathlib import Path

from . import importer
from .gateway import UnixConnection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", type=Path, required=True)
    parser.add_argument("--build", default="", choices=("GRCh37", "GRCh38"))
    parser.add_argument("--strand", default="", choices=("forward", "reverse"))
    parser.add_argument("--replace", action="store_true", help="Replace the existing DNA dataset and its history.")
    parser.add_argument("--profile", default="main", help="Profile id, for example anna. Default: the main profile.")
    parser.add_argument("--create", metavar="NAME", help="Create the profile first and show it under this name.")
    parser.add_argument("file", type=Path)
    options = parser.parse_args()
    extension = options.file.suffix.lower()
    if extension not in importer.TEXT_EXTS | {".zip"}:
        parser.error("Choose CSV, TSV, TXT or ZIP.")
    with options.file.open("rb") as source:
        payload = source.read(importer.MAX_UPLOAD + 1)
    if not payload or len(payload) > importer.MAX_UPLOAD:
        parser.error("The upload is empty or exceeds 48 MiB.")
    connection = UnixConnection(options.socket)
    try:
        connection.request("POST", "/api/import", payload, {
            "Content-Type": "application/octet-stream", "X-File-Extension": extension,
            "X-Genome-Build": options.build, "X-Genotype-Strand": options.strand,
            "X-Replace-Dataset": "yes" if options.replace else "no", "X-Profile": options.profile,
            **({"X-Create-Profile": "yes", "X-Profile-Name": options.create} if options.create else {}),
        })
        with connection.getresponse() as response:
            result = json.loads(response.read(131_072))
            if response.status != 200:
                sys.exit(result.get("error", "The local import failed."))
        print(f"Imported {result['unique_loci']:,} loci. Review quality and assembly in the dashboard.")
    finally:
        connection.close()


if __name__ == "__main__":
    try:
        main()
    except OSError:
        sys.exit("The input file or local DNA worker is unavailable.")
