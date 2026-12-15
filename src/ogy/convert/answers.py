"""Owner answers as v3 answer events (phase 4b). An answer becomes an event only when Git proves what its targets were before it;
every other answer is listed with the reason, never guessed.

Emitted today: a decision with one owner answer, unedited since, whose chosen option sets nothing or only creates entries that did not
exist before the answer. The event is built by v3's own answer code over an in-memory snapshot (review card, receipt, transition,
bases, follows), exactly as `answer_batch` does, with the instant the v1 answer carries."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime

import any_yaml

from ogy.convert.coerce import mapping, sequence, value
from ogy.convert.model import AWAITING, CONVERTED, AnswerRow, Conversion, FieldRow, V1History
from ogy.convert.reader import AREA, LIST_FILES, V1Entry
from ogy.convert.sentinels import strip
from ogy.convert.track import plain
from ogy.v3.answers import answer_data, selections
from ogy.v3.bases import event_bases
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history import extend_history
from ogy.v3.history_events import new_event
from ogy.v3.model import Record, record_data, same_literal, validate_entry
from ogy.v3.review_cards import review_cards
from ogy.v3.review_display import build_receipt
from ogy.v3.snapshot import Snapshot
lazy from ogy.convert.plan import Plan
lazy from ogy.v3.values import Value

KNOWN_ANSWER = frozenset({"chose", "said", "at", "where", "note"})
PLURAL = {kind: file.removesuffix(".yml") for file, kind in LIST_FILES.items()}


@dataclass(frozen=True)
class Sources:
    """What a candidate is judged against: the identity plan, the conversion so far and the v1 history."""

    plan: Plan
    out: Conversion
    history: V1History
    touched: frozenset[str]  # the entries an existing history event (a ledger removal) already names


@dataclass(frozen=True)
class Candidate:
    entry: V1Entry
    v3: str
    answer: dict[str, Value]
    created: tuple[str, ...]


def kb_file(address: str) -> tuple[str, str | None] | None:
    """Where a v1 entry sits below the knowledge base and, for a list file, its id there; None for a part or an address with no file."""
    parts = address.split("/")
    if "#" in address or len(parts) not in {3, 4}:
        return None
    base, kind, ident = ("/".join(parts[:-2]), parts[-2], parts[-1]) if len(parts) == 4 else ("constitution", parts[1], parts[2])
    if kind in PLURAL:
        return f"{base}/{PLURAL[kind]}.yml", ident
    return (f"{base}/{AREA}", None) if kind == "area" else (f"{base}/{kind}/{ident}.yml", None)


def kb_path(address: str) -> str | None:
    found = kb_file(address)
    return found[0] if found else None


def raw_entry(history: V1History, rev: str, address: str) -> dict[str, Value] | None:
    """The entry as it was at `rev`; None when the file or the entry was not there. A revision that cannot be read raises LookupError."""
    found = kb_file(address)
    text = history.read(rev, found[0]) if found else None
    data = any_yaml.load(text) if text else None
    if found and found[1] is not None:
        data = (
            next((item for item in data if isinstance(item, dict) and item.get("id") == found[1]), None) if isinstance(data, list) else None
        )
    return data if isinstance(data, dict) else None


def as_shown(data: dict[str, Value]) -> dict[str, Value]:
    """What the owner chose between: the question and each option's label and effects. The proposal, the reasons, the context and the
    title were not what an answer assented to, and a later rewording of them leaves the answer in force."""
    shown = {
        key: {"label": mapping(body).get("label"), "sets": mapping(body).get("sets")} for key, body in mapping(data.get("options")).items()
    }
    return {"question": data.get("question"), "options": value(shown)}


def instant(raw: Value) -> str | None:
    text = raw.isoformat() if isinstance(raw, datetime) else raw
    try:
        return text if isinstance(text, str) and datetime.fromisoformat(text).utcoffset() is not None else None
    except ValueError:
        return None


def candidate(entry: V1Entry, src: Sources) -> Candidate | str:
    """The one answer of this decision as a candidate for an event, or the reason history cannot establish it."""
    try:
        return judged(entry, src)
    except LookupError:
        return "Git history is incomplete here: a revision of the answer or its parent could not be read"


def unproven(then: dict[str, Value] | None, parent: dict[str, Value] | None, answer: dict[str, Value], now: dict[str, Value]) -> str:
    """Why the decision at the answer commit is not the decision the owner answered and the converter holds; empty when it is."""
    if then is None or not same_literal(as_shown(then), as_shown(now)) or instant(answer.get("at")) is None:
        return "the question or an option was edited after the answer: the options the owner saw are not the converted ones"
    proposal = then.get("proposal")
    if then.get("answers") != [answer] or (proposal is not None and (parent is None or parent.get("proposal") != proposal)):
        return "the answer commit also wrote the proposal, so what it created cannot be told from what the proposal created"
    return ""


def owner_answer(answers: list[Value], v3: str, src: Sources) -> str:
    """Why the decision's answers are not one plain owner answer; empty when they are."""
    answer = answers[0]
    if len(answers) != 1:
        return f"{len(answers)} answers: a chain of switches needs the replay of each step"
    if not isinstance(answer, dict) or "delegated" in answer:
        return "answered under a delegation: an agent's answer, not the owner's"
    if not answer.keys() <= KNOWN_ANSWER or v3 in src.touched:
        return "the answer carries a field with no v3 home, or a ledger removal already touches the decision"
    return ""


def judged(entry: V1Entry, src: Sources) -> Candidate | str:
    data = mapping(plain(entry.data))
    answers = sequence(data.get("answers"))
    v3 = src.plan.accepted.get(entry.address)
    if not answers or v3 is None or v3 not in src.out.entries:
        return "the decision has no converted entry"
    answer = mapping(answers[0])
    if why := owner_answer(answers, v3, src):
        return why
    path = kb_path(entry.address)
    commits = src.history.answer_commits(path) if path else []
    if len(commits) != 1 or commits[0][1] != 1:
        return "the answer is not in exactly one commit with one answer"
    rev = commits[0][0]
    then, parent = raw_entry(src.history, rev, entry.address), raw_entry(src.history, f"{rev}^", entry.address)
    why = unproven(then, parent, answer, data)
    if why or then is None:
        return why
    return created_targets(Candidate(entry, v3, answer, ()), then, rev, src)


def created_targets(item: Candidate, then: dict[str, Value], rev: str, src: Sources) -> Candidate | str:
    """The candidate with the targets its chosen option creates, or why a target's before-image is not proven."""
    option = mapping(mapping(then.get("options")).get(str(item.answer.get("chose"))))
    if not option:
        return "the chosen option is not in the decision"
    kept = mapping(option_of(src.out, item).get("sets"))
    created: list[str] = []
    for target, patch in mapping(option.get("sets")).items():
        target_v3 = src.plan.accepted.get(target)
        if patch is None or target_v3 is None or kb_path(target) is None:
            return f"the effect on {target} is a deletion, a part or has no v3 entry (a listed loss)"
        if raw_entry(src.history, f"{rev}^", target) is not None or raw_entry(src.history, rev, target) is None:
            return f"{target} existed before the answer or was not created by it: its independent content needs the next step"
        if target_v3 not in kept or target_v3 not in src.out.entries or target_v3 in src.touched:
            return f"the effect on {target} did not convert"
        created.append(target_v3)
    return replace(item, created=tuple(created))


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


def option_of(out: Conversion, item: Candidate) -> dict[str, Value]:
    """The converted option the owner chose, or an empty mapping when the converter holds none."""
    options = (mapping(option) for option in sequence(out.entries[item.v3].get("options")))
    return next((option for option in options if option.get("id") == item.answer.get("chose")), {})


def live(out: Conversion, address: str) -> Record:
    return validate_entry(strip(out.entries[address]), address)


def event_of(out: Conversion, item: Candidate, current: Snapshot, chained: Snapshot) -> tuple[str, Record, dict[str, Value]]:
    """One answer through v3's own code: the review card and receipt, the transition, then the bases following earlier events."""
    said = str(item.answer["said"])
    member: dict[str, Value] = {"decision": item.v3, "option": str(item.answer["chose"]), "said": said}
    if item.answer.get("note"):
        member["note"] = str(item.answer["note"])
    choice = selections([member], said)[0]
    receipt = build_receipt(review_cards(current, [item.v3]))
    where = str(item.answer.get("where") or "unknown")
    data, retained = answer_data(current, choice, receipt, said=said, where=where, by="owner", delegated=None)
    completed = event_bases(chained, data, initializes=frozenset(item.created))
    before, after = mapping(completed["before"]), mapping(completed["after"])
    if before.keys() != {item.v3, *item.created}:
        message = "the transition touches other entries than the option names"
        raise ValueError(message)
    for target in item.created:
        if after[target] != fingerprint(record_data(live(out, target))) or before[target] is not None:
            message = f"replaying the answer does not reproduce the converted {target}"
            raise ValueError(message)
    identity, event = new_event(completed, at=instant(item.answer.get("at")))
    return identity, event, retained


def replay(out: Conversion, found: list[Candidate], rows: dict[str, str]) -> set[str]:
    """Replay every candidate against the converted base with its created targets taken away; the ones v3 refuses are listed."""
    created = {target for item in found for target in item.created}
    placed: dict[str, dict[str, Value]] = {}
    for item in found:
        sets = mapping(option_of(out, item).get("sets"))
        placed[item.entry.address] = {target: sets[target] for target in item.created}
        for target in item.created:
            sets[target] = {"area": out.entries[target]["area"], **mapping(sets[target])}
    records: dict[str, Record] = {}
    for address, data in out.entries.items():
        try:
            records[address] = validate_entry(strip(data), address)
        except ValueError:
            continue
    current = Snapshot(entries={a: r for a, r in records.items() if a not in created})
    chained = current
    events: dict[str, Value] = {}
    emitted: set[str] = set()
    for item in found:
        try:
            identity, event, retained = event_of(out, item, current, chained)
        except (ValueError, KeyError) as error:
            rows[item.entry.address] = f"v3 could not replay the answer: {error}"
            mapping(option_of(out, item).get("sets")).update(placed[item.entry.address])  # a listed answer leaves its option as converted
            continue
        events[identity] = record_data(event)
        out.content.update({key: mapping(item) for key, item in retained.items()})
        chained = replace(current, history=extend_history(current.history, events, {}))
        emitted.add(item.entry.address)
    out.events.update({key: mapping(item) for key, item in events.items()})
    return emitted


def emit_answers(out: Conversion, entries: list[V1Entry], plan: Plan, history: V1History | None) -> None:
    """Add one answer event per v1 owner answer history proves, and one listed row for each answer it does not."""
    decisions = [e for e in entries if e.kind == "decision" and mapping(plain(e.data)).get("answers")]
    rows: dict[str, str] = {}
    found: list[Candidate] = []
    touched = frozenset(address for event in out.events.values() for address in mapping(event["before"]))
    sources = Sources(plan, out, history, touched) if history is not None else None
    for entry in decisions:
        got = candidate(entry, sources) if sources is not None else "no Git history was given"
        if isinstance(got, str):
            rows[entry.address] = got
        else:
            found.append(got)
    clashing(found, rows, out.entries)
    emitted = replay(out, [item for item in found if item.entry.address not in rows], rows)
    for entry in decisions:
        count = len(sequence(mapping(plain(entry.data)).get("answers")))
        out.answers.extend(AnswerRow(entry.address, i, entry.address in emitted, rows.get(entry.address, "")) for i in range(count))
        if entry.address in emitted:
            out.fields[:] = [
                FieldRow(r.v1, r.name, CONVERTED) if (r.v1, r.name, r.status) == (entry.address, "answers", AWAITING) else r
                for r in out.fields
            ]
            out.notes[:] = [n for n in out.notes if (n.v1, n.detail) != (entry.address, "answers")]
