"""Builder show views: opening context, generated schemas, reverse impact and snapshot differences."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.v3.checks import check
from ogy.v3.data import active_links
from ogy.v3.model import COMMON, KINDS, REQUIRED, SHAPES, literal_data, record_data
from ogy.v3.work import computed_work

if TYPE_CHECKING:
    from ogy.v3.snapshot import Snapshot


def section(title: str, lines: list[str], *, indent: str = "") -> str:
    return f"{indent}{title}:\n" + "".join(f"{indent}  {line}\n" for line in lines or ["none"])


def context_view(snapshot: Snapshot) -> str:
    """The constitution, the glossary and the work counts: what a builder needs before reading anything else."""
    address = snapshot.context.constitution
    entry = snapshot.entries.get(address)
    terms = [f"{name}: {entry.text('says')}" for name, entry in sorted(snapshot.entries.items()) if entry.text("kind") == "term"]
    counts = computed_work(snapshot, check(snapshot)).counts
    return (
        f"constitution: {address}\n  {entry.text('says') if entry else 'not present'}\n"
        + section("glossary", terms)
        + "work: "
        + ", ".join(f"{status}: {count}" for status, count in counts.items())
        + "\n"
    )


def nested(form: object) -> str | None:
    name = str(form).split(":")[-1]
    return name if name in SHAPES and not name.islower() else None


def shape_block(title: str, fields: dict[str, object], required: set[str]) -> str:
    lines = [f"{key}: {form}" for key, form in fields.items()]
    if required:
        lines.append("required: " + ", ".join(sorted(required)))
    return section(title, lines)


def schema_view(kind: str | None) -> str | None:
    """Generated from the schema tables, never typed twice; None for an unknown kind."""
    if kind is not None and kind not in KINDS:
        return None
    blocks, pending, shown = [], [], set()
    for name in (kind,) if kind else KINDS:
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
    grounds, referenced = set(), set()
    for subject, link in active_links(snapshot):
        if link.target.partition("#")[0] != address:
            continue
        source = subject.partition("#")[0]
        if link.role == "reason":
            grounds.add(source)
        else:
            referenced.add(f"{source} ({link.field_path})")
    return (
        section("reasons", sorted(entry.strings("because")))
        + "impact:\n"
        + section("grounds", sorted(grounds), indent="  ")
        + section("referenced by", sorted(referenced), indent="  ")
    )


def diff_view(before: Snapshot, after: Snapshot) -> str:
    """Added, removed and changed entries from `before` to `after`; changed names the top-level fields."""
    data = {
        side: {address: literal_data(record_data(entry)) for address, entry in snapshot.entries.items()}
        for side, snapshot in (("before", before), ("after", after))
    }
    old, new = data["before"], data["after"]
    changed = [
        f"{address}: " + ", ".join(sorted(key for key in {*old[address], *new[address]} if old[address].get(key) != new[address].get(key)))
        for address in sorted(old.keys() & new.keys())
        if old[address] != new[address]
    ]
    added, removed = sorted(new.keys() - old.keys()), sorted(old.keys() - new.keys())
    if not (added or removed or changed):
        return "no differences\n"
    return section("added", added) + section("removed", removed) + section("changed", changed)
