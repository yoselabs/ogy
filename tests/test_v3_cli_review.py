"""Slice 22: read-only review and focused show bind the questions the owner sees."""

from pathlib import Path
from shutil import copy2, copytree
from typing import cast

import any_yaml
import pytest
from tests.test_v3_receipts import list_at, persist_snapshot, shop, value_at
from tests.test_v3_review_cards import delegate
from tests.v3_records import record_answer

from ogy.v3.cli import run
from ogy.v3.model import Value, record_data
from ogy.v3.receipts import locked_review
from ogy.v3.review_cards import review_cards
from ogy.v3.snapshot import base_path, load


def files(root):
    return {str(path.relative_to(root)): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def decoded(output: str) -> dict[str, Value]:
    value = any_yaml.load_plain(output)
    assert isinstance(value, dict)
    return cast("dict[str, Value]", value)


def review_text(data: dict[str, Value]) -> str:
    lines = data["review"]
    assert isinstance(lines, list) and all(isinstance(line, str) for line in lines)
    return "\n".join(cast("list[str]", lines)) + "\n"


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("verb", ["review", "show"])
def test_display_binds_exact_selection_without_saving(tmp_path, capsys, layout, verb):
    """Given a question, both displays issue the same binding and create no assent or round."""
    root = tmp_path / layout
    snapshot = shop()
    persist_snapshot(root, snapshot)
    before = files(tmp_path)
    args = ["review", str(root), "--cards", "decision/policy"] if verb == "review" else ["show", "decision/policy", str(root)]
    assert run(args) == 0
    output = capsys.readouterr().out
    display = review_cards(load(root), ["decision/policy"])
    if verb == "show":
        output = review_text(decoded(output))
    assert display.render() in output
    assert f"Display fingerprint: {display.fingerprint}" in output
    assert files(tmp_path) == before
    with locked_review(root, ["decision/policy"], display.fingerprint) as receipt:
        assert receipt["cards"] == ["decision/policy"]
    assert not load(root).history.events


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("verb", ["review", "show"])
@pytest.mark.parametrize("flag", ["--help", "--unknown", "--car"])
def test_help_and_bad_flags_never_load_or_write(tmp_path, monkeypatch, layout, verb, flag):
    """Help and invalid flags stop before snapshot loading, even at a missing directory."""

    def forbidden(*args, **kwargs):
        pytest.fail("parser invoked a reader")

    monkeypatch.setattr("ogy.v3.cli.load", forbidden)
    root = tmp_path / layout
    args = ["review", str(root)] if verb == "review" else ["show", "decision/policy", str(root)]
    with pytest.raises(SystemExit) as exited:
        run([*args, flag])
    assert exited.value.code == (0 if flag == "--help" else 2)
    assert not root.exists()


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("verb", ["review", "show"])
def test_reopened_choice_discloses_history_and_preserves_effective_meaning(tmp_path, capsys, layout, verb):
    """An edited selected option reopens review while its recorded five-day choice stays visible."""
    snapshot = shop()
    snapshot.entries["decision/policy"].write("proposal", {"chose": "five"})
    record_answer(snapshot, "decision/policy", "five", identity="original-five")
    options = [record_data(option) for option in snapshot.entries["decision/policy"].options()]
    options[1]["sets"] = {"parameter/hold": {"value": 9}}
    snapshot.entries["decision/policy"].write("options", cast("Value", options))
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    before = files(tmp_path)
    args = ["review", str(root)] if verb == "review" else ["show", "decision/policy", str(root)]
    assert run(args) == 0
    output = capsys.readouterr().out
    if verb == "show":
        data = decoded(output)
        assert value_at(data, "history", 0, "option", "sets", "parameter/hold", "value") == 5
        output = review_text(data)
    assert "Reopened:" in output
    assert "original-five:" in output
    assert "parameter/hold.value: 5 -> 9" in output
    assert files(tmp_path) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_show_recovers_the_four_accepted_obligations_from_history(tmp_path, capsys, layout):
    """Accepted overlay choices survive removal of inline answers and candidate edits."""
    snapshot = delegate()
    option = record_data(snapshot.entries["decision/follow-up"].options()[2])
    option["sets"] = {}
    snapshot.entries["decision/follow-up"].write("options", [option])
    record_answer(snapshot, "decision/follow-up", "exception", identity="accepted-gap")
    snapshot.entries["decision/follow-up"].write("options", [{"id": "none"}])
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    assert run(["show", "decision/follow-up", str(root)]) == 0
    data = decoded(capsys.readouterr().out)
    accepted = list_at(data, "history", 0, "option", "accepts", 0, "obligations")
    assert len(accepted) == 4
    assert [(value_at(item, "kind"), value_at(item, "result")) for item in accepted][-2:] == [
        ("handling", "silence"),
        ("timing", "silence"),
    ]


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_t1_review_binds_only_displayed_questions(tmp_path, capsys, layout):
    root = copytree(Path("evals/T1-capture/sol/entries"), tmp_path / layout)
    copy2(Path("evals/T1-capture/sol/base.yml"), base_path(root))
    selection = ["decision/result-timing", "decision/result-responsibility"]
    before = files(tmp_path)
    assert run(["review", str(root), "--cards", *selection]) == 0
    output = capsys.readouterr().out
    display = review_cards(load(root), selection)
    assert display.render() in output
    assert f"Display fingerprint: {display.fingerprint}" in output
    with locked_review(root, selection, display.fingerprint) as receipt:
        assert receipt["cards"] == selection
    assert files(tmp_path) == before


def test_owner_card_orders_options_before_baselines_and_marks_proposal():
    rendered = review_cards(delegate(), ["decision/follow-up"]).render()
    assert rendered.index("Option poll:") < rendered.index("Baselines")
    assert "[proposed]" in rendered
    assert "Call or transfer?" not in rendered
    assert 'obligation: {"kind": "timing", "result": "silence"}' in rendered
    assert rendered.count("obligation:") == 4
    assert rendered.count("Call context:") == 1
    assert "Targets (" not in rendered and "Calls now:" not in rendered


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_settled_question_is_available_explicitly_and_through_its_target(tmp_path, capsys, layout):
    snapshot = shop()
    snapshot.entries["decision/policy"].write("proposal", {"chose": "five"})
    record_answer(snapshot, "decision/policy", "five", identity="five-days")
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    assert run(["review", str(root)]) == 0
    assert "No questions awaiting review." in capsys.readouterr().out
    assert run(["review", str(root), "--cards", "decision/policy"]) == 0
    assert "five-days:" in capsys.readouterr().out
    assert run(["show", "parameter/hold", str(root)]) == 0
    shown = decoded(capsys.readouterr().out)
    assert value_at(shown, "history", 0, "choice", "option") == "five"
    assert "decision/policy:" in review_text(shown)


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("selection", [["decision/absent"], ["parameter/hold"], ["decision/policy", "decision/policy"]])
def test_invalid_review_selection_is_a_read_only_refusal(tmp_path, capsys, layout, selection):
    root = tmp_path / layout
    persist_snapshot(root, shop())
    before = files(tmp_path)
    assert run(["review", str(root), "--cards", *selection]) == 2
    assert "review" in capsys.readouterr().out
    assert files(tmp_path) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("verb", ["review", "show"])
def test_changed_callee_reopens_review_without_a_caller_edit(tmp_path, capsys, layout, verb):
    """A changed eventual result reopens the recorded acceptance at either surface."""
    snapshot = delegate()
    option = record_data(snapshot.entries["decision/follow-up"].options()[2])
    option["sets"] = {}
    snapshot.entries["decision/follow-up"].write("options", [option])
    snapshot.entries["decision/follow-up"].write("proposal", {"chose": "exception"})
    record_answer(snapshot, "decision/follow-up", "exception", identity="accepted-gap")
    worker = snapshot.entries["flow/worker"]
    worker.records("steps")[0].records("outcomes")[0].write("label", "A changed report")
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    before = files(tmp_path)
    args = ["review", str(root)] if verb == "review" else ["show", "flow/worker", str(root)]
    assert run(args) == 0
    output = capsys.readouterr().out
    if verb == "show":
        output = review_text(decoded(output))
    assert "Reopened:" in output and "flow/worker#outcomes/work/report" in output
    assert "A changed report" in output
    assert files(tmp_path) == before
