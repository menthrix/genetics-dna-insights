"""Reject layouts that would give reference maintenance access to private paths."""

import itertools
import sys
from pathlib import Path


def main(values):
    paths = [Path(value).resolve(strict=True) for value in values]
    if len(paths) != 5:
        raise SystemExit("Supply the vault, socket, references, downloads and signatures directories.")
    if any(left == right or left in right.parents or right in left.parents
           for left, right in itertools.combinations(paths, 2)):
        raise SystemExit("Vault, socket and public data directories must be distinct and non-nested.")


if __name__ == "__main__":
    main(sys.argv[1:])
