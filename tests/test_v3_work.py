"""Computed work at the checker surface (ogy-1ebi)."""

from dataclasses import replace
from pathlib import Path

import pytest
from tests.v3_records import edit_options

from ogy.v3.checks import check
from ogy.v3.cli import run
from ogy.v3.links import Finding
from ogy.v3.model import EffectiveAnswer, Record, parse_fields
from ogy.v3.records import record_data
from ogy.v3.rules import Rule
from ogy.v3.snapshot import Context, Snapshot, load
from ogy.v3.work import Status, computed_work

SHOP = Path("tests/fixtures/v3/pet-shop")
T1 = Path("evals/T1-capture/sol/entries")


def policy(snapshot: Snapshot) -> None:
    snapshot.add(
        Record(
            parse_fields(
                {
                    "kind": "decision",
                    "id": "policy",
                    "area": "shop",
                    "because": ["unknown"],
                    "options": [
                        {"id": "five", "sets": {"parameter/hold": {"value": 5}}},
                        {"id": "three", "sets": {"parameter/hold": {"value": 3}}},
                    ],
                    "proposal": {"chose": "three"},
                },
                "decision",
            )
        )
    )


def test_overlapping_labels_follow_precedence_and_preserve_parked_holes():
    """Given deferred owner work, its structural hole stays visible before its other labels."""
    snapshot = Snapshot()
    snapshot.answers = (EffectiveAnswer("later", "decision/defer", Record({"defers": ["parameter/hold"]})),)
    finding = Finding(Rule.PARAMETER_VALUE, "parameter/hold", "missing", field_path="value", snapshot=Context())
    report = computed_work(snapshot, [finding])
    item = next(item for item in report.items if item.finding == finding)
    assert item.labels == (Status.HOLE, Status.TO_ASK, Status.PARKED)
    assert item.headline == Status.HOLE
    assert report.counts[Status.HOLE] == report.counts[Status.TO_ASK] == report.counts[Status.PARKED] == 1
    assert item in report.owner_questions
    assert not report.agent_repairs
    assert "hole / to ask / parked" in report.render()


@pytest.mark.parametrize("effective", [False, True])
def test_only_effective_deferral_parks_named_work(effective):
    snapshot = Snapshot(answers=(EffectiveAnswer("a", "decision/defer", Record({"defers": ["flow/work"]}), effective=effective),))
    findings = [
        Finding(Rule.STEP_ACTION, "flow/work#steps/do", "missing", snapshot=Context()),
        Finding(Rule.STEP_ACTION, "flow/other#steps/do", "missing", snapshot=Context()),
    ]
    report = computed_work(snapshot, findings)
    assert report.counts[Status.PARKED] == int(effective)


def test_five_day_meaning_stays_settled_beside_waiting_three_and_failed_test():
    """Given approved five and pending three, neither the proposal nor a test rewrites five."""
    snapshot = Snapshot()
    policy(snapshot)
    snapshot.add(Record({"kind": "parameter", "id": "hold", "area": "shop", "value": 5}))
    snapshot.answers = (
        EffectiveAnswer("five", "decision/policy", Record({"id": "five", "sets": {"parameter/hold": {"value": 5}}})),
        EffectiveAnswer("three", "decision/policy", Record({"id": "three", "sets": {"parameter/hold": {"value": 3}}}), effective=False),
    )
    evidence = Finding(Rule.CONTRACT_SUCCESS, "decision/policy", "failed", field_path="verify[0]", snapshot=Context())
    report = computed_work(snapshot, [evidence])
    assert report.counts[Status.WAITING] == 1
    assert report.counts[Status.SETTLED] == 1
    assert any(item.subject == "decision/policy#effective/five" and item.labels == (Status.SETTLED,) for item in report.items)
    assert any(item.finding == evidence and not item.labels for item in report.items)
    assert "settled on this snapshot" in report.render()
    assert "owner-verified" not in report.render()
    assert "waiting" in report.render() and "three" in report.render()


@pytest.mark.parametrize("value", [3, "unknown"])
def test_changed_or_unknown_meaning_never_settles(value):
    snapshot = Snapshot()
    policy(snapshot)
    snapshot.add(Record(parse_fields({"kind": "parameter", "id": "hold", "area": "shop", "value": value}, "parameter")))
    snapshot.answers = (EffectiveAnswer("five", "decision/policy", Record({"id": "five", "sets": {"parameter/hold": {"value": 5}}})),)
    assert computed_work(snapshot, []).counts[Status.SETTLED] == 0


def test_unknown_reasons_remain_agent_research_without_owner_questions():
    snapshot = load(T1)
    findings = check(snapshot)
    report = computed_work(snapshot, findings)
    reasons = [item for item in report.items if item.finding and item.finding.check in {"C4a", "C4b"}]
    assert reasons
    assert all(item.labels == (Status.HOLE,) for item in reasons)
    assert all(item in report.agent_repairs and item not in report.owner_questions for item in reasons)
    assert all("agent research:" in item.line() for item in reasons)
    assert report == computed_work(snapshot, [replace(f, text="different wording") for f in findings])
    assert sum(f.check in {"C5d", "C5f"} for f in findings) == 14
    assert sum(f.check.startswith(("C4", "C6")) and not f.hint for f in findings) == 32


def test_check_prints_three_sections_without_changing_findings(capsys):
    """Given the shop, plain check prints derived work while keeping its ordinary result."""
    assert run(["check", str(SHOP)]) == 0
    output = capsys.readouterr().out
    assert "waiting:\n" in output
    assert "owner questions (to ask):\n" in output
    assert "agent repairs:\n" in output
    assert "decision/hold-policy#proposal/short" in output
    assert "computed work (proposed; counts overlap)" in output


def test_loaded_five_remains_snapshot_settled_while_three_waits(monkeypatch, capsys):
    """Plain loading trusts the pick provisionally; the display claims no verified assent."""
    snapshot = load(SHOP)
    snapshot.entries["parameter/hold"].write("value", 5)
    snapshot.entries["decision/hold-policy"].write("answer", {"chose": "long"})
    monkeypatch.setattr("ogy.v3.cli.load", lambda *args, **kwargs: snapshot)
    assert run(["check", str(SHOP)]) == 0
    output = capsys.readouterr().out
    assert "decision/hold-policy#effective/long: settled on this snapshot" in output
    assert "decision/hold-policy#proposal/short: waiting" in output
    assert "proposed" in output
    assert "owner-verified" not in output


def test_projected_waiting_hole_has_all_applicable_labels_in_order():
    snapshot = Snapshot()
    policy(snapshot)
    snapshot.answers = (EffectiveAnswer("later", "decision/defer", Record({"defers": ["decision/policy#options/three"]})),)
    finding = Finding(
        Rule.PARAMETER_VALUE, "decision/policy#options/three/parameter/hold", "missing", field_path="value", snapshot=Context()
    )
    report = computed_work(snapshot, [finding])
    item = next(item for item in report.items if item.finding == finding)
    assert item.labels == (Status.HOLE, Status.TO_ASK, Status.WAITING, Status.PARKED)
    assert item.headline == Status.HOLE
    assert all(item.labels == (Status.SETTLED,) for item in report.items if Status.SETTLED in item.labels)


@pytest.mark.parametrize("variant", [Rule.KNOWN_REASON, Rule.MISSING_APPROVAL, Rule.CONTRACT_SUCCESS, Rule.SOURCE_INSPECTION])
def test_approval_observation_and_evidence_keep_their_own_findings(variant):
    finding = Finding(variant, "parameter/hold", "unresolved", field_path="because", snapshot=Context())
    (item,) = computed_work(Snapshot(), [finding]).items
    assert item.finding is finding
    assert (Status.HOLE in item.labels) == (finding.category == "structure")
    assert (Status.TO_ASK in item.labels) == (finding.responsible_party == "owner")


def test_pending_answer_without_proposal_is_waiting():
    snapshot = Snapshot()
    policy(snapshot)
    snapshot.entries["decision/policy"].drop("proposal")
    snapshot.answers = (EffectiveAnswer("conditional", "decision/policy", Record({"id": "three"}), effective=False),)
    report = computed_work(snapshot, [])
    assert report.counts[Status.WAITING] == 1
    assert report.counts[Status.SETTLED] == 0
    assert report.counts[Status.TO_ASK] == 0


def test_reviewed_deferral_survives_mutable_candidate_rewrite():
    snapshot = Snapshot()
    policy(snapshot)
    snapshot.answers = (EffectiveAnswer("defer", "decision/policy", Record({"id": "five", "defers": ["parameter/hold"]})),)
    snapshot.entries["decision/policy"].write("options", [{"id": "five", "defers": ["parameter/other"]}])
    findings = [
        Finding(Rule.PARAMETER_VALUE, f"parameter/{name}", "missing", field_path="value", snapshot=Context()) for name in ("hold", "other")
    ]
    report = computed_work(snapshot, findings)
    parked = [item.subject for item in report.items if Status.PARKED in item.labels]
    assert parked == ["parameter/hold"]


def test_unknown_proposal_pick_never_creates_waiting_or_settlement():
    snapshot = Snapshot()
    policy(snapshot)
    snapshot.entries["decision/policy"] = snapshot.entries["decision/policy"].patched(
        Record(parse_fields({"proposal": {"chose": "unknown"}}, "decision"))
    )
    report = computed_work(snapshot, check(snapshot))
    assert report.counts[Status.WAITING] == report.counts[Status.SETTLED] == 0


def test_shared_effective_view_supplies_the_proposal():
    snapshot = Snapshot()
    policy(snapshot)
    snapshot.answers = (
        EffectiveAnswer("proposal", "decision/edit", Record({"sets": {"decision/policy": {"proposal": {"chose": "five"}}}})),
    )
    report = computed_work(snapshot, [])
    assert any(item.subject == "decision/policy#proposal/five" for item in report.waiting)
    assert not any(item.subject == "decision/policy#proposal/three" for item in report.waiting)


def test_changed_proposal_under_same_pick_still_waits():
    """Reusing the reviewed option id cannot conceal a newly proposed meaning."""
    snapshot = Snapshot()
    policy(snapshot)
    snapshot.entries["decision/policy"].write("proposal", {"chose": "five"})
    snapshot.answers = (EffectiveAnswer("five", "decision/policy", Record({"id": "five", "sets": {"parameter/hold": {"value": 5}}})),)
    assert not computed_work(snapshot, []).waiting
    edit_options(snapshot.entries["decision/policy"])[0].write("sets", {"parameter/hold": {"value": 3}})
    assert computed_work(snapshot, []).waiting


def test_status_is_not_accepted_from_yaml(tmp_path):
    (tmp_path / "pain").mkdir()
    (tmp_path / "pain/problem.yml").write_text("kind: pain\nid: problem\narea: shop\nstatus: settled\n")
    assert load(tmp_path).errors


def test_unknown_candidate_under_approved_pick_keeps_five_settled():
    """An unknown candidate owns its projected holes even when it reuses the approved id."""
    snapshot = load(SHOP)
    snapshot.entries["parameter/hold"].write("value", 5)
    decision = snapshot.entries["decision/hold-policy"]
    approved = decision.options()[1]
    snapshot.answers = (EffectiveAnswer("five", "decision/hold-policy", approved),)
    decision.write("proposal", {"chose": "long"})
    decision.write(
        "options",
        [
            record_data(
                Record(parse_fields({"options": [{"id": "long", "sets": {"parameter/hold": {"value": "unknown"}}}]}, "decision")).options()[
                    0
                ]
            )
        ],
    )
    report = computed_work(snapshot, check(snapshot))
    assert report.counts[Status.SETTLED] == 1
    assert any(item.subject == "decision/hold-policy#effective/long" and item.labels == (Status.SETTLED,) for item in report.items)
    assert any(item.subject == "decision/hold-policy#proposal/long" for item in report.waiting)
    assert any(item.finding and Status.HOLE in item.labels for item in report.waiting)


def test_effective_decision_deferral_parks_waiting_proposal_and_its_holes():
    snapshot = load(SHOP)
    snapshot.answers = (EffectiveAnswer("later", "decision/defer", Record({"defers": ["decision/hold-policy"]})),)
    snapshot.entries["decision/hold-policy"].write("because", [])
    report = computed_work(snapshot, check(snapshot))
    proposal = next(item for item in report.waiting if item.subject == "decision/hold-policy#proposal/short")
    assert proposal.labels == (Status.WAITING, Status.PARKED)
    assert any(item.finding and Status.HOLE in item.labels and Status.PARKED in item.labels for item in report.items)
    assert all(item.labels == (Status.SETTLED,) for item in report.items if Status.SETTLED in item.labels)


def test_plain_check_distinguishes_status_lines_from_finding_codes(capsys):
    assert run(["check", str(T1)]) == 0
    lines = capsys.readouterr().out.splitlines()
    codes = {finding.check for finding in check(load(T1))}
    assert lines[0].startswith("# snapshot:")
    assert all(line.startswith("status:") or line.split()[0] in codes for line in lines[1:])
    assert sum(line.startswith("C4a ") for line in lines) == 14
    assert sum(line.startswith("C4b ") for line in lines) == 17
