"""What rests on a decision, and what one of its answers would ask again: computed before the answer is saved, nothing stored.

No rule of its own: who is asked again comes from the `reason-changed` rows and review's recorded-answer comparison, run over
the base as the answer leaves it (the saved one, or the preview's). The structural walk only says how far a change could travel."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ogy.check.readiness import exact
from ogy.check.reason_changes import cited, reason_changes
from ogy.effective.assignments import effective_answers, effective_snapshot, prescriptions
from ogy.entries.records import thaw_value
from ogy.entries.values import binding_marker, is_missing, same_literal
from ogy.review.inspections import binding_value
from ogy.review.review_dependencies import retained_targets
from ogy.review.review_history import ReviewBase, permission_changes, recorded_changes, review_base
from ogy.review.transitions import classified_effects

if TYPE_CHECKING:
    from ogy.entries.model import EffectiveAnswer, Value
    from ogy.storage.snapshot import Snapshot

PROSE = "not seen: a decision that depends on this one only in prose"


@dataclass(frozen=True)
class Choice:
    """One option as an answer: what it writes, and whom the saved answer would ask again."""

    option: str
    writes: tuple[str, ...]
    asked: tuple[str, ...]
    refused: str = ""


class Impact:
    def __init__(self, snapshot: Snapshot) -> None:
        self.snapshot = snapshot
        self.base = review_base(snapshot)
        self.answers: dict[str, EffectiveAnswer] = {a.decision: a for a in self.base.answers if a.decision in snapshot.entries}
        self.decisions = {address: entry for address, entry in snapshot.entries.items() if entry.text("kind") == "decision"}
        self.reviewed: dict[str, set[str]] = {}
        for address, answer in self.answers.items():
            event = snapshot.history.events.get(answer.id)
            targets = retained_targets(event, address) if event else set()
            self.reviewed[address] = {target.partition("#")[0] for target in targets} - {address}
        self.edges = self.resting()
        self.held: dict[str, Value] = {}
        self.open: dict[str, set[str]] = {}

    def resting(self) -> dict[str, dict[str, str]]:
        """cause -> {answered decision that rests on it: the link}. `because` wins over a permission, a permission over a review."""
        setters: dict[str, set[str]] = {}
        for address, entry in self.decisions.items():
            for option in entry.options():
                effects = thaw_value(option.sets())
                for target in effects if isinstance(effects, dict) and not binding_marker(effects) else ():
                    setters.setdefault(target, set()).add(address)
        edges: dict[str, dict[str, str]] = {}

        def link(cause: str, address: str, why: str) -> None:
            if cause != address and cause in self.decisions:
                edges.setdefault(cause, {}).setdefault(address, why)

        for address in sorted(self.answers):
            for cause in sorted(cited(self.decisions[address])):
                link(cause, address, "because")
            event = self.snapshot.history.events.get(self.answers[address].id)
            source = self.snapshot.history.events.get(event.text("delegated")) if event and event.has("delegated") else None
            if source is not None:
                link(source.child("choice").text("decision"), address, "permission")
            for target in sorted(self.reviewed[address]):
                link(target, address, "reviewed it")
                for cause in sorted(setters.get(target, ())):
                    link(cause, address, f"reviewed {target}, which it sets")
        return edges

    def reach(self, decision: str) -> tuple[dict[str, str], dict[str, str]]:
        """Each decision resting on `decision` once, with its shortest path: the direct ones, then those further on."""
        direct = {address: f"{decision} -> {address} ({why})" for address, why in sorted(self.edges.get(decision, {}).items())}
        further: dict[str, str] = {}
        paths = dict(direct)
        queue = list(direct)
        for cause in queue:  # grows while walked: breadth first, so the first path found is a shortest one
            for address, why in sorted(self.edges.get(cause, {}).items()):
                if address != decision and address not in paths:
                    paths[address] = further[address] = f"{paths[cause]} -> {address} ({why})"
                    queue.append(address)
        return direct, further

    def asked(self, after: Snapshot, active: Snapshot) -> set[str]:
        """The answered decisions that open in `after`, whose effective view is `active`, and are closed now."""
        later = ReviewBase(effective_answers(after), active, {}, tuple(prescriptions(after)))  # the comparison never reads `reasons`
        was = {(change.decision, change.cited) for change in reason_changes(self.snapshot, self.base.answers)}
        found = {c.decision for c in reason_changes(after, later.answers) if (c.decision, c.cited) not in was}
        held = {answer.decision: answer for answer in later.answers}
        changed = {t for t in set().union(*self.reviewed.values()) if not same_literal(self.was(t), binding_value(active, t))}
        for address, answer in self.answers.items():
            if (current := held.get(address)) is None or current.id != answer.id:  # this answer is the one just given
                continue
            revoked = permission_changes(after, answer) and not permission_changes(self.snapshot, answer)
            if revoked or (self.reviewed[address] & changed and recorded_changes(after, address, later) - self.stale(address)):
                found.add(address)
        return found

    def was(self, target: str) -> Value:
        """What a reviewed entry holds now, read once: every option of a preview compares with the same."""
        if target not in self.held:
            self.held[target] = binding_value(self.base.active, target)
        return self.held[target]

    def stale(self, address: str) -> set[str]:
        """Why this recorded answer already fails today, read once."""
        if address not in self.open:
            self.open[address] = recorded_changes(self.snapshot, address, self.base)
        return self.open[address]


def write_lines(before: Snapshot, after: Snapshot, targets: set[str], incoming: dict[str, Value]) -> tuple[str, ...]:
    """What the answer itself changes: a created or removed entry in one line, otherwise one line per changed field."""
    lines = []
    fields = classified_effects(before, after, targets, incoming)
    for target in sorted(targets):
        if (target in before.entries) != (target in after.entries):
            lines.append(f"{target}: {'created' if target in after.entries else 'removed'}")
            continue
        for item in fields:
            if item.target != target or item.classification == "retained" or isinstance(item.after, dict):
                continue
            old, new = ("absent" if is_missing(value) else exact(value) for value in (item.before, item.after))
            lines.append(f"{target}.{'.'.join(item.path)}: {old} -> {new}")
    return tuple(lines)


def impact_text(impact: Impact, decision: str, choices: list[Choice], *, detail: bool) -> str:
    """The summary of each choice; with `detail`, the writes of the only one and every resting decision."""
    direct, further = impact.reach(decision)
    held = impact.answers.get(decision)
    lines = [
        f"answering {decision} (in force: {held.option.text('id') if held else 'nothing'})",
        f"  rest on it: {len(direct)} directly, {len(further)} further on (those only if an answer before them changes)",
    ]
    lines.extend(f"  {choice.option}: {summary(choice)}" for choice in choices)
    lines.append(f"  {PROSE}")
    if not detail:
        lines.append(f"  details: ogy show {decision} --view impact --option <id>")
        return "\n".join(lines) + "\n"
    asked = set(choices[0].asked)
    lines.extend(listing("sets", list(choices[0].writes)))
    lines.extend(listing("asked again", [f"{a}: {direct.get(a, f'{decision} -> {a}')}" for a in sorted(asked)]))
    lines.extend(listing("rest on it, not asked by this answer", [f"{a}: {p}" for a, p in direct.items() if a not in asked]))
    lines.extend(listing("further on", [f"{a}: {p}" for a, p in sorted(further.items())]))
    return "\n".join(lines) + "\n"


def summary(choice: Choice) -> str:
    if choice.refused:
        return f"cannot be answered: {choice.refused}"
    writes = f"sets {len(choice.writes)} field{'' if len(choice.writes) == 1 else 's'}" if choice.writes else "sets nothing"
    return f"{writes}, asks {len(choice.asked)} again"


def listing(title: str, lines: list[str]) -> list[str]:
    return [f"  {title}:", *(f"    {line}" for line in lines)] if lines else [f"  {title}: none"]


def round_line(before: Snapshot, after: Snapshot) -> str:
    """Said after an answer is saved: the direct dependants it opened are the next round's questions."""
    asked = sorted(Impact(before).asked(after, effective_snapshot(after)))
    if not asked:
        return ""
    return f"next round: {', '.join(asked)} (`ogy check` says why); further on only where an answer changes; {PROSE}"
