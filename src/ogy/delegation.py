"""What a delegation covers: the option a person chose in the delegating decision names, in `delegates`, the decisions and the
areas whose questions an agent may answer under it. `ogy answer --delegated <d>` is refused unless d's answer in force is a
person's and its option's `delegates` holds the decision answered, or the area it lives in. A delegation given before the
field existed names no scope: it is work on the delegating decision (`unscoped`), never a finding, and an agent's answer
under it is refused until the owner scopes it.

Built here: decision product/review/decision/delegation-is-checked.
"""

from ogy.kinds import Shape
from ogy.settle import Decision, decisions
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot

UNSCOPED = "unscoped"


def _scope(snapshot: Snapshot, delegating: Decision) -> list[str] | None:
    """The `delegates` of the option the person's answer in force chose; None when it names none (or the kind has no field)."""
    name, newest = delegating.names.delegates, delegating.newest
    if name is None or newest is None:
        return None
    option = snapshot.entries.get(delegating.address.part(delegating.names.option, newest.chose))
    given = option.fields.get(name) if option is not None else None
    return [str(item) for item in given] if isinstance(given, list) and given else None


def _area_entry(snapshot: Snapshot, address: Address) -> str:
    """The address of the area entry of the folder the decision lives in (`product/review/area/review`)."""
    kind = next((name for name, item in snapshot.ontology.kinds.items() if item.every_area and item.shape is Shape.SINGLE), "area")
    return f"{address.home}/{kind}/{address.area}"


def refused(snapshot: Snapshot, delegated: str, decision: str) -> list[str]:
    """Why an agent may not answer `decision` under the delegation `delegated` (empty: it may)."""
    found = next((item for item in decisions(snapshot) if str(item.address) == delegated), None)
    target = next((item for item in decisions(snapshot) if str(item.address) == decision), None)
    if found is None or target is None or found.names.delegates is None:
        return []
    scope = _scope(snapshot, found)
    field = found.names.delegates
    if scope is None:
        why = f"{delegated} names no scope: its chosen option has no `{field}`, the decisions and areas it lets an agent answer"
        return [f"{why}; the owner scopes it (a proposal for the owner, `ogy work` lists it as unscoped)"]
    if decision in scope or _area_entry(snapshot, target.address) in scope:
        return []
    return [f"{delegated} delegates {', '.join(scope)}; {decision} is none of them, nor in their areas: the owner answers it"]


def _count(number: int) -> str:
    return f"{number} delegated answer rests" if number == 1 else f"{number} delegated answers rest"


def unscoped(snapshot: Snapshot) -> list[tuple[str, str, str]]:
    """(address, status, note) of each delegating decision whose chosen option names no scope while answers rest on it."""
    found = decisions(snapshot)
    resting: dict[str, int] = {}
    for decision in found:
        for answer in decision.answers:
            if answer.delegated is not None:
                resting[str(answer.delegated)] = resting.get(str(answer.delegated), 0) + 1
    return [
        (
            str(decision.address),
            UNSCOPED,
            (
                f"{_count(resting[str(decision.address)])} on it and its chosen option names no `{decision.names.delegates}`: "
                "the owner names the decisions or areas it covers; until then an agent's answer under it is refused"
            ),
        )
        for decision in found
        if decision.names.delegates is not None and str(decision.address) in resting and _scope(snapshot, decision) is None
    ]
