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


def _directory_matches(entry: Path, *, log_name: str | None) -> bool:
    pending = [entry]
    try:
        while pending:
            for child in pending.pop().iterdir():
                mode = child.lstat().st_mode
                if stat.S_ISREG(mode):
                    if log_name is not None and child.name != log_name:
                        return False
                elif stat.S_ISDIR(mode) and log_name is None:
                    pending.append(child)
                else:
                    return False
    except OSError:
        return False
    return True


def _left_by(entry: Path, worktree: str) -> str | None:
    info = entry.lstat()
    if stat.S_ISREG(info.st_mode) and info.st_size == 0:
        return next((step for pattern, step in KNOWN_LEFTOVERS.items() if re.fullmatch(pattern, entry.name)), None)
    if stat.S_ISDIR(info.st_mode):
        if entry.name == "gate-runner-python" and _directory_matches(entry, log_name=f"{worktree}-last-test.log"):
            return "root:test"
        if entry.name == "node-compile-cache" and _directory_matches(entry, log_name=None):
            return "ui:ui::build-check"
    return None


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("directory", metavar="DIR", type=Path, help="private temp directory to inspect")
    parser.add_argument("--worktree", metavar="NAME", default=Path.cwd().name, help="worktree name (default: cwd name)")
    args = parser.parse_args(argv)
    if not args.worktree:
        parser.error("--worktree must not be empty")
    if args.directory.is_symlink() or not args.directory.is_dir():
        parser.error(f"not a directory (must not be a symlink): {str(args.directory)!a}")
    failed = False
    entries = sorted(args.directory.iterdir())
    for entry in entries:
        step = _left_by(entry, args.worktree)
        failed |= step is None
        sys.stdout.write(f"{entry.name!a}: left by {step if step is not None else 'an unknown step'}\n")
    if not entries:
        sys.stdout.write("clean\n")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
