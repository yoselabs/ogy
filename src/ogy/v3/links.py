"""Resolve every declared typed reference, including sparse option patches."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ogy.v3.model import KINDS, SHAPES, Record
lazy from ogy.v3.snapshot import Snapshot

if TYPE_CHECKING:
    from collections.abc import Iterator


@dataclass(frozen=True, order=True)
class Finding:
    check: str
    subject: str
    text: str
    hint: bool = False
    accepted_by: str = ""

    def line(self) -> str:
        status = f"accepted gap ({self.accepted_by}) " if self.accepted_by else ""
        return f"{self.check} {self.subject} {status}{self.text}"


@dataclass(frozen=True)
class Link:
    target: str
    kinds: tuple[str, ...]
    part: str = ""
    parent: str = ""


def subjects(record: Record, key: str, kinds: tuple[str, ...] = KINDS, part: str = "") -> Iterator[Link]:
    for target in record.strings(key):
        yield Link(target, kinds, part)


def links(record: Record, shape: str, owner: str) -> Iterator[Link]:
    yield from subjects(record, "because", ("pain", "decision"))
    yield from subjects(record, "uses", ("parameter",))
    yield from subjects(record, "reads", ("term",), "facts" if shape != "Condition" else "facts|states")
    yield from subjects(record, "writes", ("term",), "facts")
    yield from subjects(record, "applies_to")
    yield from subjects(record, "inputs")
    yield from subjects(record, "defers")
    yield from subjects(record, "targets", ("decision", "area"))
    if shape in KINDS and "area" in record.data:
        yield Link(f"area/{record.text('area')}", ("area",))
    if shape in {"Fact", "Step"}:
        yield Link(record.text("source" if shape == "Fact" else "who"), ("actor",))
    if shape == "Step" and "to" in record.data:
        yield Link(record.text("to"), ("actor", "flow"))
    if shape == "Outcome" and "after" in record.data:
        yield Link(record.text("after"), ("parameter",))
    if shape == "Destination":
        for tag in ("step", "flow", "actor", "decision"):
            if tag in record.data:
                yield Link(
                    record.text(tag),
                    ("flow",) if tag == "step" else (tag,),
                    "steps" if tag == "step" else "",
                    owner if tag == "step" else "",
                )
    if shape == "Entry":
        kind = record.text("kind")
        kinds = {"start": ("actor",), "interaction": ("actor",), "event": ("flow", "term"), "schedule": ("parameter",)}
        part = "outcomes|states" if kind == "event" else ""
        yield Link(record.text("source"), kinds[kind], part)
        if "to" in record.data:
            yield Link(record.text("to"), ("flow",), "steps", owner)
    if shape == "Move":
        yield from subjects(record, "from", ("term",), "states")
        yield Link(record.text("to"), ("term",), "states")


def walk(record: Record, shape: str, owner: str, subject: str) -> Iterator[tuple[str, Link]]:
    # Reviewed exception snapshots are historical meaning, not active links or steps.
    if shape == "Acceptance":
        yield subject, Link(record.text("call"), ("flow",), "steps")
        return
    for link in links(record, shape, owner):
        yield subject, link
    fields = SHAPES[shape]
    for key, form in fields.items():
        if form.startswith("list:"):
            nested_shape = form.split(":")[1]
            for part in record.records(key):
                identity = part.text("id")
                local = f"{subject}/{key}/{identity}" if "#" in subject else f"{owner}#{key}/{identity}"
                if key == "outcomes":
                    local = f"{owner}#outcomes/{record.text('id')}/{identity}"
                yield from walk(part, nested_shape, owner, local)
        elif form.startswith("map:"):
            for identity, part in record.mapping(key).items():
                yield from walk(part, form.split(":")[1], owner, f"{owner}#{key}/{identity}")
        elif form in SHAPES and key in record.data:
            yield from walk(record.child(key), form, owner, subject)
    if shape == "Option":
        yield from patch_links(record, subject)


def patch_links(record: Record, subject: str) -> Iterator[tuple[str, Link]]:
    for target, patch in record.child("sets").data.items():
        yield subject, Link(target, KINDS)
        if isinstance(patch, dict) and target.split("/")[0] in KINDS:
            yield from walk(Record(patch), target.split("/")[0], target, subject)


def valid_link(snapshot: Snapshot, link: Link) -> bool:
    if link.target == "unknown":
        return True
    base, _, part = link.target.partition("#")
    if link.target not in snapshot.subjects or base.split("/")[0] not in link.kinds:
        return False
    if link.part and part.split("/")[0] not in link.part.split("|"):
        return False
    if not link.part and part and link.kinds != KINDS:
        return False
    return not link.parent or base == link.parent


def check_links(snapshot: Snapshot) -> list[Finding]:
    findings = []
    for owner, entry in snapshot.entries.items():
        active = (
            Record({key: value for key, value in entry.data.items() if key != "options"}) if entry.text("kind") == "decision" else entry
        )
        for subject, link in walk(active, entry.text("kind"), owner, owner):
            if not valid_link(snapshot, link):
                findings.append(Finding("C1", subject, f"target {link.target} must resolve to {'/'.join(link.kinds)} {link.part}"))
        if entry.text("kind") == "decision" and "proposal" in entry.data:
            chose = entry.child("proposal").text("chose")
            if chose not in {option.text("id") for option in entry.records("options")}:
                findings.append(Finding("C1", owner, f"proposal picks missing option {chose}"))
        if entry.text("kind") == "decision" and "answer" in entry.data:
            chose = entry.child("answer").text("chose")
            if chose not in {option.text("id") for option in entry.records("options")}:
                findings.append(Finding("C1", owner, f"answer picks missing option {chose}"))
        if entry.text("kind") == "decision":
            for option in entry.records("options"):
                projected = option_snapshot(snapshot, option)
                subject = f"{owner}#options/{option.text('id')}"
                for local, link in walk(option, "Option", owner, subject):
                    is_target = local == subject and link.target in option.child("sets").data and link.kinds == KINDS
                    context = snapshot if is_target and link.target in snapshot.entries else projected
                    if not valid_link(context, link):
                        findings.append(Finding("C1", local, f"target {link.target} must resolve to {'/'.join(link.kinds)} {link.part}"))
    return findings


def option_snapshot(snapshot: Snapshot, option: Record) -> Snapshot:
    entries = dict(snapshot.entries)
    for target, patch in option.child("sets").data.items():
        if patch is None:
            entries.pop(target, None)
        elif isinstance(patch, dict):
            kind, _, identity = target.partition("/")
            baseline = entries.get(target, Record({"id": identity, "kind": kind}))
            entries[target] = Record({key: value for key, value in (baseline.data | patch).items() if value is not None})
    projected = Snapshot()
    for entry in entries.values():
        projected.add(entry)
    return projected
