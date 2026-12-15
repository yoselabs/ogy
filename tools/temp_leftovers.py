"""Attribute entries left in a private gate temp directory."""

from __future__ import annotations

import argparse
import re
import stat
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence


KNOWN_LEFTOVERS = {r"uv-[0-9a-f]{16}\.lock": "every `uv run` step (uv's per-project lock, zero bytes)"}


def _directory_matches(entry: Path, *, logs_only: bool) -> bool:
    pending = [entry]
    try:
        while pending:
            for child in pending.pop().iterdir():
                mode = child.lstat().st_mode
                if stat.S_ISREG(mode):
                    if logs_only and not child.name.endswith("-last-test.log"):
                        return False
                elif stat.S_ISDIR(mode) and not logs_only:
                    pending.append(child)
                else:
                    return False
    except OSError:
        return False
    return True


def _left_by(entry: Path) -> str | None:
    info = entry.lstat()
    if stat.S_ISREG(info.st_mode) and info.st_size == 0:
        return next((step for pattern, step in KNOWN_LEFTOVERS.items() if re.fullmatch(pattern, entry.name)), None)
    if stat.S_ISDIR(info.st_mode):
        if entry.name == "gate-runner-python" and _directory_matches(entry, logs_only=True):
            return "root:test"
        if entry.name == "node-compile-cache" and _directory_matches(entry, logs_only=False):
            return "ui:ui::build-check"
    return None


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("directory", metavar="DIR", type=Path, help="private temp directory to inspect")
    args = parser.parse_args(argv)
    if not args.directory.is_dir():
        parser.error(f"not a directory: {args.directory}")
    failed = False
    entries = sorted(args.directory.iterdir())
    for entry in entries:
        step = _left_by(entry)
        failed |= step is None
        sys.stdout.write(f"{entry.name}: left by {step if step is not None else 'an unknown step'}\n")
    if not entries:
        sys.stdout.write("clean\n")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
