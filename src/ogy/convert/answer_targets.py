"""The targets an owner answer touches, proven from Git: each target the chosen option names is created by the answer (absent before it),
confirmed by it (written before, held as the option prescribes, only `agreed` changed), or an effect the converted option does not hold
(a merged rule, a part, a removed id), which is skipped once Git shows the target as the option prescribes."""

from __future__ import annotations

from dataclasses import dataclass, replace

from ogy.convert.answer_types import Candidate, Sources, Step, converted_option, current_target, raw_entry, raw_target, readable
from ogy.convert.coerce import mapping, value
from ogy.v3.model import same_literal
lazy from ogy.v3.values import Value

STAMP = frozenset({"agreed"})  # what an answer commit writes into a target it confirms
PART_FIELDS = frozenset({"ends", "steps"})  # a workflow's lists, rewritten when the same option names one of its parts


def holds_patch(entry: dict[str, Value] | None, patch: Value) -> bool:
    """The entry carries every field of the patch with the patch's value; a null patch holds when there is no entry."""
    if patch is None:
        return entry is None
    return entry is not None and all(key in entry and same_literal(value(entry[key]), value(item)) for key, item in mapping(patch).items())


def refused_by_clash(target: str, src: Sources) -> bool:
    """The target or the entry it is a part of was refused for an id clash: its fate waits for the clash decision."""
    return any(target == address or target.startswith(f"{address}/") for address in src.plan.refused)


def unchanged(before: dict[str, Value], after: dict[str, Value], target: str, sets: dict[str, Value]) -> bool:
    """Only the stamp changed between the two images (and a workflow's part lists, when the option also names one of its parts)."""
    free = STAMP | (PART_FIELDS if any(other.startswith(f"{target}/") for other in sets) else frozenset())
    keys = (before.keys() | after.keys()) - free
    return all(same_literal(value(before.get(key)), value(after.get(key))) for key in keys)


def skipped(target: str, patch: Value, step: Step, src: Sources) -> str:
    """Why a target the converted option does not hold cannot be skipped; empty when Git shows it as the option prescribes."""
    if not readable(target):
        return f"{target} is a part the proof cannot read from Git"
    if not holds_patch(raw_target(src.history, step.rev, target), patch):
        return f"{target} was not left as the option prescribes: an independent edit rode in the answer commit"
    now = current_target(src.current, target)
    if patch is not None and now is not None and not holds_patch(now, patch):
        return f"{target} no longer reads as the option prescribes"
    return ""


@dataclass(frozen=True)
class Ask:
    """The answer being proven: its step, the candidate so far, the sources, the option's raw effects and the converted ones."""

    step: Step
    item: Candidate
    src: Sources
    sets: dict[str, Value]
    holds: dict[str, Value]


def images(target: str, target_v3: str, ask: Ask) -> tuple[dict[str, Value] | None, dict[str, Value] | None] | str:
    """The target's image before the answer and after it, or why the first one is not the one the earlier answer left."""
    history, rev = ask.src.history, ask.step.rev
    before, after = raw_entry(history, f"{rev}^", target), raw_entry(history, rev, target)
    if target_v3 in ask.item.created and not same_literal(value(raw_entry(history, ask.item.steps[-1].rev, target)), value(before)):
        return f"{target} was edited between two answers: its before-image is not the one the earlier answer left"
    return before, after


def prove(target: str, patch: Value, target_v3: str, ask: Ask) -> str | tuple[str, str]:
    """("create", v3) or ("confirm", v3) for a target the option holds, or the reason the answer is listed."""
    got = images(target, target_v3, ask)
    if isinstance(got, str):
        return got
    before, after = got
    again = target_v3 in ask.item.created
    if before is not None and after is not None and not again:
        if holds_patch(before, patch) and unchanged(before, after, target, ask.sets) and holds_patch(after, patch):
            return "confirm", target_v3
        return f"{target} existed before the answer and the answer commit changed more than its stamp"
    if not again and (before is not None or after is None):
        return f"{target} existed before the answer or was not created by it: its independent content needs the next step"
    if after is None or not same_literal(value({key: field for key, field in after.items() if key != "id"}), value(patch)):
        return f"{target} was not left as the option prescribes: an independent edit rode in the answer commit"
    return "create", target_v3


def judge(target: str, patch: Value, ask: Ask) -> str | tuple[str, str]:
    """What the answer does to one target: ("skip", ""), ("create", v3) or ("confirm", v3); a string is the reason the answer is listed."""
    if refused_by_clash(target, ask.src):
        return f"the effect on {target} waits for the id-clash decision: its entry was refused"
    target_v3 = ask.src.plan.accepted.get(target)
    if target_v3 is None or target_v3 not in ask.holds:
        return skipped(target, patch, ask.step, ask.src) or ("skip", "")
    if target_v3 not in ask.src.out.entries or target_v3 in ask.src.touched or patch is None:
        return f"the effect on {target} did not convert"
    return prove(target, patch, target_v3, ask)


def created_targets(step: Step, sets: dict[str, Value], item: Candidate, src: Sources) -> Step | str:
    """The step with the targets its option creates and confirms, or why a target's before-image is not proven."""
    holds = mapping(converted_option(src.out, item.v3, step.answer.get("chose")).get("sets"))
    ask = Ask(step, item, src, sets, holds)
    created: list[str] = []
    confirmed: list[str] = []
    held: list[tuple[str, dict[str, Value]]] = []
    for target, patch in sets.items():
        verdict = judge(target, patch, ask)
        if isinstance(verdict, str):
            return verdict
        kind, v3 = verdict
        if kind in {"create", "confirm"}:
            held.append((target, mapping(patch)))
        if kind == "create" and v3 not in item.created:
            created.append(v3)
        elif kind == "confirm":
            confirmed.append(v3)
    return replace(step, created=tuple(created), confirmed=tuple(confirmed), held=tuple(held))
