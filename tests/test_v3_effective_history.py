"""Reviewed events own effective meaning (ogy-xipo); candidates cannot rewrite it."""

from pathlib import Path
from typing import cast

import any_yaml
import pytest
from tests.v3_records import load_fixture, record_answer

from ogy.v3.assignments import effective_answers, prescriptions
from ogy.v3.candidates import option_snapshot
from ogy.v3.checks import check
from ogy.v3.fingerprints import fingerprint
from ogy.v3.model import Record, Value, record_data, validate_entry
from ogy.v3.review_cards import review_cards
from ogy.v3.review_display import build_receipt
from ogy.v3.snapshot import Snapshot, load


def reviewed_shop(root, *, pending=False):
    policy: dict[str, Value] = {
        "kind": "decision",
        "id": "policy",
        "area": "shop",
        "options": [{"id": "five", "sets": {"parameter/hold": {"value": 5}}, "defers": ["pain/delay"]}],
    }
    hold: dict[str, Value] = {"kind": "parameter", "id": "hold", "area": "shop", "value": 5}
    before = {"decision/policy": fingerprint(policy), "parameter/hold": fingerprint(hold)}
    event = {
        "operation": "answer",
        "at": "2026-12-14T12:00:00+00:00",
        "where": "unknown",
        "by": "owner",
        "before": before,
        "after": before,
        "choice": {"decision": "decision/policy", "option": "five"},
        "said": "Keep five days.",
        "receipt": build_receipt(
            review_cards(Snapshot(entries={"decision/policy": Record(policy), "parameter/hold": Record(hold)}), ["decision/policy"])
        ),
        "condition": "pending" if pending else "effective",
    }
    for address, data in (("decision/policy", policy), ("parameter/hold", hold)):
        any_yaml.replace(root / f"{address}.yml", data)
    any_yaml.replace(root / "history/events/approved.yml", event)
    return policy, hold


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_edited_candidate_cannot_change_reviewed_choice_or_deferral(tmp_path, layout):
    root = tmp_path / layout
    policy, _ = reviewed_shop(root)
    snapshot = load(root)
    assert not snapshot.errors
    original = effective_answers(snapshot)
    assert len(original) == 1 and original[0].option.strings("defers") == ["pain/delay"]
    snapshot.entries["decision/policy"].write("options", [{"id": "five", "sets": {"parameter/hold": {"value": 3}}}])
    assert effective_answers(snapshot) == original
    assert any(item.value == 5 for item in prescriptions(snapshot))
    assert record_data(original[0].option) == policy["options"][0]


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_hypothetical_resolves_original_live_only_reviewed_fingerprint(tmp_path, layout):
    root = tmp_path / layout
    _, hold = reviewed_shop(root)
    snapshot = load(root)
    before = {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}
    projected = option_snapshot(snapshot, Record({"sets": {"parameter/hold": {"value": 3}}}))
    assert projected.history.resolve("parameter/hold", fingerprint(hold), projected.entries) == hold
    assert effective_answers(projected)[0].id == "approved"
    assert projected.history.content == {}
    assert {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()} == before


def test_pending_event_does_not_select_or_defer(tmp_path):
    reviewed_shop(tmp_path / "facts", pending=True)
    assert effective_answers(load(tmp_path / "facts")) == ()


def test_inline_answer_is_refused_instead_of_establishing_policy(tmp_path):
    policy, _ = reviewed_shop(tmp_path / "facts")
    policy["answer"] = {"chose": "five"}
    any_yaml.replace(tmp_path / "facts/decision/policy.yml", policy)
    assert load(tmp_path / "facts").errors


def test_wholly_superseded_metadata_only_choice_is_no_longer_effective(tmp_path):
    root = tmp_path / "facts"
    policy, hold = reviewed_shop(root)
    policy["options"] = [{"id": "five", "defers": ["pain/delay"]}, {"id": "reject"}]
    any_yaml.replace(root / "decision/policy.yml", policy)
    first = cast("dict[str, Value]", any_yaml.load_plain((root / "history/events/approved.yml").read_text()))
    before, after = first["before"], first["after"]
    assert isinstance(before, dict) and isinstance(after, dict)
    before["decision/policy"] = after["decision/policy"] = fingerprint(policy)
    first["receipt"] = build_receipt(
        review_cards(Snapshot(entries={"decision/policy": Record(policy), "parameter/hold": Record(hold)}), ["decision/policy"])
    )
    any_yaml.replace(root / "history/events/approved.yml", first)
    second = {
        **first,
        "choice": {"decision": "decision/policy", "option": "reject"},
        "supersedes": [{"event": "approved", "target": target, "fields": []} for target in before],
    }
    any_yaml.replace(root / "history/events/rejected.yml", second)
    snapshot = load(root)
    assert not snapshot.errors
    assert [answer.option.text("id") for answer in effective_answers(snapshot)] == ["reject"]


@pytest.mark.parametrize("pending", [False, True])
@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_supersession_preserves_only_surviving_reviewed_meaning(tmp_path, layout, pending):
    root = tmp_path / layout
    policy, hold = reviewed_shop(root)
    options = policy["options"]
    assert isinstance(options, list)
    options.append({"id": "three", "sets": {"parameter/hold": {"value": 3}}, "defers": ["pain/other"]})
    any_yaml.replace(root / "decision/policy.yml", policy)
    first = cast("dict[str, Value]", any_yaml.load_plain((root / "history/events/approved.yml").read_text()))
    before, after = first["before"], first["after"]
    assert isinstance(before, dict) and isinstance(after, dict)
    before["decision/policy"] = after["decision/policy"] = fingerprint(policy)
    first["receipt"] = build_receipt(
        review_cards(Snapshot(entries={"decision/policy": Record(policy), "parameter/hold": Record(hold)}), ["decision/policy"])
    )
    any_yaml.replace(root / "history/events/approved.yml", first)
    three = {**hold, "value": 3}
    second = {
        **first,
        "choice": {"decision": "decision/policy", "option": "three"},
        "condition": "pending" if pending else "effective",
        "supersedes": [
            {"event": "approved", "target": "parameter/hold", "fields": [["value"]]},
            {"event": "approved", "target": "decision/policy", "fields": []},
        ],
        "after": {**after, "parameter/hold": fingerprint(hold if pending else three)},
        "receipt": build_receipt(review_cards(load(root), ["decision/policy"])),
    }
    any_yaml.replace(root / "history/events/replaced.yml", second)
    if not pending:
        any_yaml.replace(root / "history/content" / f"{fingerprint(hold)}.yml", hold)
        any_yaml.replace(root / "parameter/hold.yml", three)
    snapshot = load(root)
    assert not snapshot.errors
    assert {p.value for p in prescriptions(snapshot) if p.path == ("value",)} == {5 if pending else 3}
    assert {target for answer in effective_answers(snapshot) for target in answer.option.strings("defers")} == {
        "pain/delay" if pending else "pain/other"
    }


def test_bound_history_fill_uses_reviewed_template_instead_of_live_option(tmp_path):
    root = tmp_path / "facts"
    policy, hold = reviewed_shop(root)
    policy["options"] = [{"id": "five", "sets": {"parameter/hold": {"value": {"fill": "duration"}}}}]
    reviewed_ref = fingerprint(record_data(validate_entry(policy)))
    first = cast("dict[str, Value]", any_yaml.load_plain((root / "history/events/approved.yml").read_text()))
    before, after, choice = first["before"], first["after"], first["choice"]
    assert isinstance(before, dict) and isinstance(after, dict) and isinstance(choice, dict)
    before["decision/policy"] = after["decision/policy"] = reviewed_ref
    choice["fills"] = {"duration": 5}
    first["receipt"] = build_receipt(
        review_cards(
            Snapshot(entries={"decision/policy": validate_entry(policy), "parameter/hold": Record(hold)}),
            ["decision/policy"],
            fills={"decision/policy": {"duration": 5}},
        )
    )
    any_yaml.replace(root / "history/events/approved.yml", first)
    any_yaml.replace(root / "history/content" / f"{reviewed_ref}.yml", policy)
    policy["options"] = [{"id": "five", "sets": {"parameter/hold": {"value": 3}}}]
    any_yaml.replace(root / "decision/policy.yml", policy)
    snapshot = load(root)
    assert not snapshot.errors
    assert {p.value for p in prescriptions(snapshot) if p.path == ("value",)} == {5}


@pytest.mark.parametrize("change", ["candidate", "call", "result", "new-result"])
def test_t1_exception_remains_bounded_to_the_reviewed_call_and_results(change):
    snapshot = load_fixture(Path("evals/T1-capture/sol/entries"))
    call = next(step for step in snapshot.entries["flow/launch"].records("steps") if step.text("id") == "spawn")
    result = "flow/worker#outcomes/execute/report"
    reviewed = snapshot.subjects[result]
    option: dict[str, Value] = {
        "id": "accept",
        "accepts": [
            {
                "call": "flow/launch#steps/spawn",
                "reviewed": record_data(call),
                "obligations": [
                    *[
                        {"kind": "handling", "result": address, "reviewed": record_data(snapshot.subjects[address])}
                        for address in sorted(snapshot.completions("flow/worker"))
                    ],
                    {"kind": "handling", "result": "failure"},
                    {"kind": "handling", "result": "silence"},
                    {"kind": "timing", "result": "silence"},
                ],
            }
        ],
    }
    decision = "decision/result-responsibility"
    snapshot.entries[decision].write("options", [option])
    record_answer(snapshot, decision, "accept")
    if change == "candidate":
        snapshot.entries[decision].write("options", [])
    elif change == "call":
        call.write("does", "A different reviewed action.")
    elif change == "result":
        reviewed.child("to").write("complete", "A different reviewed result.")
    else:
        worker = snapshot.entries["flow/worker"].records("steps")[0]
        worker.write(
            "outcomes",
            [
                *[record_data(item) for item in worker.records("outcomes")],
                {"id": "new", "label": "Additional result", "to": {"complete": "New result."}},
            ],
        )
        snapshot = type(snapshot)(entries=snapshot.entries, history=snapshot.history)
    gaps = [finding for finding in check(snapshot) if finding.subject == "flow/launch#steps/spawn" and finding.check in {"C5d", "C5f"}]
    assert gaps
    if change == "candidate":
        assert all(finding.accepted_by == decision for finding in gaps)
    elif change == "call":
        assert all(not finding.accepted_by for finding in gaps)
    elif change == "result":
        assert any(finding.result == result and not finding.accepted_by for finding in gaps)
        assert any(finding.result == "silence" and finding.accepted_by == decision for finding in gaps)
    else:
        assert any(finding.result.endswith("/new") and not finding.accepted_by for finding in gaps)
