"""Builder show views: opening context, generated schemas, reverse impact and snapshot differences."""

from __future__ import annotations

from typing import TYPE_CHECKING

import any_yaml

from ogy.v3.assignments import effective_answers, pending_answers
from ogy.v3.checks import check
from ogy.v3.graph import live_references
from ogy.v3.model import COMMON, KINDS, REQUIRED, SHAPES, literal_data, record_data
from ogy.v3.values import Value, is_known, same_literal
from ogy.v3.work import computed_work

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.v3.model import Record
    from ogy.v3.snapshot import Snapshot


def answer_line(identity: str, event: Record) -> str:
    delegated = f"; delegated {event.text('delegated')}" if event.text("delegated") else ""
    return f"answer {identity}: by {event.text('by')}{delegated}; local trust: weak\n"


def entry_view(snapshot: Snapshot, address: str) -> str | None:
    """Print entries and their recorded speakers; a local declaration proves no identity."""
    if address.startswith("answer/"):
        identity = address.removeprefix("answer/")
        event = snapshot.history.events.get(identity)
        return answer_line(identity, event) if event is not None and event.text("operation") == "answer" else None
    entry = snapshot.entries.get(address)
    if entry is None:
        return None
    text = any_yaml.dump(literal_data(record_data(entry)))
    for identity, event in sorted(snapshot.history.events.items()):
        if event.text("operation") == "answer" and event.child("choice").text("decision") == address:
            text += answer_line(identity, event)
    return text


def section(title: str, lines: list[str], *, indent: str = "") -> str:
    return f"{indent}{title}:\n" + "".join(f"{indent}  {line}\n" for line in lines or ["none"])


def context_view(snapshot: Snapshot) -> str:
    """The constitution, the glossary and the work counts: what a builder needs before reading anything else."""
    address = snapshot.context.constitution
    entry = snapshot.entries.get(address)
    terms = [
        f"{name}: {entry.text('says')}" + (f" (avoid: {', '.join(entry.strings('avoid'))})" if entry.strings("avoid") else "")
        for name, entry in sorted(snapshot.entries.items())
        if entry.text("kind") == "term"
    ]
    chosen: dict[str, list[str]] = {}
    for answer in effective_answers(snapshot):
        chosen.setdefault(answer.decision, []).append(answer.option.text("label") or answer.option.text("id"))
    for answer in pending_answers(snapshot):
        chosen.setdefault(answer.decision, []).append("pending: " + (answer.option.text("label") or answer.option.text("id")))
    principles = [
        f"{name}: {entry.text('says')} ({'; '.join(sorted(chosen[name])) if name in chosen else 'unanswered'})"
        for name, entry in sorted(snapshot.entries.items())
        if entry.text("kind") == "decision" and f"area/{entry.text('area')}" == address
    ]
    counts = computed_work(snapshot, check(snapshot)).counts
    return (
        f"constitution: {address}\n  {entry.text('says') if entry else 'not present'}\n"
        + section("principles", principles)
        + section("glossary", terms)
        + "work (counts overlap): "
        + ", ".join(f"{status}: {count}" for status, count in counts.items())
        + "\n"
    )


def nested(form: object) -> str | None:
    name = str(form).split(":")[-1]
    return name if name in SHAPES and not name.islower() else None


def shape_block(title: str, fields: Mapping[str, object], required: set[str]) -> str:
    suffix = f" (required: {', '.join(sorted(required))})" if required else ""
    return section(title + suffix, [f"{key}: {form}" for key, form in fields.items()])


def schema_view(kind: str) -> str:
    """Generated from the schema tables, never typed twice; `all` for every kind. The caller validates the kind."""
    blocks: list[str] = []
    pending: list[str | None] = []
    shown: set[str] = set()
    for name in KINDS if kind == "all" else (kind,):
        fields = {**COMMON, **SHAPES[name]}
        blocks.append(shape_block(f"kind {name}", fields, {"id", "kind", "area"}))
        pending.extend(nested(form) for form in fields.values())
        while pending:
            shape = pending.pop(0)
            if shape and shape not in shown:
                shown.add(shape)
                blocks.append(shape_block(f"shape {shape}", SHAPES[shape], REQUIRED.get(shape, set())))
                pending.extend(nested(form) for form in SHAPES[shape].values())
    return "".join(blocks)


def impact_view(snapshot: Snapshot, address: str) -> str | None:
    """Reasons say why an entry exists; impact says what depends on it. None when the entry is absent."""
    entry = snapshot.entries.get(address)
    if entry is None:
        return None
    raw = entry.data.get("because")
    reasons = sorted(entry.strings("because")) + (["unknown"] if raw is not None and not is_known(raw) else [])
    grounds: set[str] = set()
    referenced: set[str] = set()
    for source, _subject, link in live_references(snapshot):
        if link.target.partition("#")[0] != address:
            continue
        direct = link.role == "reason" and link.field_path.partition("[")[0] == "because"
        if direct and link.target == address and entry.text("kind") in {"pain", "decision"}:
            grounds.add(source)
        else:
            referenced.add(f"{source} ({link.field_path})")
    return (
        section("reasons", reasons)
        + "impact:\n"
        + section("grounds", sorted(grounds), indent="  ")
        + section("referenced by", sorted(referenced), indent="  ")
    )


def diff_view(before: Snapshot, after: Snapshot) -> str:
    """Added, removed and changed entries from `before` to `after`; changed names the top-level fields, compared by typed literal."""
    old = {address: record_data(entry) for address, entry in before.entries.items()}
    new = {address: record_data(entry) for address, entry in after.entries.items()}
    changed = [
        f"{address}: " + ", ".join(sorted(key for key in {*old[address], *new[address]} if not same_field(old[address], new[address], key)))
        for address in sorted(old.keys() & new.keys())
        if not same_literal(old[address], new[address])
    ]
    added, removed = sorted(new.keys() - old.keys()), sorted(old.keys() - new.keys())
    if not (added or removed or changed):
        return "no differences in entries (answers and history are not compared)\n"
    return section("added", added) + section("removed", removed) + section("changed", changed)


def same_field(left: dict[str, Value], right: dict[str, Value], key: str) -> bool:
    return (key in left) == (key in right) and same_literal(left.get(key), right.get(key))
