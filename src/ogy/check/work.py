"""Pure computed work: findings retain responsibility, claims and structured identity."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from ogy.check.approvals import current_content, matches
from ogy.check.reason_changes import reason_changes
from ogy.effective.agreement import subject_agreement
from ogy.effective.assignments import duplicate_answer_ids, effective_answers, effective_snapshot, pending_answers, prescriptions
from ogy.effective.candidates import proposal_options
from ogy.effective.postponement import not_yet_due, postponements
from ogy.entries.field_fills import bind_options
from ogy.entries.model import ShapeError
from ogy.entries.records import thaw_value
from ogy.entries.rules import Rule
from ogy.entries.values import is_known, same_literal

if TYPE_CHECKING:
    from ogy.effective.links import Finding
    from ogy.effective.postponement import Postponed
    from ogy.entries.model import EffectiveAnswer, Record, Value
    from ogy.storage.snapshot import Snapshot


class Status(StrEnum):
    HOLE = "hole"
    TO_ASK = "to ask"
    WAITING = "waiting"
    POSTPONED = "postponed"
    SETTLED = "settled"


@dataclass(frozen=True)
class WorkItem:
    subject: str
    labels: tuple[Status, ...]
    finding: Finding | None = None
    scope: str = ""
    note: str = ""

    @property
    def headline(self) -> Status | None:
        return next(iter(self.labels), None)

    def line(self, snapshot: Snapshot | None = None) -> str:
        labels = " / ".join("settled on this snapshot" if label == Status.SETTLED else label for label in self.labels)
        party = self.finding.responsible_party if self.finding else ""
        if party == "agent" and self.finding and self.finding.check in {"C4a", "C4b"}:
            party = "agent research"
        action = f" | {party}: {self.finding.next_action}" if self.finding else ""
        # A clash is said in words; the name of the rule behind it tells a person nothing.
        named = self.finding and self.finding.variant != Rule.HISTORY_FORK
        detail = f" | {self.finding.variant.value} {self.finding.field_path}" if self.finding and named else ""
        agreed = subject_agreement(snapshot, self.subject) if snapshot is not None else ""
        note = f" | {self.note}" if self.note else ""
        return f"{self.subject}: {labels or 'separate claim'}{detail}{action}{note}{agreed}"


@dataclass(frozen=True)
class WorkReport:
    items: tuple[WorkItem, ...]

    @property
    def counts(self) -> dict[Status, int]:
        return {status: sum(status in item.labels for item in self.items) for status in Status}

    @property
    def waiting(self) -> tuple[WorkItem, ...]:
        return tuple(item for item in self.items if Status.WAITING in item.labels)

    @property
    def owner_questions(self) -> tuple[WorkItem, ...]:
        return tuple(item for item in self.items if Status.TO_ASK in item.labels)

    @property
    def agent_repairs(self) -> tuple[WorkItem, ...]:
        return tuple(
            item for item in self.items if Status.HOLE in item.labels and item.finding and item.finding.responsible_party == "agent"
        )

    def counts_line(self) -> str:
        return ", ".join(f"{status}: {count}" for status, count in self.counts.items())

    def render(self, snapshot: Snapshot | None = None) -> str:
        lines = ["computed work (proposed; counts overlap)", self.counts_line()]
        lines.extend(item.line(snapshot) for item in self.items if item.labels)
        for name, items in (
            ("waiting", self.waiting),
            ("owner questions (to ask)", self.owner_questions),
            ("agent repairs", self.agent_repairs),
        ):
            lines.append(f"{name}:")
            lines.extend(f"  {item.line(snapshot)}" for item in items)
            if not items:
                lines.append("  none")
        return "\n".join(lines) + "\n"


def names_work(target: str, subject: str) -> bool:
    return subject == target or subject.startswith((target + "#", target + "/"))


def unresolved(finding: Finding) -> bool:
    return not (finding.hint or finding.accepted_by) and finding.category in {"structure", "approval", "integrity"}


def effects(option: Record) -> Value:
    """Compare a proposal with its effective answer without inferring label meaning."""
    return {
        "sets": thaw_value(option.sets()),
        "delegates": option.child("delegates").data,
        "accepts": option.value("accepts") if "accepts" in option.data else [],
    }


def proposal_matches(entry: Record, answer: EffectiveAnswer, supplied: Value = None) -> bool:
    try:
        options = bind_options(entry, supplied if isinstance(supplied, dict) else {})
    except ShapeError:
        options = entry.options()
    proposed = {option.text("id") for option in proposal_options(entry)}
    return any(
        option.text("id") in proposed
        and same_literal(option.value("id"), answer.option.value("id"))
        and same_literal(effects(option), effects(answer.option))
        for option in options
    )


def postponed_item(item: Postponed) -> WorkItem:
    """Until its date a postponed card is only listed; from then on it is asked again."""
    leaning = "" if item.option else ", no option named"
    label, note = Status.POSTPONED, f"until {item.until}{leaning}"
    if item.due:
        since = f"postponed until {item.until}{leaning}, which has come" if item.until else f"postponed without a date{leaning}"
        label, note = Status.TO_ASK, f"owner: {since}; `ogy review` asks it again"
    scope = f"{item.decision}#options/{item.option}" if item.option else item.decision
    return WorkItem(f"{item.decision}#postponed/{item.answer}", (label,), scope=scope, note=note)


def decision_work(snapshot: Snapshot, answers: tuple[EffectiveAnswer, ...]) -> list[WorkItem]:
    active = effective_snapshot(snapshot)
    items = []
    for address, entry in active.entries.items():
        if entry.text("kind") != "decision":
            continue
        effective = [answer for answer in answers if answer.decision == address]
        pending = [answer for answer in pending_answers(snapshot) if answer.decision == address]
        proposal = entry.child("proposal").value("chose")
        proposed = is_known(proposal) and isinstance(proposal, str) and bool(proposal)
        held = [item for item in postponements(snapshot) if item.decision == address]
        if (
            proposed
            and not held
            and not any(
                proposal_matches(
                    entry,
                    answer,
                    snapshot.history.events[answer.id].child("choice").value("fills") if answer.id in snapshot.history.events else None,
                )
                for answer in (*effective, *pending)
            )
        ):
            items.append(WorkItem(f"{address}#proposal/{proposal}", (Status.WAITING,), scope=f"{address}#options/{proposal}"))
        if held:
            items.extend(postponed_item(item) for item in held)
        elif not effective and not any(item.subject.startswith(address + "#proposal/") for item in items):
            items.append(WorkItem(f"{address}#question", (Status.TO_ASK,)))
    return items


def asked_again(snapshot: Snapshot, answers: tuple[EffectiveAnswer, ...], reopened: tuple[str, ...]) -> list[WorkItem]:
    """Answered decisions to ask again: each changed reason, and each card review reopened over its recorded answer."""
    items = [
        WorkItem(
            f"{change.decision}#reason-changed/{change.cited}",
            (Status.TO_ASK,),
            note=f"owner: {change.cited} is now {change.now}, was {change.was}; `ogy review` this card (--cards), then answer",
        )
        for change in reason_changes(snapshot, answers)
    ]
    items.extend(WorkItem(f"{decision}#reopened", (Status.TO_ASK,), note="owner: `ogy review` shows why") for decision in reopened)
    return items


def settled_work(snapshot: Snapshot, answers: tuple[EffectiveAnswer, ...], findings: list[Finding], unsettled: set[str]) -> list[WorkItem]:
    items = []
    prescribed = prescriptions(snapshot)
    for answer in answers:
        if answer.decision in unsettled:
            continue
        fields = [item for item in prescribed if item.answer == answer.id]
        if not fields and answer.option.sets():
            continue
        if not answer.option.known() or any(
            not is_known(item.value) or not matches(current_content(snapshot, item.target, item.path), item.value) for item in fields
        ):
            continue
        targets = {answer.decision, *(item.target for item in fields)}
        if any(
            unresolved(finding)
            and any(address in targets or any(names_work(target, address) for target in targets) for address in finding.addresses)
            for finding in findings
            # Candidate projections never describe the unchanged effective answer, even under the same option id.
            if "#options/" not in finding.subject
        ):
            continue
        items.append(WorkItem(f"{answer.decision}#effective/{answer.option.text('id') or answer.id}", (Status.SETTLED,)))
    return items


def computed_work(snapshot: Snapshot, findings: list[Finding], reopened: tuple[str, ...] = ()) -> WorkReport:
    """Classify one check result and effective decision facts, without adding findings.

    `reopened` is review's own computation (`changed_cards`), which this layer cannot run: such a card is not settled."""
    # Duplicate ids already have an integrity finding; their effective view is undefined.
    if duplicate_answer_ids(snapshot.answers or ()):
        return WorkReport(tuple(WorkItem(f.subject, (), f) for f in findings))
    answers = effective_answers(snapshot)
    quiet = not_yet_due(snapshot)
    decisions = decision_work(snapshot, answers)
    again = asked_again(snapshot, answers, reopened)
    unsettled = {item.subject.partition("#")[0] for item in again}
    decisions += [item for item in again if item.subject.partition("#")[0] not in quiet]
    items = []
    for finding in findings:
        labels = set()
        if not finding.hint and not finding.accepted_by:
            if finding.category == "structure":
                labels.add(Status.HOLE)
            if unresolved(finding) and finding.responsible_party == "owner":
                labels.add(Status.TO_ASK)
        if any(item.scope and names_work(item.scope, finding.subject) for item in decisions):
            labels.add(Status.WAITING)
        items.append(WorkItem(finding.subject, tuple(status for status in Status if status in labels), finding))
    items.extend(decisions)
    items.extend(settled_work(snapshot, answers, findings, unsettled))
    return WorkReport(tuple(items))
