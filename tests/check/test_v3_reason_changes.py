"""A decision whose reason changed is work again, read through `ogy check` (decision reason-changed-is-work)."""

import re

import pytest
from tests.review.test_v3_receipts import persist_snapshot, shop
from tests.v3_records import command_answer, tomorrow

from ogy.adapters.cli import run
from ogy.entries.model import Record, Value
from ogy.review.review_cards import review_cards
from ogy.storage.snapshot import load


@pytest.fixture
def base(tmp_path):
    """`cause` is cited by `citer`, `citer` by `second`; `reader` uses the parameter `cause` sets."""
    snapshot = shop()
    del snapshot.entries["decision/policy"]
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop", "says": "Shop."}))
    snapshot.add(Record({"kind": "pain", "id": "slow", "area": "shop", "says": "Holds run long.", "wanted": "Short holds."}))
    snapshot.entries["parameter/hold"].write("because", ["pain/slow"])
    holds: list[Value] = [{"id": key, "sets": {"parameter/hold": {"value": value}}} for key, value in (("five", 5), ("three", 3))]
    decisions: dict[str, dict[str, Value]] = {
        "cause": {"because": ["pain/slow"], "options": holds},
        "citer": {"because": ["decision/cause"], "options": [{"id": "keep"}, {"id": "drop"}]},
        "second": {"because": ["decision/citer"], "options": [{"id": "yes"}]},
        "reader": {"because": ["pain/slow"], "uses": ["parameter/hold"], "options": [{"id": "yes"}]},
    }
    for name, fields in decisions.items():
        snapshot.add(Record({"kind": "decision", "id": name, "area": "shop", "says": f"Question {name}?", **fields}))
    root = tmp_path / "entries"
    persist_snapshot(root, snapshot)
    return root


def answer(root, capsys, *choices):
    for choice in choices:
        name, option = choice.split("=")
        assert command_answer(root, f"decision/{name}", option) == 0, capsys.readouterr()


def checked(root, capsys):
    capsys.readouterr()
    assert run(["check", str(root)]) == 0
    return capsys.readouterr().out


def rows(out):
    return set(re.findall(r"^decision/(\w+)#reason-changed/decision/(\w+): to ask", out, re.MULTILINE))


def settled(out):
    return set(re.findall(r"^decision/(\w+)#effective/\S+: settled", out, re.MULTILINE))


def test_a_changed_reason_lists_the_direct_citer_until_it_flips_back(base, capsys):
    answer(base, capsys, "cause=five", "citer=keep", "second=yes")
    assert not rows(checked(base, capsys))

    answer(base, capsys, "cause=three")
    out = checked(base, capsys)
    assert run(["review", str(base)]) == 0
    reviewed = capsys.readouterr().out
    assert "[decision/citer], answered while" in reviewed
    assert "Card: decision/citer" not in reviewed  # listed to confirm, not a reopened card: `because` reopens nothing
    assert rows(out) == {("citer", "cause")}
    assert "decision/cause is now three, was five" in out
    assert settled(out) == {"cause", "second"}

    answer(base, capsys, "cause=five")
    out = checked(base, capsys)
    assert not rows(out)
    assert settled(out) == {"cause", "citer", "second"}


@pytest.mark.parametrize("again", ["keep", "drop"])
def test_answering_or_confirming_the_citer_clears_the_row(base, capsys, again):
    answer(base, capsys, "cause=five", "citer=keep", "cause=three", f"citer={again}")

    assert not rows(checked(base, capsys))


def test_confirming_the_cited_decision_is_no_change(base, capsys):
    answer(base, capsys, "cause=five", "citer=keep", "cause=five")

    assert not rows(checked(base, capsys))


@pytest.mark.parametrize(
    ("choices", "expected"),
    [
        (("citer=keep",), set()),  # the cited decision was never answered
        (("citer=keep", "cause=five"), set()),  # its first answer is not "another option"
        (("citer=keep", "cause=five", "cause=three"), {("citer", "cause")}),
        (("citer=keep", "cause=five", "cause=three", "cause=five"), set()),
    ],
)
def test_a_reason_answered_only_after_its_citer_is_compared_with_its_first_answer(base, capsys, choices, expected):
    answer(base, capsys, *choices)

    assert rows(checked(base, capsys)) == expected


def test_a_conditional_answer_to_the_cited_decision_is_no_change(base, capsys):
    answer(base, capsys, "cause=five", "citer=keep")
    seen = review_cards(load(base), ["decision/cause"]).fingerprint

    conditional = ["answer", str(base), "decision/cause", "three", "--until", tomorrow(), "--seen", seen]
    assert run([*conditional, "--said", "If it holds.", "--by", "owner"]) == 0

    assert not rows(checked(base, capsys))


def test_check_does_not_call_settled_a_card_review_reopened(base, capsys):
    answer(base, capsys, "cause=five", "reader=yes")
    assert "reader" in settled(checked(base, capsys))

    answer(base, capsys, "cause=three")
    out = checked(base, capsys)
    assert run(["review", str(base)]) == 0
    assert "decision/reader" in capsys.readouterr().out
    assert "reader" not in settled(out)
    assert "decision/reader#reopened: to ask" in out

    answer(base, capsys, "cause=five")
    assert "reader" in settled(checked(base, capsys))
