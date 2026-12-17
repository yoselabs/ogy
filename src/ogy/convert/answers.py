"""Owner answers as v3 answer events (phase 4b). An answer becomes an event only when Git proves what its targets were before it;
every other answer is listed with the reason, never guessed.

Emitted today: a decision whose owner answers are each in a commit of their own, whose question and chosen options are unedited, and
whose chosen options set nothing or only create entries that did not exist before the answer. A decision with several answers is a chain
of switches: each step is built by v3's own answer code over an in-memory snapshot (review card, receipt, transition, bases, follows),
exactly as `answer_batch` does, with the instant the v1 answer carries, and the chain is emitted only if its last step leaves the
targets as the converted entries are."""

from __future__ import annotations

from dataclasses import replace
lazy from collections.abc import Mapping

from ogy.convert.answer_proof import candidate, instant
from ogy.convert.answer_report import pending, reasons
from ogy.convert.answer_types import Candidate, Sources, Step, converted_option
from ogy.convert.coerce import mapping, sequence
from ogy.convert.model import AWAITING, CONVERTED, AnswerRow, Conversion, FieldRow, Note, V1History
from ogy.convert.plan import converted_context
from ogy.convert.sentinels import strip
from ogy.convert.track import plain
from ogy.v3.answers import answer_data, selections
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history import extend_history
from ogy.v3.history_events import new_event
from ogy.v3.model import Record, record_data, validate_entry
from ogy.v3.review_cards import review_cards
from ogy.v3.review_display import build_receipt
from ogy.v3.snapshot import Snapshot
lazy from ogy.convert.plan import Plan
lazy from ogy.convert.reader import V1Entry
lazy from ogy.v3.values import Value


def clashing(found: list[Candidate], rows: dict[str, str], entries: dict[str, dict[str, Value]]) -> None:
    """A created target that another decision's option also names has no single before-image: both decisions are listed."""
    named: dict[str, set[str]] = {}
    for address, data in entries.items():
        for option in sequence(data.get("options")) if data.get("kind") == "decision" else []:
            for target in mapping(mapping(option).get("sets")):
                named.setdefault(target, set()).add(address)
    for item in found:
        if any(named.get(target, set()) - {item.v3} for target in item.created):
            rows[item.entry.address] = "another decision's option names a target this answer creates"


def live(out: Conversion, address: str) -> Record:
    return validate_entry(strip(out.entries[address]), address)


def advance(snapshot: Snapshot, events: dict[str, Value], data: dict[str, Value], content: dict[str, Value]) -> Snapshot:
    """The snapshot after an event: its targets as the event's `after` names them (from the retained content), and the event in history."""
    entries = dict(snapshot.entries)
    for target, reference in mapping(data["after"]).items():
        if reference is None:
            entries.pop(target, None)
        else:
            entries[target] = Record(mapping(content[str(reference)]))
    return replace(snapshot, entries=entries, history=extend_history(snapshot.history, events, content))


def as_seen(snapshot: Snapshot, item: Candidate, step: Step) -> Snapshot:
    """The snapshot with the decision as the owner saw it: options added after the answer are not on its card or in its receipt."""
    data = dict(record_data(snapshot.entries[item.v3]))
    question = mapping(plain(item.entry.data)).get("question")
    if isinstance(question, str):
        data["says"] = question  # a sentence merged into the entry was not on the card
    if step.shown:
        data["options"] = [option for option in sequence(data["options"]) if mapping(option).get("id") in step.shown]
    return replace(snapshot, entries={**snapshot.entries, item.v3: Record(data)})


def step_event(item: Candidate, step: Step, snapshot: Snapshot) -> tuple[str, Record, dict[str, Value]]:
    """One answer through v3's own code: the review card and receipt, the transition, the bases and follows of the history so far."""
    said = str(step.answer["said"])
    member: dict[str, Value] = {"decision": item.v3, "option": str(step.answer["chose"]), "said": said}
    if step.answer.get("note"):
        member["note"] = str(step.answer["note"])
    choice = selections([member], said)[0]
    seen = as_seen(snapshot, item, step)
    receipt = build_receipt(review_cards(seen, [item.v3]))
    where = str(step.answer.get("where") or "unknown")
    data, retained = answer_data(seen, choice, receipt, said=said, where=where, by="owner", delegated=None)
    before = mapping(data["before"])
    foreign = not before.keys() <= {item.v3, *item.created, *step.confirmed}
    if foreign or any(target not in before or before[target] is not None for target in step.created):
        message = "the transition touches other entries than the answers create, or a created target had a before-image"
        raise ValueError(message)
    if any(before.get(target) != mapping(data["after"]).get(target) for target in step.confirmed):
        message = "a confirmed target changed: the answer was to leave it as it stood"
        raise ValueError(message)
    identity, event = new_event(data, at=instant(step.answer.get("at")))
    return identity, event, retained


def chain_events(out: Conversion, item: Candidate, snapshot: Snapshot, content: dict[str, Value]) -> dict[str, Value]:
    """Every step of the decision as an event, each against the state the one before it left; the last must leave the converted targets."""
    events: dict[str, Value] = {}
    for step in item.owned:
        identity, event, retained = step_event(item, step, snapshot)
        content.update(retained)
        events[identity] = record_data(event)
        decision = snapshot.entries[item.v3]
        snapshot = advance(snapshot, {identity: events[identity]}, mapping(events[identity]), content)
        snapshot = replace(
            snapshot, entries={**snapshot.entries, item.v3: decision}
        )  # a trimmed card is for one step: the decision stays whole
    for target in item.created:
        held = snapshot.entries.get(target)
        if held is None or fingerprint(record_data(held)) != fingerprint(record_data(live(out, target))):
            message = f"replaying the answers does not reproduce the converted {target}"
            raise ValueError(message)
    return events


def place(out: Conversion, found: list[Candidate]) -> dict[str, list[tuple[dict[str, Value], str, Value]]]:
    """Give every option patch that creates an entry its area (v3 places an entry on its first activation); keep the originals."""
    placed: dict[str, list[tuple[dict[str, Value], str, Value]]] = {}
    for item in found:
        for step in item.owned:
            sets = mapping(converted_option(out, item.v3, step.answer.get("chose")).get("sets"))
            for target in step.created:
                placed.setdefault(item.entry.address, []).append((sets, target, sets[target]))
                sets[target] = {"area": out.entries[target]["area"], **mapping(sets[target])}
    return placed


def replay(out: Conversion, found: list[Candidate], rows: dict[str, str]) -> set[str]:
    """Replay every candidate against the converted base with its created targets taken away; the ones v3 refuses are listed."""
    created = {target for item in found for target in item.created}
    placed = place(out, found)
    records: dict[str, Record] = {}
    for address, data in out.entries.items():
        try:
            records[address] = validate_entry(strip(data), address)
        except ValueError:
            continue
    base = Snapshot(
        entries={a: r for a, r in records.items() if a not in created}, context=converted_context()
    )  # each chain starts here: chains share no entry
    content: dict[str, Value] = {}
    events: dict[str, Value] = {}
    emitted: set[str] = set()
    for item in found:
        trial: dict[str, Value] = {}
        try:
            made = chain_events(out, item, base, trial)
        except (ValueError, KeyError) as error:
            rows[item.entry.address] = f"v3 could not replay the answers: {error}"
            for sets, target, original in placed.get(item.entry.address, []):
                sets[target] = original  # a listed answer leaves its option as converted
            continue
        content.update(trial)
        events.update(made)
        emitted.add(item.entry.address)
    out.content.update({key: mapping(item) for key, item in content.items()})
    out.events.update({key: mapping(item) for key, item in events.items()})
    return emitted


def propose(out: Conversion, item: Candidate, accepted: Mapping[str, str]) -> Note | None:
    """Write the proposal an agent's answer in force leaves the decision, with the note that keeps what it replaced, if any."""
    found = pending(out, item, accepted)
    if found is None:
        return None
    proposal, text = found
    out.entries[item.v3]["proposal"] = proposal
    note = Note(item.entry.address, text or f"the agent's answer is the decision's proposal: {proposal['why']}", "proposal")
    out.notes.append(note)
    return note


def restore(out: Conversion, item: Candidate, old: Value, note: Note) -> None:
    out.notes.remove(note)
    if old is None:
        out.entries[item.v3].pop("proposal", None)
    else:
        out.entries[item.v3]["proposal"] = old


DELEGATED_TO_FABLE = (
    "recorded as the owner's; the paraphrase says delegated to Fable; the owner said on 2026-12-16 that he gave it himself "
    "(owner, 2026-12-16)"
)


def answer_reason(whole: str, own: str, answer: Value) -> str:
    """An agent's answer keeps its own reason; every other answer is listed for the reason the whole decision was, when it was."""
    return own if "delegated" in mapping(answer) and own else whole or own


def emit_answers(out: Conversion, entries: list[V1Entry], plan: Plan, history: V1History | None) -> None:
    """Add one answer event per v1 owner answer history proves, and one listed row for each answer it does not."""
    decisions = [e for e in entries if e.kind == "decision" and mapping(plain(e.data)).get("answers")]
    rows: dict[str, str] = {}
    found: list[Candidate] = []
    touched = frozenset(address for event in out.events.values() for address in mapping(event["before"]))
    sources = Sources(plan, out, history, touched, {e.address: e for e in entries}) if history is not None else None
    for entry in decisions:
        got = candidate(entry, sources) if sources is not None else "no Git history was given"
        if isinstance(got, str):
            rows[entry.address] = got
        else:
            found.append(got)
    clashing(found, rows, out.entries)
    saved: dict[str, tuple[Value, Note]] = {}
    for item in found:
        before = out.entries[item.v3].get("proposal")
        note = propose(out, item, plan.accepted) if item.entry.address not in rows else None
        if note is not None:
            saved[item.v3] = (before, note)
    emitted = replay(out, [item for item in found if item.entry.address not in rows and item.owned], rows)
    for item in found:
        if item.v3 in saved and item.owned and item.entry.address not in emitted:
            restore(out, item, *saved.pop(item.v3))  # the owner's answer is not carried: the agent's option is no proposal over it
    by_address = {item.entry.address: item for item in found}
    for entry in decisions:
        answers = sequence(mapping(plain(entry.data)).get("answers"))
        item = by_address.get(entry.address)
        run = {step.index for step in item.owned} if item is not None and entry.address in emitted else set()
        why = reasons(item, plan.accepted, proposed=item.v3 in saved, carried=run) if item is not None else {}
        out.answers.extend(
            AnswerRow(
                entry.address, i, i in run, "" if i in run else answer_reason(rows.get(entry.address, ""), why.get(i, ""), answers[i])
            )
            for i in range(len(answers))
        )
        out.notes.extend(
            Note(entry.address, DELEGATED_TO_FABLE, f"answer {i + 1}")
            for i in sorted(run)
            if str(mapping(answers[i]).get("said", "")).startswith("Owner delegated")
        )
        if entry.address in emitted:
            out.fields[:] = [
                FieldRow(r.v1, r.name, CONVERTED) if (r.v1, r.name, r.status) == (entry.address, "answers", AWAITING) else r
                for r in out.fields
            ]
            out.notes[:] = [n for n in out.notes if (n.v1, n.detail) != (entry.address, "answers")]
