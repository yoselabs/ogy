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


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("directory", metavar="DIR", type=Path, help="private temp directory to inspect")
    args = parser.parse_args(argv)
    if not args.directory.is_dir():
        parser.error(f"not a directory: {args.directory}")
    failed = False
    entries = sorted(args.directory.iterdir())
    for entry in entries:
        info = entry.lstat()
        step = next(
            (
                step
                for pattern, step in KNOWN_LEFTOVERS.items()
                if re.fullmatch(pattern, entry.name) and stat.S_ISREG(info.st_mode) and info.st_size == 0
            ),
            None,
        )
        failed |= step is None
        sys.stdout.write(f"{entry.name}: left by {step if step is not None else 'an unknown step'}\n")
    if not entries:
        sys.stdout.write("clean\n")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
