"""Legacy input fixtures for v3's conversion refusal, without importing v1."""

from datetime import datetime
lazy from pathlib import Path

import any_yaml


def write_removed_ledger(root: Path, address: str, *, home: str | None = None, part: bool = True) -> None:
    """Write the bytes formerly produced by `removed.append(root, home, make(address), ok)`."""
    # v3 writes history events, never this format. Keep the historical fixture's
    # complete envelope so the reader must still reject an otherwise valid ledger.
    parts = address.split("/")
    parent = {"address": "/".join(parts[:-2]), "key": "steps", "position": 12} if part and len(parts) > 4 else None
    item = {
        "id": address,
        "kind": parts[-2],
        "parent": parent,
        "title": None,
        "said": "Facts of the land are shown.",
        "why": "product/land/decision/d1",
        "replaced_by": None,
        "at": datetime.fromisoformat("2026-11-18T09:12:00+01:00"),
        "last_seen": "a" * 40,
        "hash": "b" * 12,
        "ontology": "v5",
        "snapshot": {"says": "Facts of the land are shown.", "then": "reported"},
    }
    any_yaml.append_item_file(root / (home or "/".join(parts[:2])) / "removed.yml", "items", item, initial="format: 1\n")
