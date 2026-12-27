"""An answer counts once, unasked, only where each side gave the card exactly one answer; a side that went back and forth is
asked about, and which event id sorts first never changes that (decision/same-answer-twice)."""

from __future__ import annotations

from itertools import count
from types import SimpleNamespace

import any_yaml
import pytest
from tests.adapters.test_v3_resolve_screens import answered, card, committed, on, option, says, shop
from tests.events.settling import every_path_settles, merge
from tests.events.test_v3_base_evidence import create

from ogy.adapters.cli import run
from ogy.events import history_events
from ogy.storage.snapshot import load

__all__ = ["shop"]

MADE = {
    "entry": {"parameter/queue-length": {"area": "shop", "says": "Queue length.", "value": 3, "unit": "days"}},
    "part": {"term/animal": {"facts": {"size": {"says": "How big."}}}},
}
ONCE = ("yes",)
BACK = ("yes", "no", "yes")
LEFT = ("yes", "no", "yes", "no")
FLIPS = {"back-once": (BACK, ONCE), "back-back": (BACK, BACK), "left-left": (LEFT, LEFT)}


@pytest.fixture(params=["alices-ids-first", "bobs-ids-first"])
def ids(request, monkeypatch):
    """Sets whose events are being written, so that one person's event ids all sort before the other's."""
    number = count()
    lead = ["5"]
    monkeypatch.setattr(history_events, "uuid4", lambda: SimpleNamespace(hex=f"{lead[0]}{next(number):031x}"))
    first = request.param == "alices-ids-first"

    def writing(name: str) -> None:
        lead[0] = "1" if (name == "Alice") == first else "e"

    writing.alices_first = first
    return writing


def apart(shop, capsys, ids, made: str, sides: tuple[tuple[str, ...], tuple[str, ...]]) -> None:
    animal = {"area": "shop", "says": "Animal.", "facts": {"age": {"says": "Age."}}}
    create(shop / "entries", {"term/animal": animal})
    twin = {"kind": "decision", "id": "twin", **card("Change the room?", option("yes", "Yes", MADE[made]), option("no", "No"))}
    any_yaml.replace(shop / "entries" / "decision" / "twin.yml", twin)
    committed(shop, "Seed", "a card whose answer makes something")
    for name, chosen in zip(("Alice", "Bob"), sides, strict=True):
        ids(name)
        on(shop, name, *[says(capsys, "twin", choice, f"{name} {choice}") for choice in chosen])
    ids("Dan")
    merge(shop, "bob", "alice")
    events = load(shop / "entries").history.events
    led = {name: {key[0] for key, event in events.items() if f"{name} " in str(event.data)} for name in ("Alice", "Bob")}
    assert led == ({"Alice": {"1"}, "Bob": {"e"}} if ids.alices_first else {"Alice": {"e"}, "Bob": {"1"}})  # the ids do take


def check(shop, capsys) -> int:
    capsys.readouterr()
    code = run(["check", str(shop / "entries")])
    assert code in {0, 1}, capsys.readouterr()  # a merge ogy takes never leaves a base that fails to open
    return code


def next_answers_are_taken(shop, capsys) -> None:
    for choice in ("yes", "no", "yes"):
        answered(shop / "entries", capsys, "twin", choice, said=f"later {choice}", name="Dan")
        assert check(shop, capsys) == 0
        committed(shop, "Dan", choice)


@pytest.mark.parametrize("made", list(MADE))
def test_one_answer_from_each_side_counts_once_and_later_answers_are_taken(shop, capsys, ids, made):
    apart(shop, capsys, ids, made, (ONCE, ONCE))
    assert check(shop, capsys) == 0
    next_answers_are_taken(shop, capsys)


@pytest.mark.parametrize("flips", list(FLIPS))
@pytest.mark.parametrize("made", list(MADE))
def test_a_side_that_went_back_and_forth_is_asked(shop, capsys, ids, made, flips):
    apart(shop, capsys, ids, made, FLIPS[flips])
    assert check(shop, capsys) == 1
    assert every_path_settles(shop, capsys) > 1  # every offered choice is taken, and `check` is green after it
