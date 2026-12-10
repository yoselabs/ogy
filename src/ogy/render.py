"""Results as lines of text for people and agents. Printing only: no result is computed here."""

import json
import string
from typing import TYPE_CHECKING

from ogy import rounds
from ogy.levels import Level, first_line, level
from ogy.status import Card, Status
from ogy.workcause import CLASSES
lazy from ogy.donow import DoNow
lazy from ogy.find import Found
lazy from ogy.history import History
lazy from ogy.model import Finding
lazy from ogy.overview import Overview
lazy from ogy.receipts import Work
lazy from ogy.semdiff import SemanticDiff
lazy from ogy.show import Shown
lazy from ogy.workcause import Typed

if TYPE_CHECKING:
    from ogy.graph import Context, Impact
    from ogy.review import Dropped, Review


def plain(value: object) -> str:
    """A field value as text: words as they are, anything else as compact JSON (no Python reprs)."""
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)


def _context(found: Context) -> list[str]:
    entry = found.entry
    lines = [f"{entry.address}  ({entry.path}, fingerprint {found.fingerprint})"]
    lines += [f"  {name}: {plain(value)}" for name, value in entry.fields.items()]
    lines += [f"parent: {address}" for address in found.parents]
    lines += [f"part: {address}" for address in found.parts]
    lines += [f"links {edge.field} -> {edge.address}" for edge in found.links]
    lines += [f"referenced by {edge.address} ({edge.field})" for edge in found.referenced_by]
    lines += [f"used by {address}" for address in found.used_by]
    return lines


def render_anchors(found: list[tuple[str, str, int]]) -> list[str]:
    """`doc:<commit>:<file>#<anchor>` names these; a heading nested deeper is indented."""
    return [f"{anchor}   {'  ' * (level - 1)}{'#' * level} {heading}" for anchor, heading, level in found] or ["no headings"]


def marks_lines(found: Impact) -> list[str]:
    """The first block of `ogy impact`: what a change marks, as `ogy.marks` decides it (the work and the brief say the same)."""
    marks = found.marks
    if marks is None:
        return []
    lines = [marks.says(hand=found.hand)]
    lines += [f"hand item {found.address}"] if found.hand else []
    lines += [f"recheck {item.address} (reads {item.via}{', goes on' if item.carried else ''})" for item in marks.rechecks]
    return lines + [f"re-read {address} (follows from it)" for address in marks.followers]


def render_impact(found: Impact) -> list[str]:
    marked = found.marks.marked if found.marks is not None else frozenset()
    lines = [f"impact of {found.address}", *marks_lines(found)]
    lines += [f"reaches {address}" for address in sorted(found.reaches)]
    lines += [f"reached by {address} (not marked)" for address in sorted(found.reached_by - marked)]
    lines += [f"names in text {address}" for address in sorted(found.names)]
    lines += [f"named in text by {address}" for address in sorted(found.named_by)]
    lines += [f"used by {address}" for address in sorted(found.used_by)]
    return lines


WORK_CLASSES = {"knowledge base": "done with ogy, before the build it unblocks", "build": "done in code and tests"}
WORK_TYPES = {
    "discover": "the why is missing (nothing above it)",
    "design": "the description has a gap (nothing below it yet)",
    "build": "to implement or prove",
}


def render_work(found: list[Work], types: list[Typed] | None = None) -> list[str]:
    """One line per piece of work; with `types`, each type under its line, each group under a line naming its cause
    (`workcause`); every item shows, under its own type."""
    if types is None:
        return [_work_line(item) for item in found] or ["no work left"]
    lines: list[str] = []
    for index, (name, groups) in enumerate(types):
        if index == 0 or CLASSES[types[index - 1][0]] != CLASSES[name]:
            count = sum(len(items) for other, found in types if CLASSES[other] == CLASSES[name] for _, _, items in found)
            lines.append(f"{CLASSES[name]} work ({count}): {WORK_CLASSES[CLASSES[name]]}")
        lines.append(f"{name} ({sum(len(items) for _, _, items in groups)}): {WORK_TYPES.get(name, '')}")
        lines += [
            line
            for decision, realized, items in groups
            for line in (f"by {decision or 'no decision'}, for {realized or 'nothing realized'} ({len(items)}):", *map(_work_line, items))
        ]
    return lines or ["no work left"]


def render_do_now(found: DoNow) -> list[str]:
    """The side line when other owner waits do not stop the agent, then the one do-now line (decision
    product/inspection/decision/do-now)."""
    waits = [f"{found.side} decision(s) (ogy review)"] if found.side else []
    waits += [f"{found.relayed} relayed reason(s) owed (because: [unknown])"] if found.relayed else []
    side = [f"waiting on the owner, not stopping: {', '.join(waits)}"] if waits else []
    return [*side, f"do now ({found.who}): {found.text}"]


def _work_line(item: Work) -> str:
    line = f"{item.status}: {item.address} (now {item.build_hash or '-'}, built {item.built or '-'})"
    return line + (f" {item.note}" if item.note else "")


def render_diff(found: SemanticDiff) -> list[str]:
    if found.same_tree:
        return ["same tree: nothing changed"]
    lines: list[str] = []
    for change in found.changes:
        lines.append(f"{change.change} {change.address}")
        lines += [f"  {item.name}: {plain(item.old)} -> {plain(item.new)}" for item in change.fields]
    return lines or ["no entry changed"]


def render_findings(found: list[Finding]) -> list[str]:
    return [str(item) for item in found] or ["ok"]


def waiting_line(count: int) -> list[str]:
    return [f"waiting for you: {count} (ogy review)"] if count else []


def _status(found: Shown) -> str:
    text = str(found.status)
    if found.agreed is not None and found.status in (Status.BY_YOU, Status.CHANGED, Status.ANSWERED):
        text += f", {found.agreed.at:%Y-%m-%d}, {found.agreed.where}"
    return text if found.status is not Status.NOBODY else f"{text}: {found.label}"


def _said(found: Shown) -> list[str]:
    """`You said (paraphrased): ...`: what the person said when they agreed or answered, as the AI put it."""
    said = found.agreed
    return [f"You said (paraphrased): {said.said}"] if said is not None and said.said else []


def _built(found: Shown) -> str:
    if found.built is None:
        return f"built ({found.built_file}): no line"
    state = f"moved since: {', '.join(found.moved)} (now {found.build_hash})" if found.moved else f"= now {found.build_hash}"
    left = ", ".join(f"{item.status} {item.note}".strip() for item in found.work) or "none"
    return f"built ({found.built_file}): {found.built.how}, {state}; work left: {left}"


def render_show(found: Shown) -> list[str]:
    if found.context is None:
        decided = found.decided_in
        return [f"{found.address}: does not exist: decided no in {decided.decision} (by {decided.by})" if decided else str(found.address)]
    lines = _context(found.context)
    lines += [f"named in context (computed): {line}" for line in found.named]
    lines.append(f"status (computed): {_status(found)}")
    lines += _said(found)
    lines += [f"decided (computed): {found.decided}"] if found.decided else []
    if found.decided_in is not None:
        decided = found.decided_in
        note = f"; note: {decided.note}" if decided.note else ""
        option = decided.option
        lines.append(f"Decided in (computed): {decided.decision} (in force: {option}, by {decided.by}){note}")
    if found.came_from:
        lines.append(f"Came from (computed): {', '.join(found.came_from)}" + (", through the decision" if found.through_decision else ""))
    if found.settles:
        lines.append(f"Settles (computed): {', '.join(found.settles)}")
    lines += [f"changed by (computed): {', '.join(found.changed_by)}"] if found.changed_by else []
    return [*lines, _built(found)] if found.work or found.built else lines


def _card(label: str, card: Card, together: list[str] | None = None) -> list[str]:
    harm = card.harm.replace("-", " ") if card.harm else ""
    notes = [text for text in (harm, f"{card.dependants} depend on it" if card.dependants else "") if text]
    lines = [f"{label}. {card.kind}  {card.address}" + (f"  ({'; '.join(notes)})" if notes else "")]
    lines += [f"   {line}"] if (line := first_line(card.signals)) else []
    lines += [f"   Decide with {', '.join(together)}: they set the same entry or cite the same reason."] if together else []
    if card.context:
        lines.append(f"   Why it comes up: {card.context}")
        lines += [f"   Named there, {line}" for line in card.named]
    lines.append(f"   {card.word}: {card.text}" if card.word else f"   {card.text}")
    if card.avoid:
        lines.append(f"   not: {'; '.join(card.avoid)}")
    lines += [f"   since you agreed: {line}" for line in card.changes]
    lines += [f"   {line}" for line in card.checks]
    if card.members:
        lines.append(f"   one yes agrees to {len(card.members)}:")
        lines += [
            f"   - {str(address).removeprefix(str(card.address) + '/') if address != card.address else 'itself'}: {text}"
            for address, text, _ in card.members
        ]
    for index, (letter, (key, text)) in enumerate(zip(string.ascii_uppercase, card.options, strict=False)):
        mark = {"delegated": "  (in force, an agent's answer under your delegation)", "again": "  (proposed again)"}.get(
            card.kind, "  (recommended)"
        )
        lines.append(f"   {letter}. {text}" + (mark if key == card.proposal else ""))
        lines += [f"      then {line}" for line in (card.then[index] if index < len(card.then) else ())]
        lines += [f"      {card.reads[index]}"] if index < len(card.reads) and card.reads[index] else []
    lines += [f"   {card.rests}"] if card.rests else []
    if card.earlier:
        lines.append(f"   {card.earlier}")
    lines += [f"   {line}" for line in card.cause]
    lines += [f"   {line}" for line in card.differs]
    if card.kind == "again":
        lines.append(f"   Asked again: answer with its own letter ({label} {string.ascii_lowercase[0]}); yes and yes all leave it.")
    if card.kind == "question" and not card.options:
        lines.append(f"   Answer in words: {label}: <your words>")
    keys = [key for key, _ in card.options]
    if card.heard and card.proposal in keys:
        lines.append(f"   You said (paraphrased): {card.heard}. Read as {string.ascii_uppercase[keys.index(card.proposal)]}.")
    lines += [f"   {card.evidence}"] if card.evidence else []
    # an answer outside the round names what was shown (software/ontology/rule/claim-names-what-was-shown)
    return lines + ([f"   fingerprint {card.fingerprint} (ogy answer --seen)"] if card.kind not in rounds.ENTRY_CARDS else [])


def _with(cards: list[Card], card: Card) -> list[str]:
    """The labels of the cards of this round that sit with this one (`ogy.related`)."""
    return [label for label, other in rounds.labelled(cards) if other.address in card.related]


REPLY = "Reply: yes | yes all | yes 1 Q2 | 2: <new sentence> | no 4 | Q1 b | Q1: <your words> | later  (ogy reply)"


def _from(found: Review) -> list[str]:
    where = f" --from {found.source}" + (f" {found.area}" if found.area else "")
    if found.page == 0:
        return [f"nothing from {found.source} is waiting for you"]
    more = f"; next: ogy review{where} (the pages you agree to leave the list)" if found.pages > 1 else ""
    return [f"page {found.page} of {found.pages}: {found.title}{more}"]


def bare_yes(cards: list[tuple[str, Card]]) -> list[str]:
    """What a bare `yes` will change, and what it leaves for a yes of its own: the table of `ogy.levels`, the same as `reply`."""
    entries = [(label, card) for label, card in cards if card.kind in rounds.ENTRY_CARDS]
    agrees = [label for label, card in entries if level(card.signals) is Level.BARE]
    # decisions product/review/decision/ai-sentence-yes, a-reading-needs-its-own-yes: a bare yes leaves them
    left = [label for label, card in entries if "ai-sentence" in card.signals]
    readings = [label for label, card in cards if "reading" in card.signals]
    alone = [label for label, card in cards if level(card.signals) is Level.OWN and label not in left]
    lines = [
        f"A bare `yes` will: agree to {len(agrees)} sentence(s) not decided by AI ({', '.join(agrees)})."
        if agrees
        else "A bare `yes` agrees to nothing here: it is refused."
    ]
    lines += [f"It leaves {rounds.left_by_ai(left)}."] if left else []
    lines += [f"It leaves {rounds.readings_left(readings)}."] if readings else []
    lines += [f"It leaves {rounds.alone(alone)}."] if alone else []
    own = [label for label, card in cards if card.kind == "again"]
    return lines + ([f"Asked again, not covered by yes or yes all: {', '.join(own)}; each needs its own letter."] if own else [])


def render_review(found: Review) -> list[str]:
    lines = [f"round {found.round_id}"] if found.round_id else []
    lines += [str(header) for header in found.headers]
    lines += _from(found) if found.source else []
    for label, card in rounds.labelled(found.cards):
        lines += ["", *_card(label, card, _with(found.cards, card))]
    if found.waiting:
        lines += ["", f"{found.waiting} more waiting: ogy review {found.area + ' ' if found.area else ''}--all"]
    if found.cards:
        lines += [
            "",
            *bare_yes(rounds.labelled(found.cards)),
            REPLY,
            "yes agrees to the sentences not decided by AI; a 'You said' reading needs its own yes (yes Q2); yes 1 takes one card;",
            "yes all (or decide) takes every recommendation",
        ]
    return lines or ["nothing to ask"]


def render_review_md(found: Review) -> list[str]:
    """The review as Markdown for a ticket: the owner replies there and an agent runs `ogy reply --round <id>`."""
    lines = ["## ogy review" + (f", round `{found.round_id}`" if found.round_id else ""), ""]
    lines += [f"- {header}" for header in found.headers]
    lines += ["", *(f"**{line}**" for line in _from(found))] if found.source else []
    for label, card in rounds.labelled(found.cards):
        first, *rest = _card(label, card, _with(found.cards, card))
        lines += ["", f"### {first}", *(f"{line.strip()}  " for line in rest)]
    if found.waiting:
        lines += ["", f"{found.waiting} more waiting."]
    if found.cards:
        lines += ["", *bare_yes(rounds.labelled(found.cards)), f"{REPLY}", f"Round: `{found.round_id}`"]
    return lines if found.cards or found.source else ["nothing to ask"]


def render_dropped(found: Dropped) -> list[str]:
    lines = [f"proposal says no, nobody has seen it: {address}" for address in found.proposed_no]
    lines += [f"removed with no why: {item}" for item in found.unexplained]
    lines += [f"removed with plain words, not a decision: {item}" for item in found.plain_why]
    lines += [f"answer with a note (the owner's hedge or condition): {address}" for address in found.noted]
    lines += [f"answer an agent gave under a delegation (the owner may veto): {address}" for address in found.delegated]
    lines += [f"cleared by a statement, no test moved with it (the owner may veto): {line}" for line in found.stated]
    return lines or ["nothing dropped"]


def render_found(found: list[Found]) -> list[str]:
    return [
        f"{item.address}   {item.kind}   {item.state or '-'}   {item.says}" + (f"   {item.note}" if item.note else "") for item in found
    ] or ["nothing found"]


def render_status(found: Overview) -> list[str]:
    none = "every kind has entries"
    coverage = (
        []
        if found.coverage is None
        else ["coverage (kinds with no entry):", *(f"  {layer}: {', '.join(kinds) or none}" for layer, kinds in found.coverage.items())]
    )
    return [
        *(str(header) for header in found.areas),
        *waiting_line(found.waiting),
        f"findings: {found.findings} (ogy check)",
        f"work left: {found.work} (ogy work)",
        f"baseline: {found.baselined} built without a run, never checked against code",
        *(f"done {item}" for item in found.done),
        f"dropped: {found.dropped} (ogy dropped)",
        *coverage,
    ]


def render_history(found: History) -> list[str]:
    lines = [f"{row.when:%Y-%m-%d}  {row.who}  {row.what}   {row.where}" for row in found.rows]
    return [*lines, *found.notes, *([found.in_force] if found.in_force else [])] or ["no history"]


def render_brief(found: list[tuple[str, str, str, str]]) -> list[str]:
    """One work item's brief for a person: the entry, then a heading per part and a line per row."""
    lines: list[str] = []
    now = ""
    for part, field, address, says in found:
        if part == "entry":
            lines += [f"brief of {address} ({field})", *([f"  {says}"] if says else [])]
            continue
        if part != now:
            lines += ["", f"{part}:"]
            now = part
        lines.append("  " + "  ".join(bit for bit in (field, address, says) if bit))
    return lines


TASK_HEADS = (("what", "What it achieves"), ("why", "Why"), ("how", "How"), ("when", "When"))
OWED_PARTS = frozenset({"work", "change", "clears", "built at", "marks", "done", "proof", "built"})  # a closed task's text drops them


def render_task(story: list[tuple[str, str, str, str]], found: list[tuple[str, str, str, str]], *, owed: bool = True) -> list[str]:
    """A tracker task's text for a person (rule product/inspection/rule/task-text-carries-the-work): what it achieves, why, how and
    when, then the brief. A task whose work is gone (`owed` False) reads as the work the knowledge base states: no statuses, no
    proof, no built rows."""
    lines: list[str] = []
    for part, head in TASK_HEADS:
        mine = [row for row in story if row[0] == part and (owed or part != "what" or not row[1])]
        if not mine:  # a part with no rows is left out: the why names its own gap (`ogy.brief.story`), the rest is not owed to every entry
            continue
        lines += [f"{head}:", *("  " + "  ".join(bit for bit in row[1:] if bit) for row in mine), ""]
    return [*lines, *render_brief(found if owed else [row for row in found if row[0] not in OWED_PARTS])]
