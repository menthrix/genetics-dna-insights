"""Host-side LUKS preflight and GPG backup/restore for the private vault."""

import argparse
import contextlib
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from dna import storage
from dna.vault_security import require_private_vault


def gpg(args):
    subprocess.run(["gpg", "--no-symkey-cache", *args], check=True)


def validate_backup(path):
    uri = path.resolve().as_uri() + "?mode=ro&immutable=1"
    with contextlib.closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("The backup failed SQLite integrity validation.")
        for table, columns in (("calls", {"marker", "chrom", "pos", "call", "status"}),
                               ("history", {"id", "asked_at", "question", "result"}),
                               ("dataset", {"id", "original", "extension", "sha256", "report", "synthetic"})):
            if {row[1] for row in db.execute(f"PRAGMA table_info({table})")} != columns:
                raise ValueError("The backup schema is incompatible.")


def backup_vault(vault, archive):
    source = vault / "vault.sqlite"
    if not source.is_file() or archive.exists():
        raise ValueError("A vault database must exist and the backup destination must be new.")
    with tempfile.TemporaryDirectory(dir=vault) as private:
        work = Path(private) / "backup.sqlite"
        storage.backup(source, work)
        with tempfile.TemporaryDirectory(dir=archive.parent) as output:
            encrypted = Path(output) / "vault.gpg"
            gpg(["--symmetric", "--cipher-algo", "AES256", "--output", str(encrypted), "--", str(work)])
            os.chmod(encrypted, 0o600)
            os.link(encrypted, archive)


def restore_vault(vault, archive):
    source = vault / "vault.sqlite"
    if source.exists() or any((vault / f"vault.sqlite-{s}").exists() for s in ("journal", "wal", "shm")):
        raise ValueError("Restore requires a new, empty vault directory.")
    with tempfile.TemporaryDirectory(dir=vault) as private:
        work = Path(private) / "restore.sqlite"
        gpg(["--output", str(work), "--decrypt", "--", str(archive)])
        validate_backup(work)
        os.chmod(work, 0o600)
        os.link(work, source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "backup", "restore"))
    parser.add_argument("vault", type=Path)
    parser.add_argument("archive", type=Path, nargs="?")
    args = parser.parse_args()
    os.umask(0o077)
    vault = require_private_vault(args.vault)
    if args.action == "check":
        print("Verified a private LUKS-backed vault directory.")
    elif not args.archive:
        parser.error("Choose an archive path.")
    elif args.action == "backup":
        backup_vault(vault, args.archive)
    else:
        restore_vault(vault, args.archive)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError) as exc:
        sys.exit(f"Vault operation failed. {exc}")
