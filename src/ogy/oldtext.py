"""The text a field had when a built line was written, found in the repository's history (decision software/cli/decision/work-brief,
answered brief-leads-with-the-change: "old and new"). A line holds the hash of each field, never its text, so the entry's file is walked
back through the commits until a version whose field hashes to the line's; that version's text is the old one. Computed, never stored."""

import os
from typing import TYPE_CHECKING

from git_porcelain import RealRepo

from ogy.snapshot import load
from ogy.source import open_source

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from ogy.model import Address
    from ogy.ontology import Ontology

__all__ = ["LIMIT", "find"]

LIMIT = 300  # commits walked back


def find(repo: Path, kb: str, ontology: Ontology, rev: str, *, address: Address, path: str, wanted: Mapping[str, str]) -> dict[str, str]:
    """The text each field of `address` had in the newest commit (from `rev` back) whose hash of it is the one in `wanted` (field to
    hash). One walk serves every field; a field no commit of the last `LIMIT` has is left out. Only a version of the entry's file that
    differs from the one after it is loaded."""
    seen: str | None = None
    found: dict[str, str] = {}
    for commit in RealRepo(repo, ambient=os.environ).history(["HEAD" if rev == "." else rev], limit=LIMIT):
        source = open_source(repo, commit.sha, kb, required=False)
        text = source.read([path]).get(path)
        if text is None or text == seen:
            seen = text
            continue
        seen = text
        then = load(source, ontology)
        entry = then.entries.get(address)
        if entry is None:
            continue
        own = then.parts(address).own
        for field, hashed in wanted.items():
            if field not in found and own.get(field) == hashed and (value := entry.fields.get(field)) is not None:
                found[field] = " ".join(str(value).split())
        if len(found) == len(wanted):
            break
    return found
