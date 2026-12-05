"""Whether a decision owes its reason: the one predicate the `no-reason` work row and the task text's Why gap line both read.

A decision's reason is its `because`, one or more principles, decisions or pains (rule software/ontology/rule/decision-names-its-reasons,
decision software/ontology/decision/decision-names-its-reasons); the requirement is the `requires` line of `decision.yml`.
"""

from ogy.requires import unmet
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot

NO_REASON = "no-reason"


def owes_reason(snapshot: Snapshot, address: Address) -> bool:
    """The entry's kind asks for a reason (`status: no-reason`) that it does not have."""
    return any(need.status == NO_REASON for need in unmet(snapshot, address, work=True))


def decision_owes_reason(snapshot: Snapshot, address: Address) -> bool:
    """A decision that owes its reason: the work row and the gap line of its task."""
    kind = snapshot.ontology.settling_kind()
    return kind is not None and address.kind == kind.kind and owes_reason(snapshot, address)
