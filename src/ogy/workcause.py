"""`ogy work` for a person, by type (discover, design, build: decision software/cli/decision/work-types), then by cause: the
decision that set the entry (or one of its parents), else the one it cites with `because`, then what its flow realizes (the
container's `flow.group` link). Display only: nothing routes on it, and the agents' table stays flat.

Built here: decision software/cli/decision/work-by-cause, decision product/inspection/decision/work-classes.
"""

lazy from collections.abc import Iterable

from ogy.brief import why_fields
from ogy.kindinput import Track
from ogy.kinds import where
from ogy.receipts import Status, Work
from ogy.settle import Decision, decision_of, decisions
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot

type Group = tuple[str, str, list[Work]]  # decision, what the flow realizes ("" for none), the work under them
type Typed = tuple[str, list[Group]]  # a type of work and its groups

TYPES = ("discover", "design", "build")  # in order: the why, the description's gaps, what to implement or prove
CLASSES = {"discover": "knowledge base", "design": "knowledge base", "build": "build"}  # who does it: ogy writes, or code
BUILD = frozenset(
    {
        Status.UNBUILT,
        Status.CHANGED,
        Status.RECHECK,
        Status.REMOVED,
        Status.CODE_CHANGED,
        Status.DOC_CHANGED,
        Status.UNDECLARED,
        Status.CODE_GONE,
        Status.CODE_MOVED,
        Status.CODE_SEVERAL,
        Status.NOT_RECORDED,
        Status.UNCITED_RECEIPT,
    }
)


def _lineage(address: Address) -> Iterable[Address]:
    at: Address | None = address
    while at is not None:
        yield at
        at = at.parent()


def _decision(snapshot: Snapshot, found: list[Decision], address: Address) -> str:
    """The decision that sets the entry or a parent; with none, the first decision the entry or a parent cites with because
    (decision software/cli/decision/work-cause-reads-because)."""
    setting = next((str(decision.address) for at in _lineage(address) if (decision := decision_of(found, at)) is not None), "")
    kind, because = snapshot.ontology.settling_kind(), snapshot.ontology.declared.roles.because
    if setting or kind is None or because is None:
        return setting
    cited = (sorted(target for target in snapshot.links.forward(at, because) if target.kind == kind.kind) for at in _lineage(address))
    return next((str(targets[0]) for targets in cited if targets), "")


def _realized(snapshot: Snapshot, address: Address) -> str:
    top = list(_lineage(address))[-1]
    flow = snapshot.kind_of(top).flow if top in snapshot.entries else None
    targets: list[Address] = sorted(snapshot.links.forward(top, flow.group)) if flow is not None and flow.group is not None else []
    return str(targets[0]) if targets else ""


def work_type(snapshot: Snapshot, item: Work) -> str:
    """build: described, to implement or prove (the built record's statuses, but not those of a reason kind: design); discover: the unmet
    rule looks up a why link (`because`, or a flow's group link such as `realizes`): the reason above is missing;
    design: any other gap, below (decision software/cli/decision/work-types, type-from-rule)."""
    address = snapshot.resolve(item.address)
    if item.status in BUILD:
        # a reason (pain, goal, capability) builds nothing: what moved is re-read by a mind, which is the description's work
        reason = address is not None and address in snapshot.entries and snapshot.kind_of(address).tracked is Track.REASON
        return "design" if reason and item.status in (Status.UNBUILT, Status.CHANGED, Status.RECHECK) else "build"
    if address is None or address not in snapshot.entries:
        return "design"
    why = why_fields(snapshot)  # the same set the brief walks up by
    need = next((need for need in snapshot.kind_of(address).requires if str(need.status) == str(item.status)), None)
    return "discover" if need is not None and need.path and where(need.path[0])[0] in why else "design"


def work_class(snapshot: Snapshot, item: Work) -> str:
    """knowledge base: the why or the description owes it, done with ogy; build: the software owes it, done in code and tests
    (decision product/inspection/decision/work-classes, answered two-classes)."""
    return CLASSES[work_type(snapshot, item)]


def typed(snapshot: Snapshot, work: list[Work]) -> list[Typed]:
    """The work by type: every item under its own type. An entry with items of two types shows in both: nothing it owes is hidden
    behind another item."""
    kinds = [(item, work_type(snapshot, item)) for item in work]
    found = [(name, [item for item, kind in kinds if kind == name]) for name in TYPES]
    return [(name, grouped(snapshot, items)) for name, items in found if items]


def grouped(snapshot: Snapshot, work: list[Work]) -> list[Group]:
    """The work by cause, decisions in address order and work with no decision last; within each, by what is realized."""
    found, groups = decisions(snapshot), dict[tuple[str, str], list[Work]]()
    for item in work:
        address = snapshot.resolve(item.address)
        key = (_decision(snapshot, found, address), _realized(snapshot, address)) if address is not None else ("", "")
        groups.setdefault(key, []).append(item)
    return [
        (decision, realized, items)
        for (decision, realized), items in sorted(
            groups.items(), key=lambda pair: (pair[0][0] == "", pair[0][0], pair[0][1] == "", pair[0][1])
        )
    ]
