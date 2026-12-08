"""One work item's brief: `ogy work <address>` (decision software/cli/decision/work-brief, answered work-address).

Everything an agent reads before building one entry, computed and never stored: the entry and its work; what a change to it marks
(`ogy.marks`); the why above it, walked only up (its parents, and the why links: `because` and
each flow's group link such as `realizes`, the same set the work types use); the decisions that set the entry or anything above it;
and one hop around it by field, the links out of the entry and the links into it or its parents
(the interface that serves its step, the handler that performs
its row). The rules of its area that name nothing are not listed yet: which kind holds for its home is the kind-file change of bead ogy-2a0.
"""

from collections import deque
from dataclasses import dataclass

from ogy import built, evidence
from ogy.briefchange import OldText, Row, lead
from ogy.done import Done, Standing
from ogy.graph import PARENT, Edge, incoming, links_of
from ogy.links import UNKNOWN
from ogy.marks import caused, reach
from ogy.model import link_values
from ogy.reasons import decision_owes_reason
from ogy.settle import decided_line, decisions, decisions_of, settles
lazy from ogy.built import Line
lazy from ogy.model import Address
lazy from ogy.receipts import Work
lazy from ogy.snapshot import Snapshot

__all__ = ["Brief", "Row", "brief", "decision_story", "rows", "sentence", "story", "why_fields"]

MAX_OPEN = 5  # parts that are not current, listed under "done"
MAX_WHY = 6  # the nearest reasons a task's text names under why; the brief below lists them all
HOW_KINDS = ("rule", "interface")  # what a task's text names under how: the rules and interfaces the entry touches


@dataclass(frozen=True)
class Brief:
    address: Address
    work: tuple[Work, ...]  # the entry's rows in the work left
    above: tuple[Address, ...]  # nearest first
    decided_by: tuple[Address, ...]  # the decisions that set the entry or anything above it
    links_out: tuple[Edge, ...]
    linked_from: tuple[Edge, ...]
    proof: tuple[str, ...]
    built: Line | None
    lead: tuple[Row, ...] = ()  # what changed, what it marks and what clears it, when the entry has a change on it (`ogy.briefchange`)
    done: Done | None = None  # the entry rolled up over built lines (`ogy.done`)


def why_fields(snapshot: Snapshot) -> set[str]:
    """The links that point up to a reason: `because`, and each flow's group link (`realizes`)."""
    kinds = snapshot.ontology.kinds.values()
    return {snapshot.ontology.roles.because} | {kind.flow.group for kind in kinds if kind.flow and kind.flow.group}


def _above(snapshot: Snapshot, address: Address) -> list[Address]:
    why, seen, found = why_fields(snapshot), {address}, list[Address]()
    queue = deque([address])
    while queue:
        for edge in links_of(snapshot, queue.popleft()):
            if (edge.field == PARENT or edge.field in why) and edge.address not in seen:
                seen.add(edge.address)
                found.append(edge.address)
                queue.append(edge.address)
    return found


def _lineage(address: Address) -> list[Address]:
    out: list[Address] = []
    at: Address | None = address
    while at is not None:
        out.append(at)
        at = at.parent()
    return out


def brief(
    snapshot: Snapshot,
    address: Address,
    work: list[Work],
    record: dict[str, Line],
    *,
    read: evidence.Read | None,
    old_text: OldText | None,
    every: list[Work] | None = None,
) -> Brief:
    above = _above(snapshot, address)
    found = decisions(snapshot)
    setting = {decision.address for at in (address, *above) for decision in decisions_of(found, at)}
    why = why_fields(snapshot)
    out = tuple(edge for edge in links_of(snapshot, address) if edge.field != PARENT and edge.field not in why)
    back = incoming(snapshot)
    into = tuple(
        Edge(edge.field, edge.address)
        for at in _lineage(address)
        if at in back
        for edge in back[at]
        if edge.field != PARENT and edge.address not in above and not str(edge.address).startswith(str(address) + "/")
    )
    proof = snapshot.entries[address].fields.get(snapshot.ontology.roles.proof)
    return Brief(
        address,
        tuple(item for item in work if item.address == str(address)),
        tuple(above),
        tuple(sorted(setting)),
        out,
        tuple(dict.fromkeys(into)),
        tuple(proof) if isinstance(proof, list) else (),
        record.get(str(address)),
        tuple(lead(snapshot, record, address, work, read=read, old_text=old_text)),
        Standing(snapshot, record, work if every is None else every).of(address),
    )


def sentence(snapshot: Snapshot, address: Address) -> str:
    """What the entry says: an answered decision's `decided` line, else its kind's sentence field, else its title."""
    entry, kind = snapshot.entries.get(address), snapshot.kind_of(address)
    if entry is None:
        return ""
    if line := decided_line(snapshot, address):
        return line
    for name in (kind.sentence, snapshot.ontology.roles.title):
        if name and isinstance(value := entry.fields.get(name), str):
            return value
    return ""


def rows(snapshot: Snapshot, found: Brief, record: dict[str, Line]) -> list[Row]:
    """The brief as rows, in the order a reader takes them: the entry, its work, the why above, the decisions, one hop around,
    its proof and its built line."""

    def say(address: Address) -> str:
        return sentence(snapshot, address)

    head: list[Row] = [("entry", snapshot.kind_of(found.address).kind, str(found.address), say(found.address))]
    work = [("work", str(item.status), item.address, item.note) for item in found.work]
    marks = reach(snapshot, found.address)
    # a hand item lists the rechecks its change caused (decision product/inspection/decision/recheck-is-a-task); an entry with no
    # work says what a change to it would mark
    made = caused(snapshot, record, found.address).rechecks if found.work else marks.rechecks
    marked = (
        [("marks", "", "", marks.says(hand=snapshot.tracked(found.address), rechecks=len(made)))]
        if made or (snapshot.tracked(found.address) and not found.work)
        else []
    )
    marked += [("marks", "recheck", str(m.address), f"reads {m.via}{', goes on' if m.carried else ''}") for m in made]
    marked += [("marks", "re-read", str(address), "follows from it") for address in marks.followers]
    why = [("why", snapshot.kind_of(address).kind, str(address), say(address)) for address in found.above]
    decided = [("decided by", snapshot.kind_of(address).kind, str(address), say(address)) for address in found.decided_by]
    out = [("links out", edge.field, str(edge.address), say(edge.address)) for edge in found.links_out]
    into = [("linked from", edge.field, str(edge.address), say(edge.address)) for edge in found.linked_from]
    proof = [("proof", "", item, "") for item in found.proof]
    parts = snapshot.parts(found.address)
    moved: list[str] = built.moved(found.built, parts) if found.built else []
    state = "= now" if not moved else f"moved: {', '.join(moved)}"
    line = [("built", found.built.how, parts.digest(), state) if found.built else ("built", "", "no line", "")]
    done = [("done", "yes" if found.done.done else "no", "", found.done.says)] if found.done and found.done.parts > 1 else []
    if found.done and found.done.parts > 1:
        done += [("done", "open", str(at), why) for at, why in found.done.open[:MAX_OPEN]]
        if len(found.done.open) > MAX_OPEN:
            done.append(("done", "open", "", f"and {len(found.done.open) - MAX_OPEN} more not current"))
    first = [*found.lead, *marked, *work] if found.lead else [*work, *marked]  # a change opens the brief; the rest is today's
    return [*head, *first, *done, *why, *decided, *out, *into, *proof, *line]


def _answered(snapshot: Snapshot, address: Address) -> str | None:
    """A decision's decided line with when and by whom it was answered; None for an entry that is no decision."""
    found = next((item for item in decisions(snapshot) if item.address == address), None)
    if found is None:
        return None
    answer = found.newest
    if answer is None or answer.at is None:
        return f"{sentence(snapshot, address)} (not answered)"
    return f"{sentence(snapshot, address)} (answered {answer.at:%Y-%m-%d} by {answer.who}: {answer.said})"


def _why(snapshot: Snapshot, address: Address) -> list[Row]:
    """The reasons a task names: the entry's own direct reasons and the decisions that set it first (never cut by the cap), then the
    reasons above those decisions, then those above the entry, nearest first; deduped and capped at MAX_WHY. With none, one row naming
    the gap in the knowledge base."""
    found, above = decisions(snapshot), _above(snapshot, address)
    why = why_fields(snapshot)
    direct = [edge.address for edge in links_of(snapshot, address) if edge.field == PARENT or edge.field in why]
    own = [d.address for d in decisions_of(found, address)]
    near = [d.address for at in above for d in decisions_of(found, at)]
    first = list(dict.fromkeys([*direct, *own]))
    rest = [at for decision in (*own, *near) for at in (decision, *_above(snapshot, decision))]
    rest = [at for at in dict.fromkeys([*rest, *above]) if at not in first and at != address]
    reasons = [*first, *rest[: max(0, MAX_WHY - len(first))]]
    rows_: list[Row] = [("why", snapshot.kind_of(at).kind, str(at), sentence(snapshot, at)) for at in reasons if at != address]
    if decision_owes_reason(
        snapshot, address
    ):  # a decision's reason is its `because`: a parent above it is no reason (the `no-reason` row)
        return [("why", "", "", f"no reason recorded: {address} has no `because` naming a principle, decision or pain"), *rows_]
    if not rows_ and UNKNOWN in link_values(snapshot.entries[address].fields.get(snapshot.ontology.roles.because)):
        return [("why", "", "", f"reason owed: {address} carries `because: [unknown]` until the reason is found")]
    links = ", ".join(f"`{name}`" for name in sorted(why_fields(snapshot)))
    return rows_ or [("why", "", "", f"no reason recorded: {address} has no {links} or parent link")]


def story(snapshot: Snapshot, found: Brief) -> list[Row]:
    """The head of a task's text (rule product/inspection/rule/task-text-carries-the-work): what the task achieves (the entry and
    its work), why (the nearest reasons above it), how (the rules and interfaces it touches), when (the decision that set it and the
    answer, with its date). Rows of part what, why, how and when."""
    kind = snapshot.kind_of
    rows_: list[Row] = [("what", "", str(found.address), sentence(snapshot, found.address))]
    rows_ += [("what", str(item.status), item.address, item.note) for item in found.work]
    rows_ += _why(snapshot, found.address)
    touched = dict.fromkeys(edge.address for edge in (*found.links_out, *found.linked_from))
    rows_ += [("how", kind(at).kind, str(at), sentence(snapshot, at)) for at in touched if kind(at).kind in HOW_KINDS]
    for at in dict.fromkeys((*found.decided_by, found.address)):
        if (said := _answered(snapshot, at)) is not None:
            rows_.append(("when", "decision", str(at), said))
    return rows_


def decision_story(snapshot: Snapshot, address: Address) -> list[Row]:
    """The same head for the task an answered decision names: the decided line, the reasons above the decision, the entries its
    answer sets, and the answer."""
    kind = snapshot.kind_of
    found = next((item for item in decisions(snapshot) if item.address == address), None)
    force = found.in_force if found else None
    chosen = snapshot.resolve(str(address.part(found.names.option, force.option))) if found and force else None
    says = decided_line(snapshot, address) or (sentence(snapshot, chosen) if chosen else "") or sentence(snapshot, address)
    rows_: list[Row] = [("what", "", str(address), says)]
    rows_ += _why(snapshot, address)
    if found is not None:
        rows_ += [
            ("how", kind(at).kind, str(at), sentence(snapshot, at)) for text in sorted(settles(found)[0]) if (at := snapshot.resolve(text))
        ]
    return [*rows_, ("when", "decision", str(address), _answered(snapshot, address) or "")]
