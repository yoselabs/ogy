from ogy.effective.assignments import reconstruct_options
from ogy.entries.model import EffectiveAnswer, Prescription, Record


def answers(count: int) -> tuple[EffectiveAnswer, ...]:
    return tuple(EffectiveAnswer(f"event{n:03}", f"decision/d{n}", Record({"id": "yes"}, readonly=True)) for n in range(count))


def test_only_setting_skips_answers_that_set_nothing():
    fields = [Prescription("event007", "decision/d7", "parameter/hold", ("value",), 5)]
    replay = list(reconstruct_options(answers(200), fields, only_setting=True))
    assert [decision for decision, _ in replay] == ["decision/d7", "decision/d199"]


def test_default_replays_every_answer():
    assert len(list(reconstruct_options(answers(200), []))) == 200
