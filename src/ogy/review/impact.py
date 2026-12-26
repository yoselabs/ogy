"""What rests on a decision, and what one of its answers would ask again: computed before the answer is saved, nothing stored.

No rule of its own: who is asked again comes from the `reason-changed` rows and review's recorded-answer comparison, run over
the base as the answer leaves it (the saved one, or the preview's). The structural walk only says how far a change could travel."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ogy.check.graph import live_references
from ogy.check.reason_changes import cited, reason_changes
from ogy.effective.assignments import effective_answers, effective_snapshot, pending_answers, prescriptions
from ogy.effective.postponement import not_yet_due
from ogy.entries.records import record_data
from ogy.entries.values import same_literal
from ogy.review import impact_words as words
from ogy.review.inspections import binding_value
from ogy.review.review_dependencies import retained_targets, set_effects
from ogy.review.review_history import ReviewBase, permission_changes, permission_source, recorded_changes, review_base

if TYPE_CHECKING:
    from ogy.entries.model import EffectiveAnswer, Record, Value
    from ogy.storage.snapshot import Snapshot

#: the fields through which one decision leans on another entry without setting it
LEANS = frozenset({"because", "applies_to", "uses"})


@dataclass(frozen=True)
class Choice:
    """One option as an answer: what it changes, and whom the saved answer would ask again, each with why."""

    option: str
    writes: tuple[str, ...] = ()
    values: int = 0
    created: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()
    returning: tuple[str, ...] = ()  # the removed ones the held answer, chosen again, brings back
    stays: str = ""  # what the held answer removed and this one leaves out
    asked: tuple[tuple[str, str], ...] = ()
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
        """cause -> {answered decision a new answer to it can ask again: the link}. `because` wins over a permission, a permission
        over a review."""
        setters, content = effects_of(self.decisions)
        edges: dict[str, dict[str, str]] = {}

        def link(cause: str, address: str, how: str) -> None:
            if cause != address and cause in self.decisions:
                edges.setdefault(cause, {}).setdefault(address, how)

        for address in sorted(self.answers):
            for cause in sorted(cited(self.decisions[address])):
                link(cause, address, "because")
            if granted := permission_source(self.snapshot, self.answers[address]):
                link(granted[0], address, "permission")
            for target in sorted(self.reviewed[address]):
                if target in content:
                    link(target, address, "reviewed it")
                for cause in sorted(setters.get(target, ())):
                    link(cause, address, f"reviewed {target}, which it sets")
        return edges

    def reach(self, decision: str) -> tuple[dict[str, str], dict[str, str]]:
        """Each decision resting on `decision` once, with its shortest path: the direct ones, then those further on."""
        direct = {address: f"{decision} -> {address} ({how})" for address, how in sorted(self.edges.get(decision, {}).items())}
        further: dict[str, str] = {}
        paths = dict(direct)
        queue = list(direct)
        for cause in queue:  # grows while walked: breadth first, so the first path found is a shortest one
            for address, how in sorted(self.edges.get(cause, {}).items()):
                if address != decision and address not in paths:
                    paths[address] = further[address] = f"{paths[cause]} -> {address} ({how})"
                    queue.append(address)
        return direct, further

    def affected(self, decision: str, counted: set[str]) -> dict[str, str]:
        """Answered decisions outside `counted` that name `decision`, directly or through entries that are not decisions.

        No rule asks them again, so they are only listed."""
        named: dict[str, dict[str, str]] = {}
        for source, _, link in live_references(self.snapshot):
            field = link.field_path.partition("[")[0]
            if not link.implicit_area and (source not in self.decisions or field in LEANS):
                named.setdefault(link.target.partition("#")[0], {}).setdefault(source, field)
        found: dict[str, str] = {}
        paths = {decision: decision}
        queue = [decision]
        for node in queue:
            for source, field in sorted(named.get(node, {}).items()):
                if source in paths:
                    continue
                paths[source] = f"{paths[node]} -> {source} ({field})"
                if source not in self.decisions:
                    queue.append(source)
                elif source in self.answers and source not in counted:
                    found[source] = paths[source]
        return found

    def asked(self, after: Snapshot, active: Snapshot) -> dict[str, str]:
        """The answered decisions that open in `after`, whose effective view is `active`, and are closed now, each with why."""
        later = ReviewBase(effective_answers(after), active, {}, tuple(prescriptions(after)))  # the comparison never reads `reasons`
        was = {(change.decision, change.cited) for change in reason_changes(self.snapshot, self.base.answers)}
        changes = [c for c in reason_changes(after, later.answers) if (c.decision, c.cited) not in was]
        reasons: dict[str, set[str]] = {}
        held = {answer.decision: answer for answer in later.answers}
        changed = {t for t in set().union(*self.reviewed.values()) if not same_literal(self.was(t), binding_value(active, t))}
        for address, answer in self.answers.items():
            if (current := held.get(address)) is None or current.id != answer.id:  # this answer is the one just given
                continue
            revoked = permission_changes(after, answer) and not permission_changes(self.snapshot, answer)
            if (revoked or self.reviewed[address] & changed) and (new := recorded_changes(after, address, later) - self.stale(address)):
                reasons[address] = new
        return {
            address: words.why(after, [c for c in changes if c.decision == address], reasons.get(address, ()))
            for address in sorted({c.decision for c in changes} | reasons.keys())
        }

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


def effects_of(decisions: dict[str, Record]) -> tuple[dict[str, set[str]], set[str]]:
    """Which decisions set each entry, and the decisions whose answer changes what a reviewer of the decision itself saw."""
    setters: dict[str, set[str]] = {}
    content: set[str] = set()
    for address, entry in decisions.items():
        for option in entry.options():
            effects = set_effects(option)
            for target in effects:
                setters.setdefault(target, set()).add(address)
            if effects or any(option.has(name) for name in ("accepts", "delegates")):
                content.add(address)
    return setters, content


def open_rows(snapshot: Snapshot, base: ReviewBase, selection: tuple[str, ...]) -> dict[str, str]:
    """The answered decisions `check` says to ask again, each with why: its two kinds of row, from the same functions.

    `selection` is review's own (`review_selection`): every reopened card is in it, so no other card is compared again."""
    quiet = not_yet_due(snapshot)
    changes = [change for change in reason_changes(snapshot, base.answers) if change.decision not in quiet]
    answered = {answer.decision for answer in base.answers}
    compared = {address: recorded_changes(snapshot, address, base) for address in selection if address in answered}
    reopened = {address: reasons for address, reasons in compared.items() if reasons}
    return {
        address: words.why(snapshot, [c for c in changes if c.decision == address], reopened.get(address, ()))
        for address in sorted({c.decision for c in changes} | reopened.keys())
    }


def entry_data(snapshot: Snapshot, target: str) -> Value:
    entry = snapshot.entries.get(target)
    return record_data(entry) if entry is not None else None


def removal_warning(snapshot: Snapshot, choice: Choice, held: Record | None, decision: str) -> str:
    if not choice.removed:
        return ""
    later = words.label(snapshot, decision, held.text("id")) if held else "answer"
    count = words.plural(len(choice.removed), "entry", "entries")
    gone = [address for address in choice.removed if address not in choice.returning]
    fate = f"a later {later} will not bring {'it' if len(gone) == 1 else 'them'} back" if gone else f"choosing {later} again brings it back"
    if gone and choice.returning:
        fate += f", except {', '.join(choice.returning)}"
    return f"; removes {count} ({', '.join(choice.removed)}); {fate}"


def summary(impact: Impact, decision: str, choice: Choice) -> str:
    head = f"  {words.label(impact.snapshot, decision, choice.option)} [{choice.option}]: "
    if choice.refused:
        return head + f"cannot be chosen: {choice.refused}"
    changes = f"changes {words.plural(choice.values, 'value')}" if choice.values else "changes nothing"
    if choice.created:
        changes += f", creates {words.plural(len(choice.created), 'entry', 'entries')}"
    held = impact.answers.get(decision)
    changes += removal_warning(impact.snapshot, choice, held.option if held else None, decision)
    if choice.stays:
        changes += f"; {choice.stays}"
    asked = [address for address, _ in choice.asked]
    confirm = (
        f"{words.plural(len(asked), 'earlier answer')} to confirm: {words.named(impact.snapshot, asked)}"
        if asked
        else "no earlier answer to confirm"
    )
    return f"{head}{changes}; {confirm}"


def impact_text(impact: Impact, decision: str, choices: list[Choice], *, detail: bool) -> tuple[str, frozenset[str]]:
    """The summary of each choice; with `detail`, the writes of the only one and every resting decision. Also the decisions it
    lists one by one."""
    snapshot = impact.snapshot
    direct, further = impact.reach(decision)
    affected = impact.affected(decision, {decision, *direct, *further, *(a for choice in choices for a, _ in choice.asked)})
    held = impact.answers.get(decision)
    now = words.label(snapshot, decision, held.option.text("id")) if held else "not answered"
    counts = f"  rest on it: {len(direct)}, and {len(further)} more only if one of their answers changes"
    lines = [
        f"{words.said(snapshot, decision)} now: {now} [{decision}]",
        counts + (f"; may be affected, not asked: {len(affected)}" if affected else ""),
    ]
    lines.extend(
        f"  Postponed: {words.label(snapshot, decision, a.option.text('id'))} is recorded and does not apply yet."
        if a.option.has("id")
        else "  Postponed: no option was named; nothing applies yet."
        for a in pending_answers(snapshot)
        if a.decision == decision
    )
    lines.extend(summary(impact, decision, choice) for choice in choices)
    lines.extend((f"  {words.PENDING_PREVIEW}", f"  {words.NOT_CHECKED}"))
    if not detail:
        lines.append(f"  details: ogy show {decision} --view impact --option <id>")
        return "\n".join(lines) + "\n", frozenset()
    asked = dict(choices[0].asked)

    def entry(address: str, path: str) -> str:
        return f"{words.question(snapshot, address)}: {path}"

    lines.extend(listing("changes", list(choices[0].writes)))
    lines.extend(
        listing(
            "to confirm now",
            [f"{words.question(snapshot, a)}, {reason}; path: {direct.get(a, f'{decision} -> {a}')}" for a, reason in asked.items()],
        )
    )
    lines.extend(listing("not asked by this answer", [entry(a, p) for a, p in direct.items() if a not in asked]))
    lines.extend(listing("only if that answer changes", [entry(a, p) for a, p in sorted(further.items())]))
    lines.extend(listing("may be affected, not asked", [entry(a, p) for a, p in sorted(affected.items())]))
    return "\n".join(lines) + "\n", frozenset({*direct, *further, *asked, *affected})


def listing(title: str, lines: list[str]) -> list[str]:
    return [f"  {title}:", *(f"    {line}" for line in lines)] if lines else [f"  {title}: none"]


def round_text(before: Snapshot, after: Snapshot) -> str:
    """Said after an answer is saved: the direct dependants it opened are the next round's questions."""
    pending = {a.id for a in pending_answers(after)} - {a.id for a in pending_answers(before)}
    if pending:
        return words.PENDING_SAVED
    impact = Impact(before)
    asked = impact.asked(after, effective_snapshot(after))
    if not asked:
        return ""
    answered = {a.decision for a in effective_answers(after) if a.id not in {b.id for b in impact.base.answers}}
    queue = list(asked)
    for source in queue:  # grows while walked: everything that could follow, each once
        queue.extend(a for a in impact.edges.get(source, {}) if a not in queue and a not in answered)
    later = queue[len(asked) :]
    lines = words.to_confirm(after, asked)
    if later:
        lines.append(f"{len(later)} more only if one of those answers changes.")
    return "\n".join([*lines, words.NOT_CHECKED])
