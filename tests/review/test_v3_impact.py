"""What an answer will touch, shown before it is saved, and the rounds that follow (decision revert-reach: ask-in-steps)."""

import re

import pytest
from tests.review.test_v3_receipts import persist_snapshot, shop
from tests.v3_records import command_answer, tomorrow

from ogy.adapters.cli import run
from ogy.entries.model import Record, Value
from ogy.review.review_cards import review_cards
from ogy.storage.snapshot import load

#: cause -> left, right (both cite it) -> bottom (diamond) -> tail -> cause (cycle); reader reviewed the parameter cause sets;
#: notice is answered under cause's permission; lonely is rested on by nothing.
CITES = {
    "cause": ["decision/tail"],
    "left": ["decision/cause"],
    "right": ["decision/cause"],
    "bottom": ["decision/left", "decision/right"],
    "tail": ["decision/bottom"],
    "reader": [],
    "notice": [],
    "lonely": [],
}
FIRST = ("left", "right", "bottom", "tail", "reader", "lonely")


@pytest.fixture
def base(tmp_path):
    snapshot = shop()
    del snapshot.entries["decision/policy"]
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop", "says": "Shop."}))
    snapshot.add(Record({"kind": "pain", "id": "slow", "area": "shop", "says": "Holds run long.", "wanted": "Short holds."}))
    snapshot.entries["parameter/hold"].write("because", ["pain/slow"])
    holds: dict[str, Value] = {key: {"parameter/hold": {"value": value}} for key, value in (("five", 5), ("three", 3))}
    for name, cites in CITES.items():
        options: list[Value] = [{"id": "keep"}, {"id": "drop"}]
        if name == "cause":
            permission: Value = {"targets": ["decision/notice"], "when": {"text": "While holds are long."}}
            options = [
                {"id": "five", "label": "Five days.", "sets": holds["five"], "delegates": permission},
                {"id": "three", "label": "Three days.", "sets": holds["three"]},
            ]
        fields: dict[str, Value] = {"because": ["pain/slow", *cites], "options": options}
        if name == "reader":
            fields["uses"] = ["parameter/hold"]
        snapshot.add(Record({"kind": "decision", "id": name, "area": "shop", "says": f"Question {name}?", **fields}))
    root = tmp_path / "entries"
    persist_snapshot(root, snapshot)
    return root


def answer(root, capsys, *choices):
    for choice in choices:
        name, option = choice.split("=")
        assert command_answer(root, f"decision/{name}", option) == 0, capsys.readouterr()


def settle(root, capsys):
    """cause answered, notice answered under its permission, then every other card."""
    answer(root, capsys, "cause=five")
    grant = next(k for k, e in load(root).history.events.items() if e.child("choice").text("decision") == "decision/cause")
    assert command_answer(root, "decision/notice", "keep", by="agent", delegated=grant) == 0, capsys.readouterr()
    answer(root, capsys, *(f"{name}=keep" for name in FIRST))


def output(root, capsys, *argv):
    capsys.readouterr()
    assert run([*argv, str(root)]) == 0, capsys.readouterr()
    return capsys.readouterr().out


def preview(root, capsys, name, option=None):
    extra = ["--option", option] if option else []
    return output(root, capsys, "show", f"decision/{name}", "--view", "impact", *extra)


def open_rows(root, capsys):
    """The decisions `check` asks again."""
    out = output(root, capsys, "check")
    return set(re.findall(r"^decision/(\w+)#(?:reason-changed/\S+|reopened): to ask", out, re.MULTILINE))


def block(text, title):
    """The decisions listed under one `title:` of the details, by their bracketed address."""
    if re.search(rf"^  {title}: none$", text, re.MULTILINE):
        return []
    found = re.search(rf"^  {title}:\n((?:    .*\n)*)", text, re.MULTILINE)
    assert found, (title, text)
    names = [re.findall(r"\[decision/(\w+)\]", line) for line in found[1].splitlines()]
    assert all(names), (title, text)  # every line names its decision
    return [line[0] for line in names]


def test_the_summary_names_the_question_and_each_options_label_before_any_address(base, capsys):
    settle(base, capsys)

    text = preview(base, capsys, "cause")

    assert '"Question cause?" now: "Five days." [decision/cause]' in text
    assert "rest on it: 4, and 2 more only if one of their answers changes" in text  # left, right, reader, notice; bottom, tail
    assert '  "Five days." [five]: changes nothing; no earlier answer to confirm' in text
    assert re.search(r'^  "Three days." \[three\]: changes 1 value; 4 earlier answers to confirm: "Question ', text, re.MULTILINE)
    assert "and 1 more" in text
    assert "Not checked: what depends on this only in its wording. Search: ogy find <words>" in text
    assert "to confirm now" not in text  # details on request


def test_the_details_name_each_once_with_its_path_though_links_form_a_diamond_and_a_cycle(base, capsys):
    settle(base, capsys)

    text = preview(base, capsys, "cause", "three")

    assert "parameter/hold.value: 5 -> 3" in text
    assert block(text, "to confirm now") == ["left", "notice", "reader", "right"]
    assert block(text, "only if that answer changes") == ["bottom", "tail"]
    assert 'answered while [decision/cause] was "Five days."; it is now "Three days."' in text
    assert "parameter/hold changed since it was answered" in text
    assert "decision/cause -> decision/left (because) -> decision/bottom (because)" in text
    assert "decision/bottom (because) -> decision/tail (because)" in text
    assert len(re.findall(r'^    "Question bottom\?"', text, re.MULTILINE)) == 1
    assert "    decision/left\n" not in text.partition("impact:")[2]  # named once, above, not again as a reference


def test_the_preview_of_an_option_names_exactly_what_the_answer_then_asks_and_saves_nothing(base, capsys):
    settle(base, capsys)
    files = {path: path.read_bytes() for path in base.rglob("*.yml")}
    foretold = block(preview(base, capsys, "cause", "three"), "to confirm now")
    assert files == {path: path.read_bytes() for path in base.rglob("*.yml")}

    capsys.readouterr()
    assert command_answer(base, "decision/cause", "three") == 0
    said = capsys.readouterr().out

    assert open_rows(base, capsys) == set(foretold)
    assert f"To confirm now ({len(foretold)}):" in said
    assert re.findall(r'^  "Question \w+\?" \[decision/(\w+)\], ', said, re.MULTILINE) == foretold
    assert "2 more only if one of those answers changes." in said


FIRST_ROUND = {"notice", "reader", "right"}


@pytest.mark.parametrize(("again", "expected"), [("keep", FIRST_ROUND), ("drop", FIRST_ROUND | {"bottom"})])
def test_only_a_changed_answer_brings_its_own_dependants(base, capsys, again, expected):
    settle(base, capsys)
    answer(base, capsys, "cause=three")

    answer(base, capsys, f"left={again}")

    assert open_rows(base, capsys) == expected


def test_flipping_back_clears_everything(base, capsys):
    settle(base, capsys)
    answer(base, capsys, "cause=three")
    assert open_rows(base, capsys) == {"left", "notice", "reader", "right"}

    answer(base, capsys, "cause=five")

    assert open_rows(base, capsys) == set()


def test_an_answer_under_a_permission_is_asked_again_until_the_owner_confirms_it(base, capsys):
    settle(base, capsys)
    answer(base, capsys, "cause=three")
    capsys.readouterr()
    assert run(["review", str(base), "--cards", "decision/notice"]) == 0
    assert "permission from decision/cause=five is gone: decision/cause is now three" in capsys.readouterr().out

    answer(base, capsys, "notice=keep")

    assert "notice" not in open_rows(base, capsys)


def test_the_answer_in_force_given_again_asks_nobody(base, capsys):
    settle(base, capsys)
    assert not block(preview(base, capsys, "cause", "five"), "to confirm now")

    answer(base, capsys, "cause=five")

    assert open_rows(base, capsys) == set()


def test_a_decision_nothing_rests_on(base, capsys):
    settle(base, capsys)

    text = preview(base, capsys, "lonely", "drop")

    assert "rest on it: 0, and 0 more only if one of their answers changes" in text
    assert not block(text, "to confirm now")


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["decision/cause", "--view", "impact", "--option", "nine"], "unknown option"),
        (["decision/cause", "--option", "five"], "--option belongs to --view impact"),
        (["pain/slow", "--view", "impact", "--option", "five"], "--option belongs to --view impact of a decision"),
    ],
)
def test_an_option_that_cannot_be_previewed_is_a_usage_error(base, capsys, argv, message):
    assert run(["show", *argv, str(base)]) == 2
    captured = capsys.readouterr()
    assert message in captured.out + captured.err


def built(tmp_path, decisions, **entries):
    """A shop with one pain: `decisions` are name -> fields (options default to a and b), `entries` extra records."""
    snapshot = shop()
    del snapshot.entries["decision/policy"]
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop", "says": "Shop."}))
    snapshot.add(Record({"kind": "pain", "id": "slow", "area": "shop", "says": "Holds run long.", "wanted": "Short holds."}))
    snapshot.entries["parameter/hold"].write("because", ["pain/slow"])
    for name, fields in entries.items():
        kind = {"old": "parameter", "copy": "parameter"}[name]
        base_fields: dict[str, Value] = {"kind": kind, "id": name, "area": "shop", "says": f"Number {name}.", "value": 1, "unit": "days"}
        snapshot.add(Record(base_fields | fields))
    for name, fields in decisions.items():
        options: list[Value] = [{"id": "a", "label": f"A of {name}."}, {"id": "b", "label": f"B of {name}."}]
        defaults: dict[str, Value] = {"because": ["pain/slow"], "options": options}
        snapshot.add(Record({"kind": "decision", "id": name, "area": "shop", "says": f"Question {name}?", **defaults, **fields}))
    root = tmp_path / "entries"
    persist_snapshot(root, snapshot)
    return root


def setting(*effects):
    """Options a, b, ... that each set what is given."""
    return [{"id": key, "label": f"{key.upper()} option.", "sets": sets} for key, sets in zip("abc", effects, strict=False)]


def test_the_view_still_prints_once_a_removing_option_is_in_force(tmp_path, capsys):
    root = built(tmp_path, {"d": {"options": setting({}, {"parameter/old": None})}}, old={"because": ["pain/slow"]})
    answer(root, capsys, "d=a")
    before = preview(root, capsys, "d", "b")
    assert 'removes 1 entry (parameter/old); a later "A option." will not bring it back' in before

    answer(root, capsys, "d=b")

    for option in (None, "a", "b"):
        assert "reasons:" in preview(root, capsys, "d", option)
    text = preview(root, capsys, "d")
    assert '"B option." [b]: cannot be chosen: it already removed parameter/old, and ogy cannot record it a second time' in text
    assert '"A option." [a]: cannot be chosen: it would bring back parameter/old, removed by an earlier answer' in text
    assert [command_answer(root, "decision/d", option) for option in ("a", "b")] == [3, 3]  # what the preview says of each


def test_a_choice_that_answer_refuses_is_shown_as_not_choosable_with_the_reason(tmp_path, capsys):
    one, two, three = ({"parameter/hold": {"value": value}} for value in (1, 2, 3))
    root = built(tmp_path, {"k": {"options": setting(one, two)}, "y": {"options": setting({}, three)}})
    answer(root, capsys, "k=a", "y=a")

    text = preview(root, capsys, "y")

    refused = r'cannot be chosen: it would overwrite parameter/hold, set by the answer to "Question k\?" \[decision/k\]'
    assert re.search(rf'^  "B option." \[b\]: {refused}', text, re.MULTILINE), text
    assert command_answer(root, "decision/y", "b") == 3


def test_dependants_through_another_entry_or_applies_to_are_listed_as_may_be_affected(tmp_path, capsys):
    decisions = {"d": {}, "v": {"uses": ["parameter/copy"]}, "t": {"applies_to": ["decision/d"]}}
    root = built(tmp_path, decisions, copy={"because": ["decision/d"]})
    answer(root, capsys, "d=a", "v=a", "t=a")

    text = preview(root, capsys, "d", "b")

    assert "rest on it: 0, and 0 more only if one of their answers changes; may be affected, not asked: 2" in text
    assert block(text, "may be affected, not asked") == ["t", "v"]
    assert "decision/d -> parameter/copy (because) -> decision/v (uses)" in text
    assert "decision/d -> decision/t (applies_to)" in text
    answer(root, capsys, "d=b")
    assert open_rows(root, capsys) == set()


def test_bare_review_lists_what_to_confirm_and_why(tmp_path, capsys):
    root = built(tmp_path, {"d": {}, "c": {"because": ["decision/d"]}})
    answer(root, capsys, "d=a", "c=a", "d=b")

    capsys.readouterr()
    assert run(["review", str(root)]) == 0
    out = capsys.readouterr().out

    assert "No questions awaiting review." not in out
    assert out.splitlines()[1] == "To confirm now (1):"  # under the snapshot header
    assert '"Question c?" [decision/c], answered while [decision/d] was "A of d."; it is now "B of d."' in out
    assert "ogy review --cards decision/c" in out


def test_the_preview_says_a_pending_answer_applies_nothing_yet(tmp_path, capsys):
    root = built(tmp_path, {"d": {}, "c": {"because": ["decision/d"]}})
    answer(root, capsys, "d=a", "c=a")
    assert "With --until, none of this applies yet." in preview(root, capsys, "d", "b")
    seen = review_cards(load(root), ["decision/d"]).fingerprint

    assert run(["answer", str(root), "decision/d", "b", "--until", tomorrow(), "--seen", seen, "--said", "If.", "--by", "owner"]) == 0

    said = capsys.readouterr().out
    assert "Recorded as postponed: nothing it sets applies yet" in said
    assert "To confirm now" not in said
    assert 'Postponed: "B of d." is recorded and does not apply yet.' in preview(root, capsys, "d")
