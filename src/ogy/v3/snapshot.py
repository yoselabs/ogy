"""Load a v3 snapshot without touching the supplied files."""

from __future__ import annotations

from dataclasses import dataclass, field
lazy from pathlib import Path

import any_yaml

from ogy.v3.model import KINDS, Record, Value, validate


@dataclass
class Snapshot:
    entries: dict[str, Record] = field(default_factory=dict)
    subjects: dict[str, Record] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def add(self, entry: Record) -> None:
        address = entry.address
        self.entries[address] = entry
        self.subjects[address] = entry
        for group in ("facts", "states"):
            for key, part in entry.mapping(group).items():
                self.subjects[f"{address}#{group}/{key}"] = part
        for step in entry.records("steps"):
            identity = step.text("id")
            self.subjects[f"{address}#steps/{identity}"] = step
            for outcome in step.records("outcomes"):
                self.subjects[f"{address}#outcomes/{identity}/{outcome.text('id')}"] = outcome

    def completions(self, address: str) -> set[str]:
        return {
            subject
            for subject, record in self.subjects.items()
            if subject.startswith(f"{address}#outcomes/") and "complete" in record.child("to").data
        }

    def flows(self) -> list[Record]:
        return [entry for entry in self.entries.values() if entry.text("kind") == "flow"]


def yaml_value(value: object) -> Value:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, list):
        return [yaml_value(item) for item in value]
    if isinstance(value, dict) and all(isinstance(key, str) for key in value):
        return {str(key): yaml_value(item) for key, item in value.items()}
    message = "only text-keyed mappings, lists and scalar business values are allowed"
    raise ValueError(message)


def load(root: Path) -> Snapshot:
    snapshot = Snapshot()
    if not root.is_dir():
        snapshot.errors.append(f"R1 {root}: entry directory unavailable")
        return snapshot
    identities: dict[str, Path] = {}
    for path in sorted(root.rglob("*.yml")):
        try:
            data = yaml_value(any_yaml.load(path.read_text(encoding="utf-8")))
            entry = read_entry(data, path, root)
            identity = entry.text("id")
            unique_identity(identity, identities)
            identities[identity] = path
            snapshot.add(entry)
        except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
            snapshot.errors.append(f"R1 {path}: {error}")
    return snapshot


def unique_identity(identity: str, identities: dict[str, Path]) -> None:
    if identity in identities:
        message = f"identity {identity} already used by {identities[identity]}"
        raise ValueError(message)


def read_entry(data: Value, path: Path, root: Path) -> Record:
    if not isinstance(data, dict) or data.get("kind") not in KINDS:
        message = "expected entry mapping with a known kind"
        raise ValueError(message)
    entry = Record(data)
    validate(data, entry.text("kind"))
    if path.relative_to(root).as_posix() != f"{entry.address}.yml":
        message = f"path must match identity {entry.address}.yml"
        raise ValueError(message)
    return entry
