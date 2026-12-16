#!/usr/bin/env python3
"""Emit one 2 A.M. bank-account text as ``entry.txt``.

Deterministic and standard-library only. The line is the revised winner
of the blind tournament in TOURNAMENT.md: it keeps the account's own
voice ("Fraud check from your account"), names the impulse purchase,
its price, the time and the remaining balance, and saves the turn --
the fingerprints -- for the final clause.

Revision note: this full rewrite adds content checks the first version
lacked (the account voice, a 2 A.M. timestamp, two dollar amounts and
the word "balance" must all be present, so a future edit cannot quietly
drift off-brief), fsyncs the temporary file before the atomic replace,
and verifies the finished file's mode as well as its bytes.
"""

import os
import tempfile
from pathlib import Path

ENTRY = (
    "Fraud check from your account: $64.99 for 400 rubber ducks at "
    "2:03 a.m., balance $7.83. Sadly, all 400 have your fingerprints on them."
)
MAX_CHARS = 179  # sealed gate: 1..179 UTF-8 characters
REQUIRED = ("your account", "2:03 a.m.", "balance", "$64.99", "$7.83")


def validate(payload: str) -> bytes:
    """Return the exact bytes to write, or raise if the gate would fail."""
    if not payload.strip():
        raise ValueError("entry must not be blank")
    if payload != payload.strip():
        raise ValueError("entry must not have surrounding whitespace")
    if "\n" in payload or "\r" in payload:
        raise ValueError("entry must be a single line")
    if not 1 <= len(payload) <= MAX_CHARS:
        raise ValueError(f"entry must be 1..{MAX_CHARS} characters")
    missing = [token for token in REQUIRED if token not in payload]
    if missing:
        raise ValueError(f"entry lost required specifics: {missing}")
    return (payload + "\n").encode("utf-8")


def output_dir() -> Path:
    """MAKEFUN_OUTPUT_DIR, then OUTPUT_DIR, then /output, else the cwd."""
    for var in ("MAKEFUN_OUTPUT_DIR", "OUTPUT_DIR"):
        override = os.environ.get(var)
        if override:
            return Path(override)
    default = Path("/output")
    if default.is_dir() and os.access(default, os.W_OK):
        return default
    return Path.cwd()


def main() -> None:
    data = validate(ENTRY)
    directory = output_dir()
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "entry.txt"

    # Write beside the target and atomically replace it. mkstemp creates
    # mode 0600, so chmod 0644 before the replace: the grader reads
    # /output as a different user and must be able to read entry.txt.
    fd, tmp_name = tempfile.mkstemp(dir=directory, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.chmod(tmp_name, 0o644)
        os.replace(tmp_name, target)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise

    os.chmod(target, 0o644)
    if target.read_bytes() != data:
        raise OSError(f"read-back check failed for {target}")
    if target.stat().st_mode & 0o777 != 0o644:
        raise OSError(f"entry.txt mode is not 0644: {target}")


if __name__ == "__main__":
    main()
