"""What a put refuses in the options it writes, so no later step finds the gap: every option carries its `decided` line from its
put, so `reply`, the board and `answer` never leave an answer unstated; an option that sets an entry whose kind owes a reason
(a goal: `requires` along `because`) gives that `because` in the same option, the pain or `[unknown]`.

The options a put writes: an option record, the options inline in a decision record, every option of a decision the put adds,
and every option of a decision whose proposal it writes (the owner is about to be asked). Options of an answered decision the
put does not touch stay as they are: never rewritten here.

Built here: decision software/writes/decision/answer-needs-decided.
Built here: decision software/writes/decision/goal-reason-in-option.
"""

lazy from collections.abc import Iterable, Mapping

from ogy.astoday import refused as as_today
from ogy.model import parse_address
from ogy.optionpairs import refused as twins
from ogy.settle import decisions, settling_of
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot

type Record = tuple[Address, Mapping[str, object], bool]  # address, fields given, is new


def written(snapshot: Snapshot, records: Iterable[Record]) -> set[Address]:
    """The options a put writes, as the snapshot after it holds them."""
    names = settling_of(snapshot)
    kind = snapshot.ontology.settling_kind()
    if names is None or kind is None:
        return set()
    inline = snapshot.ontology.get(names.option)
    key = inline.key if inline and inline.key else "options"
    found: set[Address] = set()
    whole: set[Address] = set()
    for address, fields, new in records:
        if address.kind == names.option:
            found.add(address)
        elif address.kind == names.proposal and (parent := address.parent()) is not None:
            whole.add(parent)
        elif address.kind == kind.kind:
            options = fields.get(key)
            found |= {address.part(names.option, str(name)) for name in options} if isinstance(options, Mapping) else set()
            whole |= {address} if new or names.proposal in fields else set()
    for decision in decisions(snapshot):
        if decision.address in whole:
            found |= {decision.address.part(names.option, name) for name in decision.options}
    return {address for address in found if address in snapshot.entries}


def owes_reason(snapshot: Snapshot, kind: str) -> bool:
    """A kind whose entry owes its reason: one of its requirements goes along `because`."""
    because, found = snapshot.ontology.roles.because, snapshot.ontology.get(kind)
    return found is not None and any(need.path[:1] == (because,) for need in found.requires)


def reasonless(snapshot: Snapshot, option: Address) -> list[str]:
    """The addresses the option gives fields to without the `because` their kind owes."""
    names, because = settling_of(snapshot), snapshot.ontology.roles.because
    entry = snapshot.entries.get(option)
    sets = entry.fields.get(names.sets) if entry and names else None
    found: list[str] = []
    for text, given in sorted(sets.items()) if isinstance(sets, Mapping) else []:
        target = parse_address(str(text), snapshot.ontology)
        settling = snapshot.ontology.settling_kind()
        if settling is not None and target is not None and target.kind == settling.kind:
            continue  # an answer that sets a decision is its reason (`or_set` of its `requires`); a `because` to it would say it twice
        if target is not None and isinstance(given, Mapping) and because not in given and owes_reason(snapshot, target.kind):
            found.append(str(text))
    return found


def gaps(snapshot: Snapshot, records: Iterable[Record]) -> list[str]:
    """Why the put is refused: each option it writes with no `decided`, that sets an entry without the reason it owes, or that
    does what another option of its decision does (`ogy.optionpairs`), or that keeps things as they are but names or sets
    otherwise (`ogy.astoday`)."""
    names = settling_of(snapshot)
    if names is None:
        return []
    options = sorted(written(snapshot, records))
    problems: list[str] = [*twins(snapshot, options), *as_today(snapshot, options)]
    for option in options:
        if names.decided and not snapshot.entries[option].text(names.decided):
            problems.append(
                f"{option} has no `{names.decided}`: every option carries its one line from its put, the question and this answer "
                "fused, so an answer is never left unstated"
            )
        problems += [
            f"{option} sets {text} without its `{snapshot.ontology.roles.because}`: give it in the same option (the pain it "
            "relieves, or [unknown] when nobody said)"
            for text in reasonless(snapshot, option)
        ]
    return problems


REASON_OUTSIDE = "reason outside option"


def reasons_owed(snapshot: Snapshot) -> list[tuple[str, str, str]]:
    """(decision, status, note) for each option written before this rule that sets an entry without the reason it owes: work,
    never a finding, since the fix asks the owner again (a changed option outdates its `decided` line)."""
    names = settling_of(snapshot)
    if names is None:
        return []
    found: list[tuple[str, str, str]] = []
    for decision in decisions(snapshot):
        for key in sorted(decision.options):
            if missing := reasonless(snapshot, decision.address.part(names.option, key)):
                note = f"option {key} sets {', '.join(missing)} without its because: ask again with an option that gives it"
                found.append((str(decision.address), REASON_OUTSIDE, note))
    return found
