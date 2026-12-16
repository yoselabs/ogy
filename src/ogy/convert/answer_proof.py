"""What Git proves about a v1 owner answer: the answers of one decision, each in a commit of its own, the decision as the owner saw it,
and the targets each answer created. The owner answers that end the decision and are all proven are its candidate for events (the longest
such run); an answer given under a delegation is kept as a step so the next one's before-image is what it left, and is never an event.
The reason an answer is not carried goes into the answer report, never a guess."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from itertools import pairwise

import any_yaml

from ogy.convert.answer_targets import created_targets, holds_patch
from ogy.convert.answer_types import Candidate, Sources, Step, current_target, kb_path, raw_entry
from ogy.convert.coerce import mapping, sequence, value
from ogy.convert.track import plain
from ogy.v3.model import same_literal
lazy from ogy.convert.reader import V1Entry
lazy from ogy.v3.values import Value

KNOWN_ANSWER = frozenset({"chose", "said", "at", "where", "note"})
OPTION_NOTES = frozenset({"decided", "decided_of"})  # v1 option fields that carry no meaning (src/ogy/ontologies/software/kinds/option.yml)
HELD_OPTION = frozenset({"label", "sets"})  # the option fields v3 holds; a chosen option with any other meaning is listed
AGENT_ANSWER = KNOWN_ANSWER | {"delegated"}
LEGACY_ANSWER = frozenset({"from"})  # v1 wrote it once and dropped it; any other field that differs from history is a change


SHARED = "the answer shares its commit with another answer: what each one changed cannot be told apart"


def as_shown(data: dict[str, Value], *, settled: str | None = None) -> dict[str, Value]:
    """What the owner read: the question, every option with all its fields (`label`, `decided`, `sets`, `keeps`, `delegates`, `declares`;
    only the `decided_of` fingerprint is derived) and the proposal. The receipt of an event keeps the decision as the converter holds it, so
    all of it must read as the owner saw it. `settled` names the option the answer chose when it had no `decided` line before: the line is
    written with the answer, so it is left out when the decision before the answer is compared with the decision in the answer's commit."""
    shown = {
        key: {k: v for k, v in mapping(body).items() if k not in OPTION_NOTES - {"decided"} and not (k == "decided" and key == settled)}
        for key, body in mapping(data.get("options")).items()
    }
    return {"question": data.get("question"), "options": value(shown), "proposal": value(data.get("proposal"))}


def unstated(then: Value, now: Value) -> dict[str, Value]:
    """The option as it reads today, without a `decided` line the option did not yet have when the owner answered: a line added later is the
    record of an agreement, not a change of what the owner read; a line that was there and was reworded or dropped stays a difference."""
    return {k: v for k, v in mapping(now).items() if k != "decided" or "decided" in mapping(then)}


def stood(then: dict[str, Value], now: dict[str, Value]) -> tuple[str, ...] | None:
    """The options the owner saw when the question and each of them still read the same today: () when they are all of today's options,
    their ids when options were added since, None when the question or one of them was edited or removed."""
    seen, today = as_shown(then), as_shown(now)
    mine, held = mapping(seen["options"]), mapping(today["options"])
    if not same_literal(seen["question"], today["question"]) or not mine.keys() <= held.keys():
        return None
    if not same_literal(seen["proposal"], today["proposal"]):
        return None
    if any(not same_literal(value(mine[key]), value(unstated(mine[key], held[key]))) for key in mine):
        return None
    return tuple(mine) if mine.keys() != held.keys() else ()


def moment(raw: Value) -> datetime | None:
    """An answer's time as an aware datetime, or None when it has none or no zone."""
    text = raw.isoformat() if isinstance(raw, datetime) else raw
    try:
        parsed = datetime.fromisoformat(text) if isinstance(text, str) else None
    except ValueError:
        return None
    return parsed if parsed is not None and parsed.utcoffset() is not None else None


def instant(raw: Value) -> str | None:
    """The text of an answer's time, or None when `moment` finds none."""
    return (raw.isoformat() if isinstance(raw, datetime) else str(raw)) if moment(raw) is not None else None


def kept(answers: list[Value]) -> list[dict[str, Value]]:
    """The answers as history can be compared with the current ones: without the legacy field v1 dropped, with everything else."""
    return [{key: item for key, item in mapping(answer).items() if key not in LEGACY_ANSWER} for answer in answers]


def owners(answers: list[Value]) -> list[Value]:
    """The answers the owner gave: `ogy move` rewrites the address an agent answer names, so only these are compared with history."""
    return [answer for answer in answers if "delegated" not in mapping(answer)]


def candidate(entry: V1Entry, src: Sources) -> Candidate | str:
    """The decision's answers as a candidate for events, or the reason history cannot establish them."""
    try:
        return judged(entry, src)
    except LookupError, any_yaml.YAMLError:
        return "Git history is incomplete here: a revision of an answer or its parent could not be read or parsed"


def owner_only(answers: list[Value]) -> str:
    """Why these answers cannot be read as owner answers and agent answers; empty when they can."""
    for answer in map(mapping, answers):
        allowed = AGENT_ANSWER if "delegated" in answer else KNOWN_ANSWER
        if not answer or not answer.keys() <= allowed or not {"chose", "said"} <= answer.keys():
            return "an answer carries a field with no v3 home"
    times = [moment(mapping(answer).get("at")) for answer in answers if "delegated" not in mapping(answer)]
    if any(earlier is not None and later is not None and later <= earlier for earlier, later in pairwise(times)):
        return "the owner's answers are not in the order of their times: v1 keeps the newest, v3 replays in order"
    return ""


def unfit(entry: V1Entry, v3: str | None, answers: list[Value], src: Sources) -> str:
    """Why the decision's answers cannot be read from Git at all; empty when they can."""
    if not answers or v3 is None or v3 not in src.out.entries:
        return "the decision has no converted entry"
    if v3 in src.touched:
        return "a ledger removal already touches the decision"
    path = kb_path(entry.address)
    if path and src.history.moved(path):
        return "the decision was moved: its history before the move is not followed, so the question the owner answered cannot be proven"
    return owner_only(answers)


def judged(entry: V1Entry, src: Sources) -> Candidate | str:
    data = mapping(plain(entry.data))
    answers = sequence(data.get("answers"))
    v3 = src.plan.accepted.get(entry.address)
    if why := unfit(entry, v3, answers, src):
        return why
    path = kb_path(entry.address)
    commits = src.history.answer_commits(path) if path else []
    revs = [(rev, count > 1) for rev, count in commits for _ in range(count)]
    if len(revs) != len(answers):
        return "Git does not account for the answers: the commits that wrote them do not add up to the decision's answers"
    steps: list[Step] = []
    notes: dict[int, str] = {}
    for index, (rev, shared) in enumerate(revs):
        if "delegated" in mapping(answers[index]):
            steps.append(Step(mapping(answers[index]), (), rev, index=index, agent=True))
            continue
        got = step_proof(Candidate(entry, str(v3), tuple(steps)), data, index, rev, src) if not shared else SHARED
        if isinstance(got, str):
            notes[index] = got
            steps = []  # the run that ends the decision starts after an answer that is not proven
        else:
            steps.append(replace(got, index=index))
    item = Candidate(entry, str(v3), tuple(steps), notes)
    return drifted(item, src) or item


def drifted(item: Candidate, src: Sources) -> str:
    """Why a target the owner's answers created or confirmed no longer reads as the last of them left it, whatever v3 can tell apart; empty
    when each still does. A later change (an agent's, or an edit) must not be attributed to the owner's answer."""
    last: dict[str, dict[str, Value]] = {}
    for step in item.owned:
        last.update(step.held)
    for target, patch in last.items():
        if not holds_patch(current_target(src.current, target), patch):
            return f"{target} reads otherwise today than the owner's answer left it: a later change would be attributed to the owner"
    return ""


def options_seen(then: dict[str, Value], parent: dict[str, Value] | None, data: dict[str, Value], chose: str) -> tuple[str, ...] | str:
    """The options the owner saw (see `stood`), or why what the owner saw is not the converted decision."""
    shown = stood(then, data)
    if shown is None:
        return "the question, an option, its decided line or the proposal was edited after the answer: not what the owner saw"
    if parent is None:
        return "the answer commit also created the decision: what the owner saw before it cannot be compared"
    fresh = (
        None if "decided" in mapping(mapping(parent.get("options")).get(chose)) else chose
    )  # a line the parent had cannot change with it
    if not same_literal(as_shown(parent, settled=fresh), as_shown(then, settled=fresh)):
        return "the answer commit also edited the question, an option or the proposal: what the owner saw is not what it holds"
    return shown


def step_proof(item: Candidate, data: dict[str, Value], index: int, rev: str, src: Sources) -> Step | str:
    """The answer at `index` as it stood in its commit, or why it is not the answer the converter holds."""
    answers = sequence(data.get("answers"))
    answer = mapping(answers[index])
    then, parent = raw_entry(src.history, rev, item.entry.address), raw_entry(src.history, f"{rev}^", item.entry.address)
    if (
        then is None
        or instant(answer.get("at")) is None
        or kept(owners(sequence(then.get("answers")))) != kept(owners(answers[: index + 1]))
    ):
        return "Git does not show this answer as the current one at its commit"
    shown = options_seen(then, parent, data, str(answer.get("chose")))
    if isinstance(shown, str):
        return shown
    chosen = mapping(mapping(then.get("options")).get(str(answer.get("chose"))))
    if not chosen.keys() <= HELD_OPTION | OPTION_NOTES:
        return "the chosen option carries meaning v3 does not hold here (delegates, declares or keeps)"
    sets = mapping(chosen.get("sets"))
    if not sets:
        return Step(answer, (), rev, shown=shown)
    return created_targets(Step(answer, (), rev, shown=shown), sets, item, src)
