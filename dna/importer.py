"""Bounded, streaming parser for consumer SNP exports."""

import csv
import io
import re
import stat
import zipfile
from collections import Counter
from pathlib import PurePosixPath

MAX_UPLOAD = 48 * 1024 * 1024
MAX_EXPANDED = 80 * 1024 * 1024
MAX_ROWS = 1_200_000
MAX_LINE = 16_384
BASES = set("ACGT")
TEXT_EXTS = {".csv", ".tsv", ".txt"}
CHROMS = {str(n): str(n) for n in range(1, 23)} | {
    "23": "X", "24": "Y", "25": "XY", "26": "MT", "X": "X", "Y": "Y",
    "XY": "XY", "PAR": "XY", "MT": "MT", "M": "MT",
}
MARKER = re.compile(r"(?:rs[1-9][0-9]{0,15}|[a-z][a-z0-9_.-]{0,39})", re.I)
BUILD = re.compile(r"\b(?:GRCh\s*3[78]|hg(?:19|38)|(?:genome\s+)?build\s*[:= ]\s*3[78])\b", re.I)
STRAND = re.compile(r"\b(?:(?:forward|reverse|plus|minus)\s*(?:\(\s*[+-]\s*\)\s*)?strand|strand\s*[:= ]\s*(?:forward|reverse|plus|minus|[+-]))(?=$|[\s.,;])", re.I)
COMPLEMENT = str.maketrans("ACGT", "TGCA")
AMBIGUOUS = {frozenset("AT"), frozenset("CG")}


class ImportError(ValueError):
    """Fixed, user-facing import error with no source content."""


def chromosome(value):
    return CHROMS.get(value.strip().upper().removeprefix("CHR"))


def position(value):
    return int(value) if re.fullmatch(r"[1-9][0-9]{0,8}", value) and int(value) <= 300_000_000 else None


def checked_stream(blob, extension):
    if not blob or len(blob) > MAX_UPLOAD:
        raise ImportError("The upload is empty or exceeds 48 MiB.")
    if extension in TEXT_EXTS:
        return io.BytesIO(blob)
    if extension != ".zip":
        raise ImportError("Choose CSV, TSV, TXT or ZIP.")
    try:
        # Bound central-directory allocations before zipfile builds its file list.
        tail = blob[-65_557:]
        end = tail.rfind(b"PK\x05\x06")
        if end < 0 or len(tail) < end + 22:
            raise ImportError("Invalid ZIP.")
        footer = tail[end:end + 22]
        number = int.from_bytes(footer[10:12], "little")
        central_size = int.from_bytes(footer[12:16], "little")
        if number != 1 or central_size > 8192:
            raise ImportError("ZIP must contain exactly one plain data file.")
        archive = zipfile.ZipFile(io.BytesIO(blob))
        entries = archive.infolist()
        if len(entries) != 1:
            raise ImportError("ZIP must contain exactly one plain data file.")
        entry = entries[0]
        name = PurePosixPath(entry.filename)
        kind = stat.S_IFMT(entry.external_attr >> 16)
        if (
            name.name != entry.filename or "\\" in entry.filename or ":" in entry.filename
            or name.suffix.lower() not in TEXT_EXTS or kind not in {0, stat.S_IFREG}
            or entry.is_dir() or entry.flag_bits & 1
            or entry.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
            or entry.file_size > MAX_EXPANDED
            or entry.file_size > max(1, entry.compress_size) * 200
        ):
            raise ImportError("The ZIP entry failed the file safety checks.")
        stream = archive.open(entry)
        archive.close()
        return stream
    except (OSError, EOFError, RuntimeError, zipfile.BadZipFile) as exc:
        raise ImportError("Invalid or damaged ZIP.") from exc


def bounded_lines(stream):
    total = 0
    first = True
    while raw := stream.readline(MAX_LINE + 1):
        total += len(raw)
        if total > MAX_EXPANDED or len(raw) > MAX_LINE or b"\x00" in raw:
            raise ImportError("The data exceeds the text or line limits.")
        try:
            yield raw.decode("utf-8-sig" if first else "utf-8")
        except UnicodeDecodeError as exc:
            raise ImportError("The file must be UTF-8 text.") from exc
        first = False


def metadata(comments, pattern, normalize, selected, label, quality):
    declared = {normalize(found.group()) for line in comments for found in pattern.finditer(line)}
    if len(declared) > 1:
        quality[f"conflicting_{label}_metadata"] = 1
        return "unknown", "conflict"
    if declared:
        value = declared.pop()
        if selected and selected != value:
            quality[f"conflicting_{label}_metadata"] = 1
            return "unknown", "conflict"
        return value, "header"
    return (selected, "user-declared") if selected else ("unknown", "unknown")


def parse(blob, extension, selected_build, selected_strand):
    """Return file metadata, a live quality counter and an iterator of safe rows."""
    stream = checked_stream(blob, extension)
    lines = bounded_lines(stream)
    comments = []
    try:
        for line in lines:
            if line.lstrip().startswith("#") or not line.strip():
                comments.append(line)
                if len(comments) > 128:
                    raise ImportError("The file header is too long.")
                continue
            header = line
            break
        else:
            raise ImportError("The file has no data header.")

        delimiter = "\t" if "\t" in header else ","
        fields = next(csv.reader([header], delimiter=delimiter, strict=True))
        fields = [re.sub(r"[^A-Z0-9]", "", field.upper().strip()) for field in fields]
        if len(fields) != len(set(fields)):
            raise ImportError("The file has duplicate column names.")
        locations = {field: index for index, field in enumerate(fields)}
        result_name = next((name for name in ("RESULT", "GENOTYPE") if name in locations), None)
        split = {"ALLELE1", "ALLELE2"} <= locations.keys()
        if not {"RSID", "CHROMOSOME", "POSITION"} <= locations.keys() or not (result_name or split):
            raise ImportError("The header must specify rsID, chromosome, position and genotype.")
    except (csv.Error, OSError, EOFError, zipfile.BadZipFile) as exc:
        stream.close()
        raise ImportError("The file header is invalid.") from exc
    except ImportError:
        stream.close()
        raise

    quality = Counter()
    build = metadata(comments, BUILD, lambda s: "GRCh37" if "37" in s or "19" in s else "GRCh38",
                     selected_build, "build", quality)
    strand = metadata(comments, STRAND, lambda s: "reverse" if re.search(r"minus|reverse|-", s, re.I) else "forward",
                      selected_strand, "strand", quality)

    def decode_rows():
        try:
            for index, line in enumerate(lines, start=1):
                if index > MAX_ROWS:
                    raise ImportError("The file exceeds the 1.2 million row limit.")
                if not line.strip():
                    continue
                quality["rows"] += 1
                try:
                    row = next(csv.reader([line], delimiter=delimiter, strict=True))
                except csv.Error:
                    quality["malformed"] += 1
                    continue
                if len(row) != len(fields):
                    quality["malformed"] += 1
                    continue
                get = lambda name: row[locations[name]].strip()
                marker, chrom, pos = get("RSID").lower(), chromosome(get("CHROMOSOME")), position(get("POSITION"))
                if not MARKER.fullmatch(marker) or chrom is None or pos is None:
                    quality["malformed"] += 1
                    continue
                raw = get(result_name) if result_name else get("ALLELE1") + "/" + get("ALLELE2")
                call, status = genotype(raw, chrom)
                if result_name and split:
                    second = genotype(get("ALLELE1") + "/" + get("ALLELE2"), chrom)
                    if (call, status) != second:
                        call, status = "", "conflicting_columns"
                quality[status] += 1
                yield marker, chrom, pos, call, status
        except (OSError, EOFError, zipfile.BadZipFile) as exc:
            raise ImportError("The archive is damaged or truncated.") from exc
        finally:
            stream.close()

    return {"build": build[0], "build_origin": build[1], "strand": strand[0],
            "strand_origin": strand[1]}, quality, decode_rows()


def genotype(raw, chrom):
    raw = raw.upper().strip()
    if raw in {"", "--", "-", "00", "0", "NN", "N", "NA", "N/A", "NC", ".", "./.", ".|."}:
        return "", "missing"
    if "/" in raw or "|" in raw:
        pieces = re.split(r"[/|]", raw)
        if len(pieces) != 2:
            return "", "malformed"
        if all(piece in {"", "-", "0", "N", "."} for piece in pieces):
            return "", "missing"
        if any(piece in {"", "-", "0", "N", "."} for piece in pieces):
            return "", "partial"
        raw = "".join(pieces)
    if raw and set(raw) <= {"I", "D", "-"}:
        return raw if len(raw) <= 2 else "", "indel"
    if len(raw) not in {1, 2} or not set(raw) <= BASES:
        return "", "ambiguous_call"
    call = "".join(sorted(raw))
    if chrom.isdigit() and len(call) == 1:
        return call, "unexpected_ploidy"
    if chrom == "XY" or (chrom in {"Y", "MT"} and len(call) == 2):
        return call, "uncertain_ploidy"
    return call, "valid"


def forward_call(call, strand, ref, alt):
    possible = {ref, *alt}
    if not call or len(ref) != 1 or not possible <= BASES:
        return None
    complement = "".join(sorted(call.translate(COMPLEMENT)))
    if strand == "reverse":
        candidates = [complement]
    elif strand == "forward":
        candidates = [call]
    else:
        if len(possible) != 2 or frozenset(possible) in AMBIGUOUS:
            return None
        candidates = [call, complement]
    supported = {candidate for candidate in candidates if set(candidate) <= possible}
    return next(iter(supported)) if len(supported) == 1 else None
