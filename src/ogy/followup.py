"""A note that promises a follow-up names its decision: `ogy answer --note ... --follow <decision>` keeps the address on the
answer (`follow`), which may name a decision not written yet. `ogy dropped` lists an answer's note while it has no follow-up,
or while the decision it names does not exist; a move of that decision carries the link like any other.

Built here: decision software/writes/decision/note-follow-up.
"""

from ogy.model import parse_address
lazy from ogy.settle import Decision
lazy from ogy.snapshot import Snapshot


def refused(snapshot: Snapshot, follow: str | None, note: str | None) -> list[str]:
    """Why `--follow` may not be written: it names the decision a note promises, so it comes with the note, and it is the
    address of a decision (which may not exist yet)."""
    if follow is None:
        return []
    kind = snapshot.ontology.settling_kind()
    address = parse_address(follow, snapshot.ontology)
    if kind is None or kind.settling is None or kind.settling.follow is None:
        return ["--follow: this ontology's decision kind keeps no follow-up"]
    if not note:
        return ["--follow names the decision the answer's note promises: give the --note too"]
    if address is None or address.kind != kind.kind or address.parent() is not None:
        return [f"--follow {follow!r} is no address of a {kind.kind} (<layer>/<area>/{kind.kind}/<id>)"]
    return []


def open_note(snapshot: Snapshot, decision: Decision) -> bool:
    """An answer of the decision carries a note with no follow-up, or one whose decision does not exist yet."""
    return any(answer.note and (answer.follow is None or snapshot.resolve(answer.follow) is None) for answer in decision.answers)
