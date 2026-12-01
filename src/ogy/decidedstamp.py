"""An option's `decided` line carries ogy's hash of the decision's question, the option's label and its sets, stamped when the
line is written; a line whose hash no longer matches is `outdated-decided` (decision software/checks/decision/outdated-decided,
answered stamped). Agents never write the hash.

Built here: decision software/checks/decision/outdated-decided.
"""

from collections.abc import Iterable, Mapping

from content_digest import digest

from ogy.model import Address, Finding, Problem
from ogy.settle import decisions, settling_of
lazy from ogy.edit import Editor
lazy from ogy.snapshot import Snapshot
lazy from ogy.source import Source


def decided_print(snapshot: Snapshot, option: Address) -> str | None:
    """The hash a `decided` line answers to: the question, the option's label and its sets."""
    names = settling_of(snapshot)
    owner = option.parent()
    entry = snapshot.entries.get(option)
    parent = snapshot.entries.get(owner) if owner is not None else None
    if names is None or entry is None or parent is None:
        return None
    sentence = snapshot.kind_of(option).sentence
    question = snapshot.kind_of(parent.address).sentence
    return digest(
        {
            "question": parent.fields.get(question) if question else None,
            "label": entry.fields.get(sentence) if sentence else None,
            "sets": entry.fields.get(names.sets),
        },
        length=12,
    )


def restamp(editor: Editor, before: Snapshot, given: frozenset[Address] = frozenset()) -> None:
    """Stamp every option whose `decided` the write changed or gave (`given`: the same line given again confirms it for the
    question as it is now), or that has a line and no stamp yet."""
    after = editor.snapshot()
    names = settling_of(after)
    if names is None or not names.decided or not names.decided_of:
        return
    for address, entry in sorted(after.entries.items()):
        if address.kind != names.option or not (line := entry.text(names.decided)):
            continue
        old = before.entries.get(address)
        if address not in given and old is not None and old.text(names.decided) == line and old.text(names.decided_of):
            continue
        if (stamp := decided_print(after, address)) is not None and entry.text(names.decided_of) != stamp:
            editor.update(address, {names.decided_of: stamp})


def carried_stamp(before: Snapshot, after: Snapshot, was: Address, now: Address) -> tuple[str, str] | None:
    """A move or a migration renames addresses only: a stamp current before stays current, restamped on the new addresses."""
    names = settling_of(after)
    old = before.entries.get(was)
    if names is None or not names.decided_of or old is None or not old.text(names.decided_of):
        return None
    if old.text(names.decided_of) != decided_print(before, was) or (stamp := decided_print(after, now)) is None:
        return None
    return names.decided_of, stamp


def given_lines(records: Iterable[tuple[Address, Mapping[str, object]]], snapshot: Snapshot) -> frozenset[Address]:
    """The options whose `decided` a write's records give, on the option or inline in its decision's options."""
    names = settling_of(snapshot)
    if names is None or not names.decided:
        return frozenset()
    found: set[Address] = set()
    for address, fields in records:
        if address.kind == names.option and names.decided in fields:
            found.add(address)
        inline = fields.get("options")
        if isinstance(inline, Mapping):
            found |= {
                address.part(names.option, str(key)) for key, item in inline.items() if isinstance(item, Mapping) and names.decided in item
            }
    return frozenset(found)


def refuse_hand_stamps(records: list[tuple[Address, dict[str, object]]], snapshot: Snapshot) -> list[str]:
    """A record that gives the stamp itself, at the top or inline in a decision's options."""
    names = settling_of(snapshot)
    if names is None or not names.decided_of:
        return []
    found: list[str] = []
    for address, fields in records:
        inline = fields.get("options")
        nested: list[object] = list(inline.values()) if isinstance(inline, dict) else []
        given = [fields, *(item for item in nested if isinstance(item, dict))]
        if any(names.decided_of in item for item in given):
            found.append(f"{address}: {names.decided_of} is stamped by ogy when `{names.decided}` is written, never given")
    return found


def check_decided(snapshot: Snapshot, _source: Source | None = None) -> list[Finding]:
    """The chosen option's line answers to the decision as it is now."""
    names = settling_of(snapshot)
    if names is None or not names.decided or not names.decided_of:
        return []
    found: list[Finding] = []
    for decision in decisions(snapshot):
        force = decision.in_force
        if force is None or not force.by_answer:
            continue
        option = decision.address.part(names.option, force.option)
        entry = snapshot.entries.get(option)
        if entry is None or not entry.text(names.decided):
            continue
        if entry.text(names.decided_of) != decided_print(snapshot, option):
            detail = (
                f"the question, label or sets changed since {names.decided} was written: rewrite it "
                f"(ogy put {option} {names.decided}, or ogy answer --{names.decided})"
            )
            found.append(Finding(Problem.OUTDATED_DECIDED, entry.path, detail, option))
    return found
