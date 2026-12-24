"""Lock or unlock a file with a password (AES-128 via Fernet, key from scrypt).

Usage (from the project root):
    python tools/kit_lock.py lock kit/KICKSTART.md        -> writes kit/KICKSTART.md.enc
    python tools/kit_lock.py unlock kit/KICKSTART.md.enc  -> writes kit/KICKSTART.md

Needs:  pip install cryptography
The password is asked at the prompt and never stored. Losing it means losing the locked content,
so keep it in a password manager. Commit only the .enc file; the plain file is in .gitignore.
"""
from __future__ import annotations

import argparse
import base64
import getpass
import os
import sys
from pathlib import Path

try:
    from cryptography.fernet import Fernet, InvalidToken
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
except ImportError:
    sys.exit("Missing package: run  pip install cryptography")

MAGIC = b"KITLOCK1"
SALT_LEN = 16


def derive_key(password: str, salt: bytes) -> bytes:
    kdf = Scrypt(salt=salt, length=32, n=2**15, r=8, p=1)
    return base64.urlsafe_b64encode(kdf.derive(password.encode("utf-8")))


def lock(src: Path, password: str | None) -> Path:
    if password is None:
        password = getpass.getpass("New password: ")
        if password != getpass.getpass("Repeat password: "):
            sys.exit("Passwords do not match. Nothing written.")
    if len(password) < 12:
        sys.exit("Use at least 12 characters. Nothing written.")
    salt = os.urandom(SALT_LEN)
    token = Fernet(derive_key(password, salt)).encrypt(src.read_bytes())
    out = src.with_name(src.name + ".enc")
    out.write_bytes(MAGIC + salt + token)
    return out


def unlock(src: Path, password: str | None) -> Path:
    data = src.read_bytes()
    if not data.startswith(MAGIC):
        sys.exit(f"{src} is not a file locked by kit_lock.py")
    salt, token = data[len(MAGIC):len(MAGIC) + SALT_LEN], data[len(MAGIC) + SALT_LEN:]
    if password is None:
        password = getpass.getpass("Password: ")
    try:
        plain = Fernet(derive_key(password, salt)).decrypt(token)
    except InvalidToken:
        sys.exit("Wrong password (or the file was changed). Nothing written.")
    out = src.with_name(src.name[:-4]) if src.name.endswith(".enc") else src.with_name(src.name + ".dec")
    out.write_bytes(plain)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["lock", "unlock"])
    ap.add_argument("file", type=Path)
    ap.add_argument("--delete-plain", action="store_true", help="after lock, delete the plain file")
    args = ap.parse_args()
    if not args.file.exists():
        sys.exit(f"Not found: {args.file}")
    password = os.environ.get("KIT_PASSWORD")  # optional, for automation; avoid in shared shells
    if args.action == "lock":
        out = lock(args.file, password)
        if args.delete_plain:
            args.file.unlink()
        print(f"Locked -> {out}")
    else:
        print(f"Unlocked -> {unlock(args.file, password)}")


if __name__ == "__main__":
    main()
