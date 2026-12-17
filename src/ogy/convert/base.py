"""`--base DIR`: the converted entries, their answer events and retained content written as a v3 base, then read back and checked by v3."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import cast
lazy from collections.abc import Mapping
lazy from pathlib import Path

import any_yaml

from ogy.convert.plan import converted_context
from ogy.v3.checks import check
from ogy.v3.history import History, extend_history
from ogy.v3.model import validate_entry
from ogy.v3.publication import documents
from ogy.v3.snapshot import Snapshot, load
lazy from ogy.convert.model import Conversion
lazy from ogy.v3.values import Value


@dataclass(frozen=True)
class SavedBase:
    """What `--base` wrote: its file count, what v3 found reading it back (load errors first), and its check by rule."""

    files: int
    load_errors: tuple[str, ...]
    findings: dict[str, int]


def candidate(conversion: Conversion) -> Snapshot:
    """The converted base as one snapshot: entries, the answer events and their retained content."""
    refused = {address for address, _ in conversion.invalid}
    entries = {address: validate_entry(data, address) for address, data in conversion.entries.items() if address not in refused}
    history = extend_history(History(), cast("dict[str, Value]", conversion.events), cast("dict[str, Value]", conversion.content))
    return Snapshot(entries=entries, context=converted_context(), history=history)


def write_base(conversion: Conversion, out: Path) -> SavedBase:
    """`out/base.yml` and `out/entries/` (the entries and `history/`), the files v3's own publication names; read back with v3's loader.

    `out` must be absent or an empty folder: a base is never merged into something that is there."""
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        message = f"--base must be a new or empty folder: {out} holds something"
        raise ValueError(message)
    files = documents(out / "entries", candidate(conversion))
    for path, value in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        any_yaml.replace(path, value)
    loaded = load(out / "entries")
    counts = Counter(finding.variant.name for finding in check(loaded))
    return SavedBase(
        files=len(files), load_errors=tuple(f"{error.subject}: {error.text}" for error in loaded.errors), findings=dict(counts)
    )


def render_saved(saved: SavedBase, in_memory: Mapping[str, int]) -> list[str]:
    """The summary lines: the saved base's check next to the in-memory one, which must agree."""
    lines = [f"base written: {saved.files} files"]
    lines += [f"  v3 could not read it back: {item}" for item in saved.load_errors[:20]]
    after, before = sum(saved.findings.values()), sum(in_memory.values())
    verdict = "equal" if saved.findings == dict(in_memory) else "DIFFER"
    lines.append(f"v3 check on the saved base: {after} findings; in-memory check: {before} findings ({verdict})")
    return lines
