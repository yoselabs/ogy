"""Recorded contract freshness scenarios (ogy-olcg); no runner execution."""

import ast
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import any_yaml
import pytest
from git_porcelain import Sha, Tree
from tests.v3_records import patch_record

from ogy.v3 import assignments
from ogy.v3 import git_reader as reader
from ogy.v3.cli import check, plain_check
from ogy.v3.evidence import bindings, check_evidence
from ogy.v3.links import Finding, option_snapshot
from ogy.v3.model import (
    EffectiveAnswer,
    EvidenceClaim,
    Record,
    RecordedEvidence,
    Supersession,
    Unresolved,
    Value,
    parse_fields,
    validate_entry,
)
from ogy.v3.records import record_data
from ogy.v3.snapshot import Context, Snapshot, load
from ogy.v3.values import FillValue


def shop() -> Snapshot:
    snapshot = Snapshot(context=Context(revision="a" * 40, requested_revision="saved"))
    entries: list[Value] = [
        {"kind": "area", "id": "shop", "area": "shop"},
        {
            "kind": "parameter",
            "id": "hold",
            "area": "shop",
            "value": 5,
            "unit": "days",
            "verify": [{"runner": "expiry-boundary", "inputs": ["parameter/cutoff"]}],
        },
        {"kind": "parameter", "id": "cutoff", "area": "shop", "value": 12, "unit": "hours"},
    ]
    for data in entries:
        snapshot.add(validate_entry(data))
    recorded = RecordedEvidence(bindings(snapshot, "parameter/hold", 0), "pass")
    snapshot.evidence_claims = (EvidenceClaim("parameter/hold", 0, recorded),)
    return snapshot


def verification(snapshot: Snapshot, *, projected: bool = False) -> list[Finding]:
    return [finding for finding in (check(snapshot) if projected else plain_check(snapshot)) if finding.check == "V1a"]


@pytest.mark.parametrize("before,after", [(0.0, -0.0), (1.0, 1)])
def test_inline_float_change_stales_cached_decision_input_evidence(before, after):
    """ogy-kq1l: Given passing fee evidence, an exact numeric change stales cached and fresh checks."""
    snapshot = load(Path("tests/fixtures/v3/pet-shop"))
    snapshot.context = replace(snapshot.context, revision="a" * 40)
    host = "parameter/fee"
    snapshot.add(
        Record(
            {
                "kind": "parameter",
                "id": "fee",
                "area": "shop",
                "value": before,
                "unit": "EUR",
                "verify": [{"runner": "fee-boundary", "inputs": ["decision/hold-policy"]}],
            }
        )
    )
    decision = snapshot.entries["decision/hold-policy"]
    decision.write("answer", {"chose": "short"})
    decision.write("options", [{"id": "short", "sets": {host: {"value": before}}}])
    recorded = bindings(snapshot, host, 0)
    snapshot.evidence_claims = (EvidenceClaim(host, 0, RecordedEvidence(recorded, "pass")),)
    assert not check_evidence(snapshot)
    decision.write("options", [{"id": "short", "sets": {host: {"value": after}}}])
    fresh = replace(snapshot)
    assert bindings(fresh, host, 0).value("inputs") != recorded.value("inputs")
    cached_findings = check_evidence(snapshot)
    assert cached_findings == check_evidence(fresh)
    assert any(f.check == "V1a" and f.field_path == "verify[0].evidence.bindings.inputs" for f in cached_findings)


@pytest.mark.parametrize("nonfinite", ["nan", "inf", "-inf"])
def test_nonfinite_inline_inputs_reuse_cache_without_passing_evidence(nonfinite):
    """ogy-kq1l: Nonfinite inputs stay unknown across cache reuse and cannot retain finite evidence."""
    snapshot = shop()
    decision = Record(
        {
            "kind": "decision",
            "id": "policy",
            "area": "shop",
            "answer": {"chose": "short"},
            "options": [{"id": "short", "sets": {"parameter/cutoff": {"value": 0.0}}}],
        }
    )
    snapshot.add(decision)
    snapshot.entries["parameter/hold"].write("verify", [{"runner": "expiry-boundary", "inputs": ["decision/policy"]}])
    snapshot.evidence_claims = (EvidenceClaim("parameter/hold", 0, RecordedEvidence(bindings(snapshot, "parameter/hold", 0), "pass")),)
    assert not check_evidence(snapshot)
    decision.write("options", [{"id": "short", "sets": {"parameter/cutoff": {"value": float(nonfinite)}}}])
    assert bindings(snapshot, "parameter/hold", 0).value("inputs") is Unresolved.UNKNOWN
    view = assignments.projection(snapshot)
    assert assignments.projection(snapshot) is view
    # A separately constructed NaN must also have a stable key despite NaN != NaN.
    decision.write("options", [{"id": "short", "sets": {"parameter/cutoff": {"value": float(nonfinite)}}}])
    assert assignments.projection(snapshot) is view
    assert check_evidence(snapshot) == check_evidence(replace(snapshot))
    assert any(f.field_path == "verify[0].evidence.bindings.inputs" for f in check_evidence(snapshot))
    decision.write("options", [{"id": "short", "sets": {"parameter/cutoff": {"value": 0.0}}}])
    assert assignments.projection(snapshot) is not view
    assert not check_evidence(snapshot)


def test_main_ordered_decision_evidence_remains_fresh():
    """ogy-9ncx: Recorded value/unit prescriptions retain main's binding order."""
    snapshot = shop()
    option = Record({"id": "short", "sets": {"parameter/hold": {"value": 3, "unit": "days"}}})
    snapshot.add(
        validate_entry(
            {
                "kind": "decision",
                "id": "policy",
                "area": "shop",
                "options": [record_data(option)],
                "verify": [{"runner": "expiry-boundary"}],
            }
        )
    )
    snapshot.answers = (EffectiveAnswer("short", "decision/policy", option),)
    recorded = bindings(snapshot, "decision/policy", 0)
    recorded.child("host").write(
        "effective",
        [
            {"answer": "short", "target": "parameter/hold", "path": [], "value": {}},
            {"answer": "short", "target": "parameter/hold", "path": ["value"], "value": 3},
            {"answer": "short", "target": "parameter/hold", "path": ["unit"], "value": "days"},
        ],
    )
    snapshot.evidence_claims = (EvidenceClaim("decision/policy", 0, RecordedEvidence(recorded, "pass")),)
    assert not [finding for finding in plain_check(snapshot) if finding.check in {"V1a", "V1b"}]


@pytest.mark.parametrize("change", ["superseded", "empty-history"])
def test_decision_hosted_evidence_tracks_surviving_prescriptions(change: str) -> None:
    """Given five-day decision evidence without inputs, superseding five with three stales it."""
    snapshot = shop()
    five = Record({"id": "five", "sets": {"parameter/hold": {"value": 5, "unit": "days"}}})
    snapshot.add(
        validate_entry(
            {
                "kind": "decision",
                "id": "expiry",
                "area": "shop",
                "options": [record_data(five)],
                "answer": {"chose": "five"},
                "verify": [{"runner": "expiry-boundary"}],
            }
        )
    )
    snapshot.answers = (EffectiveAnswer("five", "decision/expiry", five),)
    snapshot.evidence_claims = (EvidenceClaim("decision/expiry", 0, RecordedEvidence(bindings(snapshot, "decision/expiry", 0), "pass")),)
    assert not verification(snapshot)
    # Candidate edits cannot rewrite the reviewed answer used by evidence.
    patch_record(five).child("parameter/hold").write("value", 99)
    assert not verification(snapshot)
    three = EffectiveAnswer(
        "three",
        "decision/expiry",
        Record({"id": "three", "sets": {"parameter/hold": {"value": 3}}}),
        (Supersession("five", "parameter/hold", (("value",),)),),
    )
    snapshot.answers = (*snapshot.answers, three) if change == "superseded" else ()
    snapshot = option_snapshot(snapshot, Record({"sets": {"parameter/hold": {"value": 3}}}))
    assert [f.occurrence[-1] for f in verification(snapshot)] == ["host"]


@pytest.mark.parametrize("value", [Unresolved.MISSING, None, Unresolved.UNKNOWN, FillValue("days")])
def test_recording_an_incomplete_input_cannot_make_it_fresh(value: Value) -> None:
    """Given absent input content, recording matching bindings still requires a rerun."""
    snapshot = shop()
    content = snapshot.subjects["parameter/cutoff"]
    if value is Unresolved.MISSING:
        content.drop("value")
    else:
        content.write("value", value)
    snapshot.evidence_claims = (EvidenceClaim("parameter/hold", 0, RecordedEvidence(bindings(snapshot, "parameter/hold", 0), "pass")),)
    assert any(f.check == "C6a" for f in plain_check(snapshot))
    assert [f.occurrence[-1] for f in verification(snapshot)] == ["inputs"]


def test_blank_runner_with_matching_evidence_is_a_shape_error() -> None:
    """Given a whitespace runner and matching evidence, R1 refuses the contract shape."""
    snapshot = option_snapshot(shop(), Record({"sets": {"parameter/hold": {"verify": [{"runner": " \t\n", "inputs": []}]}}}))
    snapshot.evidence_claims = (EvidenceClaim("parameter/hold", 0, RecordedEvidence(bindings(snapshot, "parameter/hold", 0), "pass")),)
    assert any(f.check == "R1" and f.field_path == "verify[0].runner" for f in plain_check(snapshot))
    assert "runner" in {f.occurrence[-1] for f in verification(snapshot)}


@pytest.mark.parametrize("field", ["value", "runner"])
def test_matching_unbound_host_or_runner_cannot_certify_a_projection(field: str) -> None:
    """ogy-z5gn: Matching recorded fills are unresolved evidence, never malformed runners."""
    patch: Value = {"value": {"fill": "days"}} if field == "value" else {"verify": [{"runner": {"fill": "adapter"}}]}
    option = Record(parse_fields({"sets": {"parameter/hold": patch}}, "Option"))
    snapshot = option_snapshot(shop(), option)
    snapshot.evidence_claims = (EvidenceClaim("parameter/hold", 0, RecordedEvidence(bindings(snapshot, "parameter/hold", 0), "pass")),)
    assert not [f for f in plain_check(snapshot) if f.check == "R1"]
    assert ("host" if field == "value" else "runner") in {f.occurrence[-1] for f in verification(snapshot)}


@pytest.mark.parametrize("field", ["host", "runner", "code"])
def test_blank_recorded_binding_is_a_shape_error(field: str) -> None:
    snapshot = shop()
    recorded = bindings(snapshot, "parameter/hold", 0)
    recorded.write(field, " \t\n")
    snapshot.evidence_claims = (EvidenceClaim("parameter/hold", 0, RecordedEvidence(recorded, "pass")),)
    assert any(f.check == "R1" and f.field_path == f"verify[0].evidence.bindings.{field}" for f in plain_check(snapshot))
    assert field in {f.occurrence[-1] for f in verification(snapshot)}


def test_only_effective_builder_and_parser_read_raw_decision_choices() -> None:
    """Consumers use the effective view; candidate inspection stays at its explicit boundary."""
    violations = []
    for path in Path("src/ogy/v3").rglob("*.py"):
        if path.name in {"assignments.py", "model.py", "records.py", "candidates.py"}:
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            raw = False
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                raw = node.func.attr == "selected" or (
                    node.func.attr in {"get", "value", "text", "child", "records", "mapping", "strings"}
                    and bool(node.args)
                    and isinstance(node.args[0], ast.Constant)
                    and node.args[0].value in {"options", "answer"}
                )
            elif isinstance(node, ast.Subscript):
                raw = isinstance(node.slice, ast.Constant) and node.slice.value in {"options", "answer"}
            elif isinstance(node, ast.Compare):
                raw = isinstance(node.left, ast.Constant) and node.left.value in {"options", "answer"}
            if raw:
                violations.append(f"{path}:{getattr(node, 'lineno', '?')}")
    assert not violations, violations


@pytest.mark.parametrize("field", ["host", "inputs", "runner", "code"])
def test_each_changed_binding_requires_a_rerun(field: str) -> None:
    """Given a fresh run, changing any one recorded binding makes its claim stale."""
    snapshot = shop()
    assert not verification(snapshot)
    claim = snapshot.evidence_claims[0]
    assert claim.recorded is not None
    changed = deepcopy(record_data(claim.recorded.bindings))
    changed[field] = "different"
    snapshot.evidence_claims = (replace(claim, recorded=RecordedEvidence(Record(changed), "pass")),)
    findings = verification(snapshot)
    assert len(findings) == 1
    finding = findings[0]
    assert finding.occurrence == ("verify", 0, "evidence", "bindings", field)
    assert finding.field_path == f"verify[0].evidence.bindings.{field}"
    assert finding.category == "verification" and finding.responsible_party == "agent"
    assert "run" in finding.next_action and not finding.next_action.startswith("ask:")
    assert finding.addresses == ("parameter/hold", "parameter/cutoff")
    assert replace(finding, text="Other wording").identity == finding.identity


@pytest.mark.parametrize("field", ["host", "inputs", "runner", "code"])
@pytest.mark.parametrize("value", [Unresolved.MISSING, Unresolved.UNKNOWN, FillValue("binding"), None, "", "unknown"])
def test_missing_or_unknown_recorded_binding_never_counts(field: str, value: Value) -> None:
    snapshot = shop()
    claim = snapshot.evidence_claims[0]
    assert claim.recorded is not None
    data = deepcopy(record_data(claim.recorded.bindings))
    if value is Unresolved.MISSING:
        data.pop(field)
    else:
        data[field] = value
    snapshot.evidence_claims = (replace(claim, recorded=RecordedEvidence(Record(data), "pass")),)
    assert [f.occurrence for f in verification(snapshot)] == [("verify", 0, "evidence", "bindings", field)]


def test_five_day_evidence_cannot_certify_three_day_projection() -> None:
    """Given five-day evidence, a pending three-day option is stale only in projection."""
    snapshot = shop()
    snapshot.add(
        validate_entry(
            {
                "kind": "decision",
                "id": "policy",
                "area": "shop",
                "options": [{"id": "three", "sets": {"parameter/hold": {"value": 3}}}],
                "proposal": {"chose": "three"},
            }
        )
    )
    assert not verification(snapshot)
    findings = verification(snapshot, projected=True)
    assert len(findings) == 1
    assert findings[0].subject == "decision/policy#options/three/parameter/hold"
    assert findings[0].occurrence == ("verify", 0, "evidence", "bindings", "host")
    assert snapshot.entries["parameter/hold"].value("value") == 5
    projected = option_snapshot(snapshot, Record({"sets": {"parameter/hold": {"value": 3}}}))
    assert projected.evidence_claims == snapshot.evidence_claims
    assert len(verification(projected)) == 1


@pytest.mark.parametrize(
    "target,patch,field",
    [
        ("parameter/hold", {"value": 3}, "host"),
        ("parameter/cutoff", {"value": 13}, "inputs"),
        ("parameter/cutoff", {"value": True}, "inputs"),
        ("parameter/cutoff", {"value": Unresolved.UNKNOWN}, "inputs"),
    ],
)
def test_changed_current_policy_or_input_is_stale(target: str, patch: dict[str, Value], field: str) -> None:
    snapshot = option_snapshot(shop(), Record({"sets": {target: patch}}))
    assert field in {f.occurrence[-1] for f in verification(snapshot)}


@pytest.mark.parametrize("value", [True, 1.0])
def test_type_only_change_is_stale(value: Value) -> None:
    snapshot = shop()
    snapshot = option_snapshot(snapshot, Record({"sets": {"parameter/hold": {"value": 1}, "parameter/cutoff": {"value": 1}}}))
    snapshot.evidence_claims = (EvidenceClaim("parameter/hold", 0, RecordedEvidence(bindings(snapshot, "parameter/hold", 0), "pass")),)
    changed = option_snapshot(snapshot, Record({"sets": {"parameter/hold": {"value": value}, "parameter/cutoff": {"value": value}}}))
    assert {f.occurrence[-1] for f in verification(changed)} == {"host", "inputs"}


@pytest.mark.parametrize("revision", [".", None, "unknown", "HEAD", "a" * 7, "b" * 40])
def test_code_binding_requires_the_same_immutable_snapshot(revision: str | None) -> None:
    snapshot = shop()
    snapshot.context = replace(snapshot.context, revision=revision)
    assert [f.occurrence[-1] for f in verification(snapshot)] == ["code"]


@pytest.mark.parametrize("result", [None, "unavailable", "not-run"])
def test_missing_or_unavailable_result_is_not_evidence(result: str | None) -> None:
    snapshot = shop()
    claim = snapshot.evidence_claims[0]
    snapshot.evidence_claims = (
        replace(claim, recorded=None if result is None else RecordedEvidence(bindings(snapshot, claim.host, 0), result)),
    )
    assert [f.occurrence for f in verification(snapshot)] == [("verify", 0, "evidence", "result")]


def test_failed_result_can_be_fresh_without_claiming_success() -> None:
    snapshot = shop()
    snapshot.evidence_claims = (EvidenceClaim("parameter/hold", 0, RecordedEvidence(bindings(snapshot, "parameter/hold", 0), "fail")),)
    assert not verification(snapshot)
    snapshot.evidence_claims = ()
    assert not verification(snapshot)


def test_unclaimed_t1_contracts_do_not_add_findings() -> None:
    snapshot = load(Path("evals/T1-capture/sol/entries"))
    findings = check(snapshot)
    assert sum(f.check in {"C5d", "C5f"} for f in findings) == 14
    assert sum(f.check.startswith(("C4", "C6")) for f in findings) == 32
    assert sum(f.check == "C1c" for f in findings) == 45
    assert not any(f.check == "V1a" for f in findings)


@pytest.mark.parametrize("patch", [None, {"value": Unresolved.UNKNOWN}])
def test_unavailable_or_unknown_input_cannot_be_hashed_as_evidence(patch: Value) -> None:
    changed = option_snapshot(shop(), Record({"sets": {"parameter/cutoff": patch}}))
    assert bindings(changed, "parameter/hold", 0).value("inputs") is Unresolved.UNKNOWN
    assert "inputs" in {f.occurrence[-1] for f in verification(changed)}


def test_runner_change_and_missing_contract_require_a_rerun() -> None:
    snapshot = shop()
    changed = option_snapshot(
        snapshot, Record({"sets": {"parameter/hold": {"verify": [{"runner": "another-adapter", "inputs": ["parameter/cutoff"]}]}}})
    )
    assert "runner" in {f.occurrence[-1] for f in verification(changed)}
    changed = option_snapshot(snapshot, Record({"sets": {"parameter/hold": {"verify": []}}}))
    assert "runner" in {f.occurrence[-1] for f in verification(changed)}


def test_duplicate_contract_occurrences_keep_distinct_identity() -> None:
    snapshot = shop()
    host = snapshot.entries["parameter/hold"]
    contracts: list[Value] = [record_data(contract) for contract in host.records("verify")]
    snapshot = option_snapshot(snapshot, Record({"sets": {host.address: {"verify": contracts * 2}}}))
    snapshot.evidence_claims = (EvidenceClaim(host.address, 0), EvidenceClaim(host.address, 1))
    findings = verification(snapshot)
    assert len(findings) == 2
    assert {f.occurrence for f in findings} == {("verify", index, "evidence", "result") for index in (0, 1)}


def test_recorded_bindings_are_detached_and_plain_check_does_not_execute(tmp_path: Path) -> None:
    snapshot = shop()
    marker = tmp_path / "executed"
    runner = f"touch {marker}"
    snapshot = option_snapshot(
        snapshot, Record({"sets": {"parameter/hold": {"says": "unknown", "verify": [{"runner": runner, "inputs": []}]}}})
    )
    original = bindings(snapshot, "parameter/hold", 0)
    evidence = RecordedEvidence(original, "pass")
    snapshot.evidence_claims = (EvidenceClaim("parameter/hold", 0, evidence),)
    original.write("runner", "changed")
    assert not verification(snapshot)
    assert not marker.exists()
    snapshot.entries["parameter/hold"].write("unit", "hours")
    assert evidence.bindings.child("host").text("unit") == "days"
    assert [f.occurrence[-1] for f in verification(snapshot)] == ["host"]


def test_code_binding_comes_from_revision_reader_with_replacements_disabled(tmp_path: Path, monkeypatch) -> None:
    """Given an explicit revision read, the recorded binding uses its resolved SHA."""
    entry = shop().entries["parameter/hold"]
    files = {f"entries/{entry.address}.yml": any_yaml.dump(record_data(entry)).encode()}
    tree = Tree(Sha("c" * 40), lambda: dict.fromkeys(files, ("100644", Sha("b" * 40))), files.get)

    class Repository:
        def __init__(self, path, *, ambient, env):
            assert path == tmp_path and env == {"GIT_NO_REPLACE_OBJECTS": "1"}

        def run(self, cwd, *args, pin):
            assert args == ("rev-parse", "--show-toplevel") and pin is False
            return SimpleNamespace(out=str(tmp_path))

        def commit(self, revision):
            assert revision == "saved"
            return tree.sha

        def tree(self, revision):
            assert revision == str(tree.sha)
            return tree

        def read_regular_many(self, revision, paths):
            assert revision == str(tree.sha)
            return {path: files.get(path) for path in paths}

    monkeypatch.setattr(reader, "RealRepo", Repository)
    monkeypatch.chdir(tmp_path)
    snapshot = load(tmp_path / "entries", revision="saved")
    assert not snapshot.errors
    assert bindings(snapshot, entry.address, 0).text("code") == "c" * 40
