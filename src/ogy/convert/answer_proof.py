"""What Git proves about a v1 owner answer: the answers of one decision, each in a commit of its own, the decision as the owner saw it,
and the targets each answer created. A decision is a candidate for events only when every step is proven; the reason it is not goes
into the answer report, never a guess."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import any_yaml

from ogy.convert.coerce import mapping, sequence, value
from ogy.convert.reader import AREA, LIST_FILES
from ogy.convert.track import plain
from ogy.v3.model import same_literal
lazy from ogy.convert.model import Conversion, V1History
lazy from ogy.convert.plan import Plan
lazy from ogy.convert.reader import V1Entry
lazy from ogy.v3.values import Value

KNOWN_ANSWER = frozenset({"chose", "said", "at", "where", "note"})
LEGACY_ANSWER = frozenset({"from"})  # v1 wrote it once and dropped it; any other field that differs from history is a change
PLURAL = {kind: file.removesuffix(".yml") for file, kind in LIST_FILES.items()}


@dataclass(frozen=True)
class Sources:
    """What a candidate is judged against: the identity plan, the conversion so far and the v1 history."""

    plan: Plan
    out: Conversion
    history: V1History
    touched: frozenset[str]  # the entries an existing history event (a ledger removal) already names


@dataclass(frozen=True)
class Step:
    """One answer of a decision and the targets it creates (those absent before it)."""

    answer: dict[str, Value]
    created: tuple[str, ...]
    rev: str = ""  # the commit that wrote the answer


@dataclass(frozen=True)
class Candidate:
    entry: V1Entry
    v3: str
    steps: tuple[Step, ...]

    @property
    def created(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(target for step in self.steps for target in step.created))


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
    """What the owner chose between: the question and each option's label and effects. The receipt of an event keeps the decision as the
    converter holds it, so every option must read as the owner saw it. The proposal, the reasons, the context and the title were not
    assented to, and a later rewording of them leaves the answer in force."""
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


def converted_option(out: Conversion, v3: str, chose: Value) -> dict[str, Value]:
    """The converted option an answer chose, or an empty mapping when the converter holds none."""
    options = (mapping(option) for option in sequence(out.entries[v3].get("options")))
    return next((option for option in options if option.get("id") == chose), {})


def kept(answers: list[Value]) -> list[dict[str, Value]]:
    """The answers as history can be compared with the current ones: without the legacy field v1 dropped, with everything else."""
    return [{key: item for key, item in mapping(answer).items() if key not in LEGACY_ANSWER} for answer in answers]


def candidate(entry: V1Entry, src: Sources) -> Candidate | str:
    """The decision's answers as a candidate for events, or the reason history cannot establish them."""
    try:
        return judged(entry, src)
    except LookupError:
        return "Git history is incomplete here: a revision of an answer or its parent could not be read"


def owner_only(answers: list[Value]) -> str:
    """Why these answers are not plain owner answers; empty when they are."""
    if any("delegated" in mapping(answer) for answer in answers):
        return "answered under a delegation: an agent's answer, not the owner's"
    if any(not mapping(a) or not mapping(a).keys() <= KNOWN_ANSWER or not {"chose", "said"} <= mapping(a).keys() for a in answers):
        return "an answer carries a field with no v3 home"
    return ""


def judged(entry: V1Entry, src: Sources) -> Candidate | str:
    data = mapping(plain(entry.data))
    answers = sequence(data.get("answers"))
    v3 = src.plan.accepted.get(entry.address)
    if not answers or v3 is None or v3 not in src.out.entries:
        return "the decision has no converted entry"
    if v3 in src.touched:
        return "a ledger removal already touches the decision"
    if why := owner_only(answers):
        return why
    path = kb_path(entry.address)
    commits = src.history.answer_commits(path) if path else []
    if [count for _, count in commits] != [1] * len(answers):
        return "the answers are not each in a commit of their own"
    steps: list[Step] = []
    for index, (rev, _count) in enumerate(commits):
        got = step_proof(Candidate(entry, v3, tuple(steps)), data, index, rev, src)
        if isinstance(got, str):
            return got
        steps.append(got)
    return Candidate(entry, v3, tuple(steps))


def step_proof(item: Candidate, data: dict[str, Value], index: int, rev: str, src: Sources) -> Step | str:
    """The answer at `index` as it stood in its commit, or why it is not the answer the converter holds."""
    answers = sequence(data.get("answers"))
    answer = mapping(answers[index])
    then, parent = raw_entry(src.history, rev, item.entry.address), raw_entry(src.history, f"{rev}^", item.entry.address)
    if then is None or instant(answer.get("at")) is None or kept(sequence(then.get("answers"))) != kept(answers[: index + 1]):
        return "Git does not show this answer as the current one at its commit"
    if not same_literal(as_shown(then), as_shown(data)):
        return "the question or an option was edited after the answer: the options the owner saw are not the converted ones"
    sets = mapping(mapping(mapping(then.get("options")).get(str(answer.get("chose")))).get("sets"))
    if not sets:
        return Step(answer, (), rev)
    proposal = then.get("proposal")
    if proposal is not None and (parent is None or parent.get("proposal") != proposal):
        return "the answer commit also wrote the proposal, so what it created cannot be told from what the proposal created"
    return created_targets(Step(answer, (), rev), sets, item, src)


def created_targets(step: Step, sets: dict[str, Value], item: Candidate, src: Sources) -> Step | str:
    """The step with the targets its option creates, or why a target's before-image is not proven."""
    holds = mapping(converted_option(src.out, item.v3, step.answer.get("chose")).get("sets"))
    created: list[str] = []
    for target, patch in sets.items():
        target_v3 = src.plan.accepted.get(target)
        if patch is None or target_v3 is None or kb_path(target) is None:
            return f"the effect on {target} is a deletion, a part or has no v3 entry (a listed loss)"
        if target_v3 not in holds or target_v3 not in src.out.entries or target_v3 in src.touched:
            return f"the effect on {target} did not convert"
        before, after = raw_entry(src.history, f"{step.rev}^", target), raw_entry(src.history, step.rev, target)
        if target_v3 in item.created:
            if not same_literal(value(raw_entry(src.history, item.steps[-1].rev, target)), value(before)):
                return f"{target} was edited between two answers: its before-image is not the one the earlier answer left"
        elif before is not None or after is None:
            return f"{target} existed before the answer or was not created by it: its independent content needs the next step"
        if after is None or not same_literal(value({key: item for key, item in after.items() if key != "id"}), value(patch)):
            return f"{target} was not left as the option prescribes: an independent edit rode in the answer commit"
        if target_v3 not in item.created:
            created.append(target_v3)
    return Step(step.answer, tuple(created), step.rev)
