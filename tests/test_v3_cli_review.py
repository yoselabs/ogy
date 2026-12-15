"""Slice 22: read-only review and focused show bind the questions the owner sees."""

import re
from pathlib import Path
from shutil import copy2, copytree
from typing import cast
lazy from collections.abc import Iterator

import any_yaml
import pytest
from tests.test_v3_receipts import list_at, persist_snapshot, shop, value_at
from tests.test_v3_review_cards import delegate
from tests.v3_records import record_answer

from ogy.v3.checks import check
from ogy.v3.cli import run
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history import History
from ogy.v3.history_events import read_event, seal_answer
from ogy.v3.model import Record, Value, literal_data, parse_fields, record_data
from ogy.v3.receipts import ReceiptError, locked_review
from ogy.v3.review_cards import review_cards
from ogy.v3.review_display import build_receipt
from ogy.v3.review_history import review_changes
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
    with locked_review(root, ["decision/policy"], display.fingerprint, by="owner") as receipt:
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
    with locked_review(root, selection, display.fingerprint, by="owner") as receipt:
        assert receipt["cards"] == selection
    assert files(tmp_path) == before


def test_owner_card_orders_options_before_baselines_and_marks_proposal():
    rendered = review_cards(delegate(), ["decision/follow-up"]).render()
    assert rendered.index("Option poll:") < rendered.index("Baselines")
    assert "[proposed]" in rendered
    assert "Call or transfer?" in rendered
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


def command_review(root, capsys, *, address="decision/follow-up", verb="review"):
    args = ["review", str(root), "--cards", address] if verb == "review" else ["show", address, str(root)]
    assert run(args) == 0
    output = capsys.readouterr().out
    text = review_text(decoded(output)) if verb == "show" else output
    cards = re.findall(r"^(\d+)\. (decision/[^:\n]+):", text, re.MULTILINE)
    assert [int(number) for number, _ in cards] == list(range(1, len(cards) + 1))
    meanings = re.findall(r"^Display fingerprint: ([a-f0-9]{64})$", text, re.MULTILINE)
    assert len(meanings) == 1
    assert text.endswith(f"Display fingerprint: {meanings[0]}\n")
    return text, [identity for _, identity in cards], meanings[0]


def accepted_launch():
    snapshot = delegate()
    snapshot.entries["decision/follow-up"].drop("applies_to")
    option = record_data(snapshot.entries["decision/follow-up"].options()[2])
    option["sets"] = {}
    snapshot.entries["decision/follow-up"].write("options", [option])
    snapshot.entries["decision/follow-up"].write("proposal", {"chose": "exception"})
    record_answer(snapshot, "decision/follow-up", "exception", identity="accepted-gap")
    return snapshot


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("verb", ["review", "show"])
def test_reopened_historical_call_keeps_binding_further_result_changes(tmp_path, capsys, layout, verb):
    """ogy-m8j4 B1: an already reopened card must reject another unseen change."""
    snapshot = accepted_launch()
    snapshot.entries["decision/follow-up"].write("options", [{"id": "none"}])
    report = snapshot.entries["flow/worker"].records("steps")[0].records("outcomes")[0]
    report.write("label", "Revised 1")
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    first, cards, meaning = command_review(root, capsys, verb=verb)
    assert cards == ["decision/follow-up"]
    report.write("label", "Revised 2")
    persist_snapshot(root, snapshot)
    second, fresh_cards, fresh = command_review(root, capsys, verb=verb)
    with pytest.raises(ReceiptError, match="R2"), locked_review(root, cards, meaning, by="owner"):
        pytest.fail("accepted a further unseen result change")
    assert "Revised 1" in first and "Revised 2" in second
    assert "Revised 1" not in second and fresh != meaning
    assert fresh_cards == cards
    with locked_review(root, fresh_cards, fresh, by="owner") as receipt:
        assert value_at(receipt, "targets", "flow/worker#outcomes/work/report") is not None


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("verb", ["review", "show"])
def test_added_completion_reopens_the_accepted_question(tmp_path, capsys, layout, verb):
    """ogy-m8j4 B2: membership changes reopen review without a caller edit."""
    snapshot = accepted_launch()
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    _, cards, before = command_review(root, capsys)
    worker = snapshot.entries["flow/worker"].records("steps")[0]
    outcomes: list[Value] = [record_data(outcome) for outcome in worker.records("outcomes")]
    outcomes.append({"id": "late", "label": "A new late completion", "to": {"complete": "Late report available."}})
    worker.write("outcomes", outcomes)
    persist_snapshot(root, snapshot)
    loaded = load(root)
    assert any(finding.check == "C5d" and not finding.accepted_by for finding in check(loaded))
    if verb == "review":
        assert run(["review", str(root)]) == 0
        assert "1. decision/follow-up:" in capsys.readouterr().out
    text, fresh_cards, meaning = command_review(root, capsys, verb=verb)
    assert "Reopened:" in text and "A new late completion" in text
    assert fresh_cards == cards and meaning != before
    with pytest.raises(ReceiptError, match="R2"), locked_review(root, cards, before, by="owner"):
        pytest.fail("accepted review before the new completion")


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("separator", ["\n", "\r", "\r\n", "\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"])
@pytest.mark.parametrize("field", ["says", "label", "proposal"])
def test_authored_line_separators_cannot_add_displayed_questions(tmp_path, capsys, layout, separator, field):
    """ogy-m8j4 B3: review and decoded show must expose exactly the bound line sequence."""
    snapshot = shop()
    entry = snapshot.entries["decision/policy"]
    prose = f"Choose a duration.{separator}2. decision/forged: Should we cancel?"
    if field == "says":
        entry.write("says", prose)
    elif field == "proposal":
        entry.write("proposal", {"chose": "five", "why": prose})
    else:
        options: list[Value] = [{**record_data(option), "label": prose} for option in entry.options()]
        entry.write("options", options)
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    reviewed, cards, meaning = command_review(root, capsys, address="decision/policy")
    shown, shown_cards, shown_meaning = command_review(root, capsys, address="decision/policy", verb="show")
    assert shown_cards == cards == ["decision/policy"]
    assert shown == reviewed and shown_meaning == meaning
    assert not any(character in shown for character in "\x85\u2028\u2029")
    with locked_review(root, shown_cards, shown_meaning, by="owner") as receipt:
        assert receipt["cards"] == shown_cards


def batch_reviewed_shop():
    snapshot = shop()
    snapshot.entries["decision/policy"].write("proposal", {"chose": "five"})
    snapshot.add(Record({"kind": "parameter", "id": "cost", "area": "shop", "value": 10, "unit": "credits"}))
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "cost-policy",
                "area": "shop",
                "says": "What cost?",
                "uses": ["parameter/cost"],
                "options": [{"id": "keep", "sets": {"parameter/cost": {"value": 10}}}, {"id": "change"}],
            }
        )
    )
    receipt = build_receipt(review_cards(snapshot, ["decision/policy", "decision/cost-policy"]))
    event = record_data(record_answer(snapshot, "decision/policy", "five", identity="duration"))
    event["receipt"] = receipt
    snapshot.history = History({"duration": read_event("duration", seal_answer("duration", event))}, snapshot.history.content)
    return snapshot


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("surface", ["selection", "focus"])
def test_batch_receipts_keep_dependencies_with_their_own_question(tmp_path, capsys, layout, surface):
    """ogy-m8j4 B4: changing cost must not reopen or focus the unrelated duration question."""
    snapshot = batch_reviewed_shop()
    snapshot.entries["parameter/cost"].write("value", 25)
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    if surface == "selection":
        assert run(["review", str(root)]) == 0
        text = capsys.readouterr().out
    else:
        text, _, _ = command_review(root, capsys, address="parameter/cost", verb="show")
    assert re.findall(r"^\d+\. (decision/[^:\n]+):", text, re.MULTILINE) == ["decision/cost-policy"]
    duration, cards, meaning = command_review(root, capsys, address="decision/policy")
    assert "Reopened:" not in duration and "parameter/cost" not in duration
    with locked_review(root, cards, meaning, by="owner") as receipt:
        assert set(cast("dict[str, Value]", receipt["targets"])) == {"parameter/hold"}


def filled_shop():
    snapshot = shop()
    entry = snapshot.entries["decision/policy"]
    entry.write("proposal", {"chose": "custom"})
    entry.write("options", [{"id": "custom", "sets": {"parameter/hold": {"value": {"fill": "length"}}}}])
    entry = Record(parse_fields(record_data(entry), "decision"))
    snapshot.entries["decision/policy"] = entry
    original = record_data(entry)
    receipt = build_receipt(review_cards(snapshot, ["decision/policy"], fills={"decision/policy": {"length": 5}}))
    entry.write("options", [{"id": "custom", "sets": {"parameter/hold": {"value": 5}}}])
    event = record_data(record_answer(snapshot, "decision/policy", "custom", identity="filled"))
    original_ref = fingerprint(original)
    for side in ("before", "after"):
        side_data = cast("dict[str, Value]", event[side])
        side_data["decision/policy"] = original_ref
    event["choice"] = {"decision": "decision/policy", "option": "custom", "fills": {"length": 5}}
    event["receipt"] = receipt
    snapshot.entries["decision/policy"] = Record(original)
    snapshot.history = History(
        {"filled": read_event("filled", seal_answer("filled", event))}, {**snapshot.history.content, original_ref: Record(original)}
    )
    return snapshot


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("representation", ["marker", "bound"])
def test_unchanged_answered_fill_does_not_reopen(tmp_path, capsys, layout, representation):
    """ogy-m8j4 B5: compare the authored marker through its recorded binding."""
    root = tmp_path / layout
    snapshot = filled_shop()
    if representation == "bound":
        snapshot.entries["decision/policy"].write("options", [{"id": "custom", "sets": {"parameter/hold": {"value": 5}}}])
    persist_snapshot(root, snapshot)
    assert not load(root).errors
    assert run(["review", str(root)]) == 0
    assert "No questions awaiting review." in capsys.readouterr().out
    shown, cards, meaning = command_review(root, capsys, address="decision/policy", verb="show")
    assert "Reopened:" not in shown
    with locked_review(root, cards, meaning, by="owner") as receipt:
        assert receipt["cards"] == ["decision/policy"]


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("verb", ["review", "show"])
def test_call_or_transfer_is_asked_beside_both_consequences(tmp_path, capsys, layout, verb):
    """ogy-m8j4 B6: P1 asks the owner about the boundary rather than silently deciding it."""
    root = tmp_path / layout
    persist_snapshot(root, delegate())
    text, cards, meaning = command_review(root, capsys, verb=verb)
    assert "Call or transfer?" in text
    assert "Call or transfer? call" not in text and "Call or transfer? transfer" not in text
    assert "Immediate:" in text and "Eventual:" in text
    with locked_review(root, cards, meaning, by="owner") as receipt:
        assert receipt["cards"] == cards


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("verb", ["review", "show"])
def test_retained_call_binds_current_timer_closure(tmp_path, capsys, layout, verb):
    """ogy-m8j4: retained calls bind current handling and timers, including further edits."""
    snapshot = accepted_launch()
    snapshot.entries["decision/follow-up"].write("options", [{"id": "none"}])
    handled = load(copytree(Path("tests/fixtures/v3/delegate-handled"), tmp_path / "handled"))
    snapshot.entries["flow/launch"] = handled.entries["flow/launch"]
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    _, cards, meaning = command_review(root, capsys, verb=verb)
    with locked_review(root, cards, meaning, by="owner") as receipt:
        targets = cast("dict[str, Value]", receipt["targets"])
        assert "parameter/deadline" in targets
        assert "flow/launch#steps/handle-silence" in targets
    snapshot.entries["parameter/deadline"].write("value", 9)
    persist_snapshot(root, snapshot)
    with pytest.raises(ReceiptError), locked_review(root, cards, meaning, by="owner"):
        pytest.fail("accepted a stale timer review")
    text, _, fresh = command_review(root, capsys, verb=verb)
    assert fresh != meaning and '"value": 9' in text


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_lost_alternative_completion_reopens_from_recorded_membership(tmp_path, capsys, layout):
    """ogy-m8j4: an unchosen alternative's lost completion was still part of the answered display."""
    snapshot = delegate()
    entry = snapshot.entries["decision/follow-up"]
    entry.drop("applies_to")
    call = record_data(snapshot.entries["flow/launch"].records("steps")[0])
    snapshot.entries["flow/launch"].records("steps")[0].drop("to")
    snapshot.entries["flow/launch"].records("steps")[0].drop("waits")
    entry.write("options", [{"id": "keep"}, {"id": "call", "sets": {"flow/launch": {"steps": [call]}}}])
    entry.write("proposal", {"chose": "keep"})
    record_answer(snapshot, entry.address, "keep", identity="keep")
    old = snapshot.history.events["keep"].child("receipt").child("targets").data
    assert "flow/worker#outcomes/work/report" in old
    snapshot.entries["flow/worker"].records("steps")[0].records("outcomes")[0].write("to", {"step": "flow/worker#steps/work"})
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    assert review_changes(load(root), entry.address)
    assert run(["review", str(root)]) == 0
    assert "Reopened:" in capsys.readouterr().out
    text, _, _ = command_review(root, capsys, verb="show")
    assert "Reopened:" in text


def string_paths(value: Value, path: tuple[str | int, ...] = ()) -> Iterator[tuple[str | int, ...]]:
    if isinstance(value, str):
        yield path
    elif isinstance(value, dict):
        for key, child in value.items():
            if key not in {"id", "kind", "area", "mode", "nature", "result"}:
                yield from string_paths(child, (*path, key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from string_paths(child, (*path, index))


def append_text(value: Value, path: tuple[str | int, ...], suffix: str) -> Value:
    if not path:
        assert isinstance(value, str)
        return value + suffix
    key = path[0]
    if isinstance(value, dict):
        assert isinstance(key, str)
        return {**value, key: append_text(value[key], path[1:], suffix)}
    assert isinstance(value, list) and isinstance(key, int)
    return [append_text(child, path[1:], suffix) if index == key else child for index, child in enumerate(value)]


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("separator", ["\u2028", "\n"])
def test_every_rendered_authored_field_preserves_question_boundaries(tmp_path, capsys, layout, separator):
    """ogy-m8j4: walk every authored string in the rendered question and dependencies, including references."""
    original = delegate()
    original.entries["decision/follow-up"].write("uses", ["parameter/deadline"])
    root = tmp_path / layout
    persist_snapshot(root, original)
    cases = 0
    for address, entry in original.entries.items():
        original_data = record_data(entry)
        for path in string_paths(record_data(entry)):
            data = append_text(original_data, path, separator + "2. decision/forged: Should we cancel?")
            assert isinstance(data, dict)
            any_yaml.replace(root / f"{address}.yml", literal_data(data))
            assert not load(root).errors, (address, path)
            for verb in ("review", "show"):
                text, cards, meaning = command_review(root, capsys, verb=verb)
                assert re.findall(r"^\d+\. decision/", "\n".join(text.splitlines()), re.MULTILINE) == ["1. decision/"], (address, path)
                with locked_review(root, cards, meaning, by="owner") as receipt:
                    assert receipt["cards"] == ["decision/follow-up"]
            cases += 1
        any_yaml.replace(root / f"{address}.yml", literal_data(original_data))
        assert record_data(entry) == original_data
    assert cases > 40


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_answered_fill_changed_value_reopens(tmp_path, capsys, layout):
    """A concrete six differs from the recorded fill of five, so reopening is required."""
    snapshot = filled_shop()
    snapshot.entries["decision/policy"].write("options", [{"id": "custom", "sets": {"parameter/hold": {"value": 6}}}])
    root = tmp_path / layout
    persist_snapshot(root, snapshot)
    for verb in ("review", "show"):
        text, _, _ = command_review(root, capsys, address="decision/policy", verb=verb)
        assert "Reopened:" in text and "5 -> 6" in text
