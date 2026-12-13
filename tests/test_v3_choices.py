"""Coverage and alternative hints at the checker surface (ogy-z5gn)."""

from dataclasses import replace
from pathlib import Path
from shutil import copytree

import any_yaml
import pytest

from ogy.v3.cli import check, run
from ogy.v3.model import EffectiveAnswer, Record, Value, literal_data, parse_fields
from ogy.v3.records import record_data
from ogy.v3.snapshot import Snapshot, load

SHOP = Path(__file__).parent / "fixtures/v3/pet-shop"
T1 = Path("evals/T1-capture/sol/entries")


def add(snapshot, kind, identity, **fields):
    snapshot.add(Record({"kind": kind, "id": identity, "area": "shop", **fields}))


@pytest.mark.parametrize("response", ["none", "flow", "proposal", "deferred", "pending", "unselected", "text"])
def test_pain_needs_a_linked_response_or_effective_named_deferral(response):
    """A pain remains unanswered until typed intent or an effective deferral names it."""
    snapshot = Snapshot()
    add(snapshot, "pain", "delay")
    add(snapshot, "pain", "other")
    if response == "flow":
        add(snapshot, "flow", "work", because=["pain/delay"])
    elif response == "proposal":
        add(snapshot, "decision", "policy", because=["pain/delay"], options=[{"id": "keep"}], proposal={"chose": "keep"})
    elif response in {"deferred", "pending", "unselected"}:
        add(snapshot, "decision", "policy", options=[{"id": "later", "defers": ["pain/delay"]}, {"id": "keep"}])
        snapshot.answers = (
            (
                EffectiveAnswer(
                    "reviewed",
                    "decision/policy",
                    Record({"id": "later" if response != "unselected" else "keep", "defers": ["pain/delay"]}),
                    effective=response == "deferred",
                ),
            )
            if response != "unselected"
            else (EffectiveAnswer("reviewed", "decision/policy", Record({"id": "keep"})),)
        )
    elif response == "text":
        add(snapshot, "term", "note", says="We defer pain/delay; unknown is a local choice.")
    findings = [f for f in check(snapshot) if f.check == "C7a"]
    assert {f.subject for f in findings} == (
        {"pain/other"} if response in {"flow", "proposal", "deferred"} else {"pain/delay", "pain/other"}
    )
    assert all(f.hint and f.field_path and f.subject in f.addresses for f in findings)


@pytest.mark.parametrize(
    "options,expected",
    [
        ([], 1),
        ([{"id": "only"}], 1),
        ([{"id": "a", "label": "Yes"}, {"id": "b", "label": "No"}], 0),
        ([{"id": "a", "sets": {"parameter/hold": {"value": 3}}}, {"id": "b", "sets": {"parameter/hold": {"value": 5}}}], 0),
        ([{"id": "a", "defers": ["pain/delay"]}, {"id": "b"}], 0),
        ([{"id": "a", "sets": {"parameter/hold": None}}, {"id": "b"}], 0),
        ([{"id": name, "sets": {"parameter/hold": {"value": 3}}} for name in ("a", "b", "c")], 3),
        ([{"id": "a", "sets": {"parameter/hold": {"value": True}}}, {"id": "b", "sets": {"parameter/hold": {"value": 1}}}], 0),
        ([{"id": "a", "sets": {"parameter/hold": {"value": 1}}}, {"id": "b", "sets": {"parameter/hold": {"value": 1.0}}}], 0),
        ([{"id": "a", "sets": {"parameter/hold": {"value": [1, 2]}}}, {"id": "b", "sets": {"parameter/hold": {"value": [2, 1]}}}], 0),
        ([{"id": "a", "sets": {"parameter/hold": None}}, {"id": "b", "sets": {"parameter/hold": None}}], 1),
        ([{"id": "a", "defers": ["pain/delay"]}, {"id": "b", "defers": ["pain/delay"]}], 1),
    ],
)
def test_choices_compare_typed_effects_and_preserve_pair_identity(options, expected):
    """Missing alternatives and equal effects hint; type or effect differences stay distinct."""
    snapshot = Snapshot()
    add(snapshot, "decision", "policy", options=options)
    findings = [f for f in check(snapshot) if f.check == "C8a" and f.subject == "decision/policy"]
    assert len(findings) == expected
    assert len(set(findings)) == expected
    assert all(f.hint and f.occurrence for f in findings)
    assert {f.identity for f in findings} == {replace(f, text="Changed wording").identity for f in findings}


@pytest.mark.parametrize("other,expected", [({}, 0), ({"fill": "other"}, 0), ({"fill": "changes"}, 1), (None, 0)])
def test_whole_sets_fill_retains_typed_effect_and_single_option_exemption(other, expected):
    """ogy-z5gn: A whole-sets fill differs from empty effects and permits one option."""
    options: list[Value] = [{"id": "specify", "sets": {"fill": "changes"}}]
    if other is not None:
        options.append({"id": "keep", "sets": other})
    snapshot = Snapshot()
    snapshot.add(Record(parse_fields({"kind": "decision", "id": "policy", "area": "shop", "options": options}, "decision", patch=True)))
    findings = [f for f in check(snapshot) if f.check == "C8a" and f.subject == "decision/policy"]
    assert len(findings) == expected


@pytest.mark.parametrize("value,exempt", [({"fill": "duration"}, True), ("unknown", False), ("fill", False)])
def test_fill_in_exemption_is_explicit_and_survives_load(tmp_path, value, exempt):
    """A named field fill-in permits one option; unknown or prose does not imply one."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    decision = load(tmp_path).entries["decision/hold-policy"]
    decision.drop("answer")
    decision.write("options", [{"id": "specify", "sets": {"parameter/hold": {"value": value}}}])
    (tmp_path / "decision/hold-policy.yml").write_text(any_yaml.dump(literal_data(record_data(decision))))
    snapshot = load(tmp_path)
    assert not snapshot.errors
    findings = check(snapshot)
    assert not [f for f in findings if f.check == "R1"]
    assert bool([f for f in findings if f.check == "C8a" and f.subject == "decision/hold-policy"]) != exempt
    if exempt:
        assert any(f.check == "C6a" and "#options/specify/parameter/hold" in f.subject for f in findings)
        assert literal_data(record_data(snapshot.entries["decision/hold-policy"])) == literal_data(record_data(decision))


def test_hints_do_not_block_plain_check_or_scoped_readiness(tmp_path, capsys):
    """A complete shop with weak choices and an unrelated pain still passes both claims."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    decision = load(tmp_path).entries["decision/hold-policy"]
    decision.write("options", [record_data(option) for option in decision.options() if option.text("id") == "short"])
    (tmp_path / "decision/hold-policy.yml").write_text(any_yaml.dump(literal_data(record_data(decision))))
    (tmp_path / "pain/unanswered.yml").write_text(any_yaml.dump({"kind": "pain", "id": "unanswered", "area": "shop"}))
    for flags in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(tmp_path), *flags]) == 0
        output = capsys.readouterr().out
        assert "C8a" in output
        if not flags:
            assert "C7a pain/unanswered" in output
        else:
            assert "ready\n" in output


def test_projected_hints_diff_against_parent_and_include_new_pairs():
    """Removing a response and duplicating a choice are checked by full option projection."""
    snapshot = Snapshot()
    add(snapshot, "pain", "delay")
    add(snapshot, "decision", "policy", because=["pain/delay"], options=[{"id": "keep"}])
    add(
        snapshot,
        "decision",
        "edit",
        options=[
            {
                "id": "change",
                "sets": {
                    "decision/policy": {
                        "because": None,
                        "options": [{"id": name, "sets": {"parameter/hold": {"value": 3}}} for name in ("a", "b", "c")],
                    }
                },
            }
        ],
    )
    findings = [f for f in check(snapshot) if f.check in {"C7a", "C8a"} and "#options/change/" in f.subject]
    assert len(findings) == 4
    assert len(set(findings)) == 4
    assert all("decision/edit#options/change" in f.addresses for f in findings)


def test_t1_adds_five_single_option_hints_without_changing_blockers():
    """Frozen T1 gains five hints and keeps the earlier spawn, reason/data and source holes."""
    findings = check(load(T1))
    hints = [f for f in findings if f.check == "C8a"]
    assert len(hints) == 5
    assert all(f.hint and "single option" in f.text for f in hints)
    assert sum(f.check in {"C5d", "C5f"} and not f.hint for f in findings) == 14
    assert sum(f.check.startswith(("C4", "C6")) and not f.hint for f in findings) == 32
    assert sum(f.check == "C1c" for f in findings) == 45


def test_effective_deferral_survives_candidate_edits():
    """A pending removal cannot rewrite a reviewed deferral's named pain."""
    snapshot = Snapshot()
    add(snapshot, "pain", "delay")
    add(snapshot, "pain", "other")
    add(snapshot, "decision", "policy", options=[{"id": "later", "defers": ["pain/other"]}])
    snapshot.answers = (EffectiveAnswer("reviewed", "decision/policy", Record({"id": "later", "defers": ["pain/delay"]})),)
    assert {f.subject for f in check(snapshot) if f.check == "C7a"} == {"pain/other"}


@pytest.mark.parametrize("destination", ["unknown", {"fill": "next"}])
def test_unresolved_projected_destination_blocks_structure_and_readiness(tmp_path, capsys, destination):
    """ogy-z5gn: A projected collect destination remains owed for both claim surfaces."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    flow = load(tmp_path).entries["flow/launch"]
    steps = flow.records("steps")
    wait = next(step for step in steps if step.text("id") == "wait")
    collect = next(outcome for outcome in wait.records("outcomes") if outcome.text("id") == "collect")
    collect.write("to", {"step": destination})
    decision = load(tmp_path).entries["decision/hold-policy"]
    decision.drop("answer")
    decision.write("options", [{"id": "route", "sets": {"flow/launch": {"steps": [record_data(step) for step in steps]}}}])
    decision.write("proposal", {"chose": "route"})
    (tmp_path / "decision/hold-policy.yml").write_text(any_yaml.dump(literal_data(record_data(decision))))
    for flags in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(tmp_path), *flags]) == int(bool(flags))
        output = capsys.readouterr().out
        assert "C5c decision/hold-policy#options/route/flow/launch#outcomes/wait/collect" in output
        assert "R1 " not in output
