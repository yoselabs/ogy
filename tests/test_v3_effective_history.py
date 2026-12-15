"""Reviewed events own effective meaning (ogy-xipo); candidates cannot rewrite it."""

from pathlib import Path
from types import SimpleNamespace
from typing import cast

import any_yaml
import pytest
from git_porcelain import Sha, Tree
from tests.v3_records import load_fixture, record_answer, write_answer

from ogy.v3 import git_reader
from ogy.v3.assignments import effective_answers, prescriptions
from ogy.v3.candidates import option_snapshot
from ogy.v3.checks import check
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history_events import seal_answer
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
    before: dict[str, Value] = {"decision/policy": fingerprint(policy), "parameter/hold": fingerprint(hold)}
    event: dict[str, Value] = {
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
    any_yaml.replace(root / "history/events/approved.yml", seal_answer("approved", event))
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


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_inline_answer_without_history_is_refused_instead_of_establishing_policy(tmp_path, layout):
    """ogy-pl65: Given a raw pick without history, loading refuses assent in either layout."""
    root = tmp_path / layout
    policy: dict[str, Value] = {"kind": "decision", "id": "policy", "area": "shop", "options": [{"id": "five"}]}
    policy["answer"] = {"chose": "five"}
    assert effective_answers(Snapshot(entries={"decision/policy": Record(policy)})) == ()
    any_yaml.replace(root / "decision/policy.yml", policy)
    snapshot = load(root)
    assert any("entry.answer: unknown field" in error.text for error in snapshot.errors)
    assert effective_answers(snapshot) == ()
    assert any(finding.check == "R1" and finding.subject == "decision/policy" for finding in check(snapshot))


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("receipt", ["valid", "missing", "changed"])
def test_plain_load_counts_only_receipt_backed_history(tmp_path, layout, receipt):
    """ogy-pl65: Given an answer event, only its intact retained review establishes an answer."""
    root = tmp_path / layout
    reviewed_shop(root)
    event_path = root / "history/events/approved.yml"
    event = cast("dict[str, Value]", any_yaml.load_plain(event_path.read_text()))
    if receipt == "missing":
        del event["receipt"]
    elif receipt == "changed":
        retained = event["receipt"]
        assert isinstance(retained, dict)
        retained["meaning"] = "0" * 64
    any_yaml.replace(event_path, seal_answer("approved", event))
    snapshot = load(root)
    if receipt == "valid":
        assert not snapshot.errors
        assert [answer.id for answer in effective_answers(snapshot)] == ["approved"]
    else:
        assert snapshot.errors
        expected = "answer requires a receipt mapping" if receipt == "missing" else "receipt meaning mismatch"
        assert any(expected in error.text for error in snapshot.errors)
        assert effective_answers(snapshot) == ()
        assert any(finding.check == "R1" for finding in check(snapshot))


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_each_revision_uses_its_constitution_for_reviewed_foundations(tmp_path, monkeypatch, layout):
    """ogy-pl65: Saved selectors and the absent-config default ignore working-copy settings."""
    root = tmp_path / layout
    config = tmp_path / "base.yml" if layout == "entries" else root / "base.yml"
    for identity in ("constitution", "policy"):
        any_yaml.replace(root / f"area/{identity}.yml", {"kind": "area", "id": identity, "area": identity})
    any_yaml.replace(
        root / "decision/foundation.yml",
        {"kind": "decision", "id": "foundation", "area": "policy", "options": [{"id": "keep"}]},
    )
    any_yaml.replace(
        root / "decision/child.yml",
        {"kind": "decision", "id": "child", "area": "policy", "because": ["decision/foundation"]},
    )
    write_answer(root, "decision/foundation", "keep")
    revisions = {}
    for revision, selector in (("a", "policy"), ("b", "constitution")):
        any_yaml.replace(config, {"format": "ogy-v3", "constitution": f"area/{selector}"})
        revisions[revision] = {path.relative_to(tmp_path).as_posix(): path.read_bytes() for path in tmp_path.rglob("*.yml")}
    revisions["c"] = {path: content for path, content in revisions["b"].items() if path != config.relative_to(tmp_path).as_posix()}
    # The working copy disagrees with all immutable revisions and must never be consulted.
    any_yaml.replace(config, {"format": "ogy-v3", "constitution": "area/working"})

    def open_revision(revision, *, targets, start):
        assert set(targets) == {root, config}
        files = revisions[revision]
        tree = Tree(Sha(revision * 40), lambda: dict.fromkeys(files, ("100644", Sha("c" * 40))), files.get)
        return SimpleNamespace(root=tmp_path, commit=revision * 40, tree=lambda: tree, require_directory=lambda *_: None)

    monkeypatch.setattr(git_reader.RevisionReader, "open", open_revision)
    for revision, selector in (("a", "policy"), ("b", "constitution"), ("c", "constitution"), ("a", "policy")):
        snapshot = load(root, revision=revision)
        assert not snapshot.errors
        assert snapshot.context.constitution == f"area/{selector}"
        assert snapshot.context.revision == revision * 40
        assert snapshot.context.requested_revision == revision
        assert [answer.id for answer in effective_answers(snapshot)] == ["reviewed"]
        grounding = {(f.check, f.subject) for f in check(snapshot) if f.check in {"C4a", "C4b"}}
        assert grounding == (set() if selector == "policy" else {("C4a", "decision/foundation"), ("C4b", "decision/child")})
        assert option_snapshot(snapshot, Record({"sets": {}})).context == snapshot.context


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
    any_yaml.replace(root / "history/events/approved.yml", seal_answer("approved", first))
    second: dict[str, Value] = {
        **first,
        "choice": {"decision": "decision/policy", "option": "reject"},
        "supersedes": [{"event": "approved", "target": target, "fields": []} for target in before],
    }
    any_yaml.replace(root / "history/events/rejected.yml", seal_answer("rejected", second))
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
    any_yaml.replace(root / "history/events/approved.yml", seal_answer("approved", first))
    three = {**hold, "value": 3}
    second: dict[str, Value] = {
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
    any_yaml.replace(root / "history/events/replaced.yml", seal_answer("replaced", second))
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
    any_yaml.replace(root / "history/events/approved.yml", seal_answer("approved", first))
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
