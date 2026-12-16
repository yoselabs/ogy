"""What the answer report says of each answer a candidate does not carry, and what an agent's answer that is still in force leaves behind:
nothing when its option sets what the owner's answer set, the decision's pending proposal otherwise (owner-wins: the owner's answer is
effective, the agent's change waits for the owner). No `delegates` grant and no agent event is ever written."""

from __future__ import annotations

from ogy.convert.answer_types import Candidate, converted_option
from ogy.convert.coerce import mapping, sequence, value
from ogy.convert.track import plain
from ogy.v3.model import same_literal
lazy from ogy.convert.model import Conversion
lazy from ogy.v3.values import Value


def sets_of(out: Conversion, item: Candidate, chose: Value) -> Value:
    """What the converted option an answer chose sets; an option that sets nothing and no option at all read the same."""
    return value(mapping(converted_option(out, item.v3, chose).get("sets")))


def in_force(answers: list[Value]) -> dict[str, Value] | None:
    """The agent's answer v1 reads as the decision's answer: the last one, when it is an agent's."""
    last = mapping(answers[-1]) if answers else {}
    return last if "delegated" in last else None


def last_owner(answers: list[Value]) -> int | None:
    return next((i for i in reversed(range(len(answers))) if "delegated" not in mapping(answers[i])), None)


def pending(out: Conversion, item: Candidate) -> dict[str, Value] | None:
    """The proposal an agent's answer in force leaves the decision, or None when it changes nothing: the decision has no owner answer,
    or the owner's answer is carried and the agent's option sets something else."""
    answers = sequence(mapping(plain(item.entry.data)).get("answers"))
    agent, owner = in_force(answers), last_owner(answers)
    if agent is None or (owner is not None and not item.owned):
        return None
    chose = agent.get("chose")
    if owner is not None and same_literal(sets_of(out, item, chose), sets_of(out, item, mapping(answers[owner]).get("chose"))):
        return None
    if not any(mapping(option).get("id") == chose for option in sequence(out.entries[item.v3].get("options"))):
        return None
    old = mapping(out.entries[item.v3].get("proposal"))
    why = f"Answered by the agent under {agent['delegated']} on {str(agent.get('at'))[:10]} (paraphrase: {agent.get('said')})"
    if old.get("chose") not in {None, chose}:
        why += f"; v1 proposed {old['chose']}"
    return {**old, "chose": chose, "why": why}


def agent_reason(out: Conversion, item: Candidate, answers: list[Value], index: int, *, proposed: bool) -> str:
    answer = mapping(answers[index])
    text = f"agent answer under {answer['delegated']}: not carried"
    owner = last_owner(answers)
    if owner is not None and owner > index:
        return f"{text}; superseded by the owner's answer {owner + 1}"
    if index < len(answers) - 1:
        return f"{text}; superseded by a later agent answer"
    if owner is not None and same_literal(
        sets_of(out, item, answer.get("chose")), sets_of(out, item, mapping(answers[owner]).get("chose"))
    ):
        return f"{text}; no v3 effect: its option sets what the owner's answer {owner + 1} sets, and that answer stays in force"
    return f"{text}; in force in v1" + ("; its option is the decision's pending proposal" if proposed else "")


def reasons(out: Conversion, item: Candidate, *, proposed: bool) -> dict[int, str]:
    """Why each answer the candidate does not carry is listed, by answer index."""
    answers = sequence(mapping(plain(item.entry.data)).get("answers"))
    run = {step.index for step in item.owned}
    owner = last_owner(answers)
    found: dict[int, str] = {}
    for index, answer in enumerate(answers):
        if "delegated" in mapping(answer):
            found[index] = agent_reason(out, item, answers, index, proposed=proposed)
        elif index not in run:
            found[index] = (
                item.notes.get(index, "")
                if index == owner
                else f"superseded by the owner's answer {(owner or 0) + 1} of this decision; not replayed"
            )
    return found
