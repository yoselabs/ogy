"""What a resolve takes back. The owner is asked about each change (decision/resolve-discarded-line-touches-other-entry), so a
resolve sets aside only what a kept change disputes, or what an answer it names had written."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, NamedTuple

from ogy.entries.fields import Path, changed_values, prescribed_fields, same_field_changed
from ogy.entries.model import record_data
from ogy.entries.values import Unresolved, Value, is_missing, same_literal
from ogy.events.history_chain import ancestry
from ogy.events.set_aside import order

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Mapping

    from ogy.entries.model import Record

    Version = Callable[[str, str], Value]  # (entry address, fingerprint) -> that version
    Holds = Callable[[str, str], dict[Path, Value]]  # (answer event, entry address) -> the fields its option holds there


class Change(NamedTuple):
    """One field a set-aside event wrote that the kept versions do not have."""

    target: str
    path: Path
    old: Value
    new: Value
    key: str

    def words(self) -> str:
        return f"{self.target} {'.'.join(self.path)}: from {shown(self.old)} to {shown(self.new)}"


def shown(value: Value) -> str:
    return "nothing" if is_missing(value) else json.dumps(value, ensure_ascii=False)


def version_of(event: Record, target: str, side: str, version: Version) -> Value:
    ref = event.child(side).value(target)
    return version(target, ref) if isinstance(ref, str) else Unresolved.MISSING


def written(event: Record, target: str, version: Version) -> tuple[Value, dict[Path, Value]]:
    """The version `event` started from and each field it changed there."""
    before = version_of(event, target, "before", version)
    return before, changed_values(before, version_of(event, target, "after", version))


def set_aside_changes(events: Mapping[str, Record], discarded: Collection[str], kept: Mapping[str, str], version: Version) -> list[Change]:
    """Every field the discarded events wrote whose value the kept version of the entry does not have, oldest first."""
    parents = order(events)
    found = []
    for key in sorted(discarded, key=lambda name: (len(ancestry(parents, name)), name)):
        event = events[key]
        for target in sorted(event.child("before").data):
            if target not in kept:
                continue
            before, changes = written(event, target, version)
            old = dict(prescribed_fields(before))
            now = dict(prescribed_fields(version(target, kept[target])))
            lost = {path: new for path, new in changes.items() if not same_literal(now.get(path, Unresolved.MISSING), new)}
            # A mapping is named by its members; alone it is a field of its own.
            found.extend(
                Change(target, path, old.get(path, Unresolved.MISSING), new, key)
                for path, new in sorted(lost.items())
                if not (new == {} and any(other != path and other[: len(path)] == path for other in lost))
            )
    return found


def undisputed(events: Mapping[str, Record], changes: list[Change], keep: str, *, version: Version, holds: Holds) -> list[Change]:
    """The changes of an edit that no counted event which never saw it touches: setting the line aside would lose them unasked."""
    parents = order(events)
    counted = ancestry(parents, keep)

    def disputed(change: Change) -> bool:
        seen = ancestry(parents, change.key)
        for other in counted - seen:
            event = events[other]
            if change.key in ancestry(parents, other) or change.target not in event.child("before").data:
                continue
            touched = written(event, change.target, version)[1]
            if event.text("operation") == "answer" and event.text("condition") != "pending":
                touched |= holds(other, change.target)
            if same_field_changed({change.path: change.new}, touched):
                return True
        return False

    return [change for change in changes if events[change.key].text("operation") != "answer" and not disputed(change)]


def rewritten(before: Mapping[str, Record], after: Mapping[str, Record], targets: list[str]) -> list[Change]:
    """Each field of `targets` whose value in the file the resolve changed."""
    found = []
    for target in targets:
        old, new = (record_data(side[target]) if target in side else Unresolved.MISSING for side in (before, after))
        changes = changed_values(old, new)
        held = dict(prescribed_fields(old))
        # An empty mapping is no value: its members are named where they change.
        found.extend(
            Change(target, path, held.get(path, Unresolved.MISSING), value, "")
            for path, value in sorted(changes.items())
            if not all(is_missing(side) or side == {} for side in (held.get(path, Unresolved.MISSING), value))
        )
    return found
