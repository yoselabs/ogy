"""What an answer will touch, shown before it is saved, and the rounds that follow (decision revert-reach: ask-in-steps)."""

import re

import pytest
from tests.review.test_v3_receipts import persist_snapshot, shop
from tests.v3_records import command_answer

from ogy.adapters.cli import run
from ogy.entries.model import Record, Value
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
            options = [{"id": "five", "sets": holds["five"], "delegates": permission}, {"id": "three", "sets": holds["three"]}]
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
    """The names listed under one `title:` of the details."""
    if re.search(rf"^  {title}[^\n]*: none$", text, re.MULTILINE):
        return []
    found = re.search(rf"^  {title}[^\n]*:\n((?:    .*\n)*)", text, re.MULTILINE)
    assert found, (title, text)
    return re.findall(r"^    decision/(\w+):", found[1], re.MULTILINE)


def test_the_summary_counts_direct_and_further_dependants_of_every_option(base, capsys):
    settle(base, capsys)

    text = preview(base, capsys, "cause")

    assert "in force: five" in text
    assert "rest on it: 4 directly, 2 further on" in text  # left, right, reader, notice; bottom, tail
    assert re.search(r"^  five: .*asks 0 again", text, re.MULTILINE)
    assert re.search(r"^  three: .*asks 4 again", text, re.MULTILINE)
    assert "only in prose" in text
    assert "asked again" not in text  # details on request


def test_the_details_name_each_once_with_its_path_though_links_form_a_diamond_and_a_cycle(base, capsys):
    settle(base, capsys)

    text = preview(base, capsys, "cause", "three")

    assert "parameter/hold.value: 5 -> 3" in text
    assert block(text, "asked again") == ["left", "notice", "reader", "right"]
    assert block(text, "further on") == ["bottom", "tail"]
    assert text.count("-> decision/") == len(re.findall(r" \((?:because|permission|reviewed[^)]*)\)", text))  # every path has its links
    assert "    decision/left\n" not in text.partition("impact:")[2]  # named once, above, not again as a reference
    assert "decision/cause -> decision/left (because) -> decision/bottom (because)" in text
    assert "decision/bottom (because) -> decision/tail (because)" in text
    assert len(re.findall(r"^    decision/bottom:", text, re.MULTILINE)) == 1


def test_the_preview_of_an_option_names_exactly_what_the_answer_then_asks_and_saves_nothing(base, capsys):
    settle(base, capsys)
    files = {path: path.read_bytes() for path in base.rglob("*.yml")}
    foretold = block(preview(base, capsys, "cause", "three"), "asked again")
    assert files == {path: path.read_bytes() for path in base.rglob("*.yml")}

    capsys.readouterr()
    assert command_answer(base, "decision/cause", "three") == 0
    said = capsys.readouterr().out

    assert open_rows(base, capsys) == set(foretold)
    assert f"next round: {', '.join(f'decision/{name}' for name in foretold)}" in said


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
    assert not block(preview(base, capsys, "cause", "five"), "asked again")

    answer(base, capsys, "cause=five")

    assert open_rows(base, capsys) == set()


def test_a_decision_nothing_rests_on(base, capsys):
    settle(base, capsys)

    text = preview(base, capsys, "lonely", "drop")

    assert "rest on it: 0 directly, 0 further on" in text
    assert not block(text, "asked again")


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
