"""Builder show views: opening context, generated schemas, reverse impact and snapshot differences."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.agreement import agreement_text
from ogy.assignments import answer_links, effective_answers, pending_answers, prescribed_links
from ogy.checks import check
from ogy.fingerprints import fingerprint
from ogy.graph import live_references
from ogy.kind_example import example_text
from ogy.model import KINDS, REQUIRED, SHAPES, record_data
from ogy.reasons import constitutional
from ogy.schema import IDENTITY, fields_of
from ogy.values import Value, is_known, same_literal
from ogy.work import computed_work

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping

    from ogy.links import Link
    from ogy.snapshot import Snapshot


def section(title: str, lines: list[str], *, indent: str = "") -> str:
    return f"{indent}{title}:\n" + "".join(f"{indent}  {line}\n" for line in lines or ["none"])


def context_view(snapshot: Snapshot) -> str:
    """The constitution, the glossary and the work counts: what a builder needs before reading anything else."""
    address = snapshot.context.constitution
    entry = snapshot.entries.get(address)
    terms = [
        f"{name}: {entry.text('says')}"
        + (f" (avoid: {', '.join(entry.strings('avoid'))})" if entry.strings("avoid") else "")
        + f"\n    Entry fingerprint: {fingerprint(record_data(entry))}"
        for name, entry in sorted(snapshot.entries.items())
        if entry.text("kind") == "term"
    ]
    chosen: dict[str, list[str]] = {}
    for answer in effective_answers(snapshot):
        chosen.setdefault(answer.decision, []).append(answer.option.text("label") or answer.option.text("id"))
    for answer in pending_answers(snapshot):
        chosen.setdefault(answer.decision, []).append("pending: " + (answer.option.text("label") or answer.option.text("id")))
    principles = [
        f"{name}: {entry.text('says')} ({'; '.join(sorted(chosen[name])) if name in chosen else 'unanswered'};"
        f" agreed by {agreement_text(snapshot, name)})"
        f"\n    Entry fingerprint: {fingerprint(record_data(entry))}"
        for name, entry in sorted(snapshot.entries.items())
        if constitutional(snapshot, entry)
    ]
    work = computed_work(snapshot, check(snapshot))
    return (
        f"constitution: {address}\n  {entry.text('says') if entry else 'not present'}\n"
        + (f"  Entry fingerprint: {fingerprint(record_data(entry))}\n" if entry else "")
        + section("principles", principles)
        + section("glossary", terms)
        + f"work (counts overlap): {work.counts_line()}\n"
    )


def nested(form: object) -> str | None:
    name = str(form).split(":")[-1]
    return name if name in SHAPES and not name.islower() else None


def shape_block(title: str, fields: Mapping[str, object], required: Collection[str]) -> str:
    suffix = f" (required: {', '.join(sorted(required))})" if required else ""
    return section(title + suffix, [f"{key}: {form}" for key, form in fields.items()])


def schema_view(kind: str) -> str:
    """Generated from the schema tables, never typed twice; `all` for every kind. One kind ends with an entry of it from the
    reference case. The caller validates the kind."""
    blocks: list[str] = []
    pending: list[str | None] = []
    shown: set[str] = set()
    for name in KINDS if kind == "all" else (kind,):
        fields = fields_of(name)
        blocks.append(shape_block(f"kind {name}", fields, IDENTITY))
        pending.extend(nested(form) for form in fields.values())
        while pending:
            shape = pending.pop(0)
            if shape and shape not in shown:
                shown.add(shape)
                blocks.append(shape_block(f"shape {shape}", SHAPES[shape], REQUIRED.get(shape, set())))
                pending.extend(nested(form) for form in SHAPES[shape].values())
    if kind != "all":
        blocks.append(example_text(kind))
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
    members = 0
    chosen = {(decision, link.field_path, link.target): option for decision, option, _subject, link in prescribed_links(snapshot)}
    chosen.update(
        {(answer.decision, link.field_path, link.target): answer.option.text("id") for answer, _local, link in answer_links(snapshot)}
    )
    for source, _subject, link in live_references(snapshot):
        if link.target.partition("#")[0] != address:
            continue
        direct = link.role == "reason" and link.field_path.partition("[")[0] == "because"
        if link.implicit_area:
            members += 1
        elif direct and link.target == address and entry.text("kind") in {"pain", "decision"}:
            grounds.add(source)
        else:
            referenced.add(f"{source} ({link.field_path}){option_mark(source, link, chosen)}")
    return (
        section("reasons", reasons)
        + "impact:\n  (direct references only)\n"
        + section("grounds", sorted(grounds), indent="  ")
        + section("referenced by", sorted(referenced), indent="  ")
        + (f"  implicit area members: {members}\n" if members else "")
    )


def option_mark(source: str, link: Link, chosen: Mapping[tuple[str, str, str], str]) -> str:
    """` [effective: id]` for a reference an answer's chosen option leaves live, ` [proposed: id]` for one in an unanswered option."""
    if option := chosen.get((source, link.field_path, link.target)):
        return f" [effective: {option}]"
    option = link.field_path.partition(".")[0].removeprefix("options/") if link.field_path.startswith("options/") else ""
    return f" [proposed: {option}]" if option else ""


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
    answers = answer_differences(before, after)
    if not (added or removed or changed or answers):
        return "no differences in entries or answers (other history is not compared)\n"
    entries = section("added", added) + section("removed", removed) + section("changed", changed) if added or removed or changed else ""
    return entries + answers


def answer_states(snapshot: Snapshot) -> dict[str, tuple[str, str]]:
    """Each recorded answer by its event id: what it chose, and whether it is effective or pending."""
    states = {answer.id: (f"{answer.decision} -> {answer.option.text('id')}", "effective") for answer in effective_answers(snapshot)}
    states.update({answer.id: (f"{answer.decision} -> {answer.option.text('id')}", "pending") for answer in pending_answers(snapshot)})
    return states


def answer_differences(before: Snapshot, after: Snapshot) -> str:
    """Answers recorded, taken out or moved between pending and effective; they live in history, not in entries."""
    old, new = answer_states(before), answer_states(after)
    blocks = {
        "added": [f"{key}: {new[key][0]} [{new[key][1]}]" for key in sorted(new.keys() - old.keys())],
        "removed": [f"{key}: {old[key][0]} [{old[key][1]}]" for key in sorted(old.keys() - new.keys())],
        "changed": [
            f"{key}: {new[key][0]} [{old[key][1]}] -> [{new[key][1]}]" for key in sorted(old.keys() & new.keys()) if old[key] != new[key]
        ],
    }
    return "".join(section(f"answers {title}", lines) for title, lines in blocks.items() if lines)


def same_field(left: dict[str, Value], right: dict[str, Value], key: str) -> bool:
    return (key in left) == (key in right) and same_literal(left.get(key), right.get(key))
