"""`ogy check --base`: what an answer in force set changes only by a new answer or a re-ask. A chosen option whose `sets` differ
from the base, when no answer newer than the base's was given, is refused (`set-edited-no-answer`).

Built here: decision software/writes/decision/set-edited-with-no-answer.
"""

from ogy.model import Finding, Problem
from ogy.settle import Decision, Sets, decisions
lazy from ogy.snapshot import Snapshot

_ABSENT = object()


def _gives(sets: Sets, key: str) -> bool:
    return isinstance(sets, dict) and sets.get(key) is not None


def _changed(now: object, then: object, both: tuple[Snapshot, Snapshot], others: list[Sets]) -> list[str]:
    """The addresses an option's `sets` names whose effect differs (added, dropped or changed); an address that only moved
    (the old one gone from the snapshot, the new one not in the base, the same value) is no change (`ogy move`), and a `null`
    added for an entry neither side holds, that another option gives fields, is none (the writer's `uneven-options`)."""
    snapshot, base = both
    new: dict[str, object] = dict(now) if isinstance(now, dict) else {}
    old: dict[str, object] = dict(then) if isinstance(then, dict) else {}
    gone = {key: old[key] for key in old if key not in new and snapshot.resolve(key) is None}
    fresh = {key: new[key] for key in new if key not in old and base.resolve(key) is None}
    for key, value in gone.items():
        moved = next((other for other, seen in fresh.items() if value is not None and seen == value), None)
        if moved is not None:
            del fresh[moved]
            old = {k: v for k, v in old.items() if k != key}
            new = {k: v for k, v in new.items() if k != moved}

    def evened(key: str) -> bool:
        gained = key not in old and key in new and new[key] is None
        return gained and snapshot.resolve(key) is None and base.resolve(key) is None and any(_gives(other, key) for other in others)

    return sorted(key for key in {*new, *old} if new.get(key, _ABSENT) != old.get(key, _ABSENT) and not evened(key))


def _refusal(snapshot: Snapshot, base: Snapshot, decision: Decision, earlier: Decision) -> Finding | None:
    path = decision.entry.path
    newest, before = decision.newest, earlier.newest
    if newest is None or before is None or newest.at is None or before.at is None or newest.at > before.at:
        return None  # not answered, or answered again since the base
    option = newest.chose
    if option not in decision.options or option not in earlier.options:
        return None  # an unchosen option, or one the base never had, may be edited
    others = [sets for name, sets in decision.options.items() if name != option]
    fields = _changed(decision.options[option], earlier.options[option], (snapshot, base), others)
    if not fields:
        return None
    return Finding(
        Problem.SET_EDITED_NO_ANSWER,
        path,
        f"option {option} was chosen by an answer and its sets changed ({', '.join(fields)}) with no newer answer: "
        "ask again with a new option and a proposal",
        decision.address.part("option", option),
    )


def check_sets_edited(snapshot: Snapshot, base: Snapshot) -> list[Finding]:
    """Findings for every decision whose chosen option's `sets` differ from the base's with no answer newer than the base's."""
    old = {decision.address: decision for decision in decisions(base)}
    found = (
        _refusal(snapshot, base, decision, earlier)
        for decision in decisions(snapshot)
        if (earlier := old.get(decision.address)) is not None
    )
    return [item for item in found if item is not None]
