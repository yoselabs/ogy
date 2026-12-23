"""Reading one entry must not replay every answer of the base once per decision (ogy show took minutes on ogy's own base)."""

from ogy.effective.assignments import reconstruct_options
from ogy.entries.model import EffectiveAnswer, Prescription, Record


def answers(count: int) -> tuple[EffectiveAnswer, ...]:
    return tuple(EffectiveAnswer(f"event{n:03}", f"decision/d{n}", Record({"id": "yes"}, readonly=True)) for n in range(count))


def test_only_setting_skips_answers_that_set_nothing():
    """Given 200 answers and one that sets a field, the replay holds that one and the last, not 200."""
    fields = [Prescription("event007", "decision/d7", "parameter/hold", ("value",), 5)]
    replay = list(reconstruct_options(answers(200), fields, only_setting=True))
    assert [decision for decision, _ in replay] == ["decision/d7", "decision/d199"]


def test_default_replays_every_answer():
    """The other readers of the prescriptions still get one option per answer."""
    assert len(list(reconstruct_options(answers(200), []))) == 200
