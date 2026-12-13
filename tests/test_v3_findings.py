"""Structured claim findings preserve the existing checker and readiness evidence."""

from dataclasses import replace
from itertools import pairwise
from pathlib import Path

import any_yaml
import pytest

from ogy.v3.cli import check, explanation, plain_check, run
from ogy.v3.graph import dependency_graph, dependency_paths
from ogy.v3.links import Finding
from ogy.v3.snapshot import Context, load

SOL = Path("evals/T1-capture/sol/entries")


@pytest.mark.parametrize(
    "code,hint,category",
    [
        ("C1", False, "structure"),
        ("C4a", False, "structure"),
        ("C5d", False, "structure"),
        ("C1c", False, "observation"),
        ("C9d", False, "approval"),
        ("C10a", False, "approval"),
        ("V1a", False, "verification"),
        ("V1b", False, "verification"),
        ("C6b", True, "hint"),
        ("R1", False, "integrity"),
    ],
)
def test_category_and_next_action_do_not_depend_on_message_parsing(code, hint, category):
    """Given any check family, its category follows the code rather than diagnostic words."""
    finding = Finding(code, "flow/launch", "Recover the missing fact.", hint=hint)
    assert finding.category == category
    assert finding.next_action
    reworded = replace(finding, text="A different instruction containing approval and verification.")
    assert reworded.category == category
    assert reworded.identity == finding.identity
    assert reworded.next_action == finding.next_action


def test_t1_findings_carry_context_without_changing_identities_or_edges():
    """Given frozen T1, metadata preserves structure and observation identities and explanation paths."""
    snapshot = load(SOL)
    baseline = check(snapshot)
    snapshot.context = Context(constitution="area/foundation", revision="a" * 40)
    findings = check(snapshot)
    assert {f.identity for f in findings} == {f.identity for f in baseline}
    assert len(findings) == 91
    assert sum(f.check in {"C5d", "C5f"} for f in findings) == 14
    assert sum(f.check.startswith(("C4", "C6")) for f in findings) == 32
    assert all(f.snapshot == snapshot.context for f in [*findings, *plain_check(snapshot)])
    assert all(f.category == ("observation" if f.check == "C1c" else "structure") and f.next_action for f in findings)
    paths = dependency_paths(snapshot, "flow/launch")
    edges = dependency_graph(snapshot)
    for finding in findings:
        if not any(address.split("#")[0] in paths for address in finding.addresses):
            continue
        chain = explanation(finding, paths).split(" | via: ")[1].split(" -> ")
        assert all(right in edges.get(left, set()) for left, right in pairwise(chain))


def test_option_differences_preserve_claim_metadata_and_snapshot():
    """Given an option that adds a hole, only new findings retain the option and input context."""
    snapshot = load(SOL)
    snapshot.context = Context(revision="b" * 40)
    policy = snapshot.entries["decision/result-timing"]
    policy.data["options"] = [{"id": "missing", "sets": {"parameter/follow-up-deadline": {"uses": []}}}]
    # The invalid field is an integrity fault in the projection, not a new structural obligation.
    projected = [f for f in check(snapshot) if "#options/missing/" in f.subject]
    assert len(projected) == 1
    finding = projected[0]
    assert finding.category == "integrity"
    assert finding.snapshot == snapshot.context
    assert finding.responsible_party == "agent" and finding.next_action
    assert {"parameter/follow-up-deadline", "decision/result-timing#options/missing"} <= set(finding.addresses)
    policy.data["options"] = [{"id": "unchanged", "sets": {"parameter/follow-up-deadline": {"value": "unknown"}}}]
    assert not any("#options/unchanged/" in f.subject for f in check(snapshot))


def test_cli_displays_metadata_beside_existing_explanations(capsys):
    """Given a structural readiness claim, the user sees category, snapshot, repair party and action."""
    assert run(["check", str(SOL), "--ready", "flow/launch"]) == 1
    lines = capsys.readouterr().out.splitlines()[1:]
    assert lines
    assert all(" | category: " in line and " | snapshot: . | responsible: " in line and " | next: " in line for line in lines)
    for line in lines:
        category = "observation" if line.startswith("C1c ") else "structure"
        assert f" | category: {category} |" in line
    assert all(" | via: " in line for line in lines)


def test_accepted_gaps_retain_structural_category_and_owner_repair_party():
    """An accepted limitation remains visible without inventing runtime responsibility or owner authority."""
    snapshot = load(Path("tests/fixtures/v3/delegate-missing"))
    finding = next(f for f in check(snapshot) if f.check == "C5d")
    accepted = replace(finding, accepted_by="decision/exception")
    assert accepted.category == finding.category == "structure"
    assert accepted.responsible_party == "owner"
    assert accepted.next_action.startswith("ask: ")
    assert "decision/exception" in accepted.next_action
    assert accepted.snapshot == finding.snapshot


@pytest.mark.parametrize("identity", ["expiry", "deadline"])
def test_unknown_policy_value_requires_owner_answer(tmp_path, identity):
    """ogy-3eqp: an unknown duration needs an answer, without an effective grant."""
    (tmp_path / "parameter").mkdir()
    (tmp_path / f"parameter/{identity}.yml").write_text(
        any_yaml.dump({"id": identity, "kind": "parameter", "area": "shop", "value": "unknown", "unit": "days"})
    )
    finding = next(f for f in check(load(tmp_path)) if f.check == "C6a")
    assert finding.responsible_party == "owner"
    assert finding.next_action.startswith("ask: ")
    assert f"parameter/{identity}" in finding.next_action
    assert replace(finding, text="Different wording").next_action == finding.next_action


@pytest.mark.parametrize("answer,code", [({}, "R1"), ({"chose": "missing"}, "C1"), ({"chose": 3}, "R1")])
def test_missing_or_invalid_answer_selection_requires_owner(tmp_path, capsys, answer, code):
    """ogy-3eqp: the checker cannot invent or repair an owner's selection."""
    (tmp_path / "decision").mkdir()
    (tmp_path / "decision/policy.yml").write_text(
        any_yaml.dump({"id": "policy", "kind": "decision", "area": "shop", "options": [{"id": "keep"}], "answer": answer})
    )
    assert run(["check", str(tmp_path)]) == (3 if code == "R1" else 1)
    line = next(line for line in capsys.readouterr().out.splitlines() if line.startswith(code + " "))
    assert " | responsible: owner | next: ask: " in line
    assert "decision/policy" in line


def test_dangling_reference_is_agent_repair():
    """ogy-3eqp: a typed dangling address permits a structural repair, without a policy choice."""
    snapshot = load(SOL)
    snapshot.entries["decision/result-timing"].data["uses"] = ["parameter/missing"]
    finding = next(f for f in check(snapshot) if f.check == "C1" and f.field_path == "uses[0]")
    assert finding.responsible_party == "agent"
    assert not finding.next_action.startswith("ask: ")


@pytest.mark.parametrize("command", ["check", "show"])
def test_loader_integrity_diagnostic_carries_metadata(tmp_path, capsys, command):
    """ogy-3eqp: both commands render loader refusals through structured findings."""
    (tmp_path / "broken.yml").write_text("[broken")
    args = [command, *(["flow/launch"] if command == "show" else []), str(tmp_path)]
    assert run(args) == 3
    assert " | category: integrity | snapshot: . | responsible: agent | next: " in capsys.readouterr().out


def test_invalid_readiness_diagnostic_carries_metadata(capsys):
    """ogy-3eqp: a nonexistent readiness target remains a C1 failure with context."""
    assert run(["check", str(SOL), "--ready", "flow/missing"]) == 1
    line = capsys.readouterr().out.splitlines()[-1]
    assert line.startswith("C1 flow/missing ")
    assert " | category: structure | snapshot: . | responsible: agent | next: " in line
