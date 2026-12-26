"""Verify the vault is private and backed by LUKS on Linux."""

import os
import stat
from pathlib import Path


def encrypted_device(device, visited=None):
    seen = set() if visited is None else visited
    device = device.resolve()
    if device in seen:
        return False
    seen.add(device)
    identifier = device / "dm" / "uuid"
    if identifier.is_file() and identifier.read_text().startswith(("CRYPT-LUKS1-", "CRYPT-LUKS2-")):
        return True
    slaves = device / "slaves"
    if not slaves.is_dir():
        return False
    children = list(slaves.iterdir())
    return bool(children) and all(encrypted_device(child, seen.copy()) for child in children)


def require_private_vault(vault):
    if not vault.is_dir() or stat.S_IMODE(vault.stat().st_mode) & 0o077:
        raise ValueError("The vault must exist and have private permissions (0700).")
    device = vault.stat().st_dev
    path = Path("/sys/dev/block") / f"{os.major(device)}:{os.minor(device)}"
    if not encrypted_device(path):
        raise ValueError("The vault must reside on a verified LUKS block device.")
    return vault
