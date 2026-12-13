"""Three barriers and scoped readiness at the public CLI (ogy-f1eo, ogy-ldge)."""

from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import any_yaml
import pytest

from ogy.v3 import cli, readiness
from ogy.v3.evidence import bindings
from ogy.v3.graph import dependency_paths
from ogy.v3.model import ApprovalClaim, EvidenceClaim, Record, RecordedEvidence, Value
from ogy.v3.readiness import Readiness
from ogy.v3.snapshot import Snapshot, TrustedRunner, load
from ogy.v3.transactions import preview_batch

T1 = Path("evals/T1-capture/sol/entries")
SHOP = Path("tests/fixtures/v3/pet-shop")


@pytest.mark.parametrize("depth,same_id", [(0, False), (1, False), (2, False), (1, True), (2, True)])
@pytest.mark.parametrize("field,value", [("id", "renamed"), ("kind", "term"), ("area", "elsewhere")])
@pytest.mark.parametrize("assignment", ["rewrite", "repeat", "remove", "fill"])
def test_nested_identity_prescriptions_refuse_all_barriers(monkeypatch, capsys, *, depth, same_id, field, value, assignment):
    """ogy-f1eo: Nested identity rewrites fail save, handoff and readiness, even with ancestor ids."""
    snapshot = load(SHOP)
    if assignment == "repeat":
        value = snapshot.entries["parameter/hold"].value(field)
    elif assignment == "remove":
        value = None
    elif assignment == "fill":
        value = {"fill": "identity"}
    effects: Value = {"parameter/hold": {field: value}}
    for index in range(depth):
        effects = {"decision/hold-policy": {"options": [{"id": "short" if same_id else f"inner-{index}", "sets": effects}]}}
    snapshot.entries["decision/hold-policy"].write("options", [{"id": "short", "sets": effects}])
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    for flags in ([], ["--ready", "flow/launch"]):
        assert cli.run(["check", ".", *flags]) == 3
        assert "R1 " in capsys.readouterr().out
    candidate = preview_batch(snapshot, {"members": [], "inspection": {}})
    assert not candidate.can_save and candidate.snapshot is None
    assert any(f.check == "R1" for f in candidate.findings)


def test_projected_verification_displays_evidence_for_its_parameter(monkeypatch, capsys):
    """ogy-f1eo: Fresh three-day evidence is shown with the stale five-day projection's obligation."""
    snapshot = load(SHOP)
    snapshot.context = replace(snapshot.context, revision="a" * 40)
    host = "parameter/hold"
    snapshot.entries[host].write("verify", [{"runner": "expiry-boundary"}])
    snapshot.evidence_claims = (EvidenceClaim(host, 0, RecordedEvidence(bindings(snapshot, host, 0), "pass")),)
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 1
    output = capsys.readouterr().out
    projected = output.split("obligation: decision/hold-policy#options/long/parameter/hold |", 1)[1].split("\nobligation:", 1)[0]
    assert "V1a " in projected
    assert "evidence: recorded results; no implicit execution" in projected
    assert "parameter/hold#verify/0:" in projected and '"result": "pass"' in projected
    assert "none selected for this obligation" not in projected


def test_reordered_inline_patch_invalidates_cached_readiness():
    """ogy-kq1l: Reordering an answered patch stales evidence equally with and without a cache."""
    snapshot = load(SHOP)
    snapshot.context = replace(snapshot.context, revision="a" * 40)
    host = "decision/hold-policy"
    decision = snapshot.entries[host]
    decision.write("answer", {"chose": "short"})
    decision.write(
        "options", [{"id": identity, "sets": {"parameter/hold": {"value": 3, "unit": "calendar days"}}} for identity in ("short", "long")]
    )
    decision.child("proposal").write("chose", "long")
    snapshot.evidence_claims = (EvidenceClaim(host, 0, RecordedEvidence(bindings(snapshot, host, 0), "pass")),)
    assert Readiness(snapshot, "flow/launch", tuple(cli.check(snapshot))).exit_code == 0
    options: Value = [
        {"id": "short", "sets": {"parameter/hold": {"unit": "calendar days", "value": 3}}},
        {"id": "long", "sets": {"parameter/hold": {"value": 3, "unit": "calendar days"}}},
    ]
    decision.write("options", options)
    cached = Readiness(snapshot, "flow/launch", tuple(cli.check(snapshot)))
    fresh = replace(snapshot)
    uncached = Readiness(fresh, "flow/launch", tuple(cli.check(fresh)))
    assert cached.findings == uncached.findings
    assert cached.exit_code == uncached.exit_code == 1
    assert any(f.check == "V1a" for f in cached.scoped)


def test_partial_capture_can_save_and_hand_over_but_cannot_claim_ready(capsys):
    """Given T1's holes, preview and handoff succeed; readiness retains the blockers."""
    candidate = preview_batch(load(T1), {"members": [], "inspection": {}})
    assert candidate.can_save
    assert cli.run(["check", str(T1)]) == 0
    output = capsys.readouterr().out
    assert sum(line.startswith(("C5d ", "C5f ")) for line in output.splitlines()) == 14
    assert sum(line.startswith(("C4", "C6")) for line in output.splitlines()) == 32
    assert cli.run(["check", str(T1), "--ready", "flow/launch"]) == 1
    output = capsys.readouterr().out
    assert "claim: flow/launch" in output
    assert "structural completeness: blocked" in output
    assert "not universal correctness" in output
    assert "obligation:" in output and "status: hole" in output


def test_save_refusal_keeps_other_applicable_diagnostics():
    """Given an identity fault in a projected option, refuse while retaining T1's holes."""
    batch: Value = [
        {
            "address": "decision/result-timing",
            "patch": {"options": [{"id": "collide", "sets": {"term/worker": {"area": "delegation"}}}]},
        }
    ]
    result = preview_batch(load(T1), batch)
    assert result.snapshot is None and not result.can_save
    assert any(f.check == "R1" for f in result.findings)
    assert sum(f.check in {"C5d", "C5f"} for f in result.findings) == 14


def test_shop_separates_claims_and_displays_exact_meaning(monkeypatch, capsys):
    """Given a selected unapproved hold and missing evidence, each result fails independently."""
    snapshot = load(SHOP)
    snapshot.entries["parameter/hold"].write("value", 5)
    snapshot.approval_claims = (ApprovalClaim("parameter/hold", (("value",),)),)
    snapshot.evidence_claims = (EvidenceClaim("decision/hold-policy", 0),)
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    assert cli.run(["check", "."]) == 0
    capsys.readouterr()
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 1
    output = capsys.readouterr().out
    assert "structural completeness: pass" in output
    assert "current approval: blocked" in output
    assert "selected verification: blocked" in output
    assert '"value": 5' in output
    assert "approval:" in output and "evidence:" in output
    assert "checked observations: not requested" in output


def test_observation_blocks_only_when_requested(monkeypatch, capsys):
    """Given an unknown source revision, structure passes; an observation claim fails."""
    snapshot = load(SHOP)
    snapshot.entries["flow/launch"].write("src", [{"location": "missing.py", "revision": "unknown"}])
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 0
    capsys.readouterr()
    assert cli.run(["check", ".", "--ready", "flow/launch", "--observations"]) == 1
    assert "checked observations: blocked" in capsys.readouterr().out


def test_loaded_choice_is_never_presented_as_receipt_verified(monkeypatch, capsys):
    """Given a plain YAML choice, readiness names its actual trust boundary."""
    snapshot = load(SHOP)
    snapshot.entries["parameter/hold"].write("value", 5)
    snapshot.entries["decision/hold-policy"].write("answer", {"chose": "long"})
    snapshot.approval_claims = (ApprovalClaim("parameter/hold", (("value",),)),)
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    # The full check also compares the proposed three-day projection to the recorded five.
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 1
    output = capsys.readouterr().out
    assert "recorded in the base, not receipt-verified" in output
    assert "five calendar days" in output
    assert '"value": 3' in output and "candidate choices (not approval)" in output
    assert "C10a decision/hold-policy#options/short/parameter/hold" in output


def test_integrity_outside_closure_still_refuses_claim(tmp_path, capsys):
    """Given corrupt unrelated input, no scoped readiness claim promises a trustworthy base."""
    (tmp_path / "bad.yml").write_text("kind: invalid\n")
    assert cli.run(["check", str(tmp_path), "--ready", "flow/launch"]) == 3
    assert "trustworthy base" in capsys.readouterr().out


def test_outside_work_is_visible_without_vetoing_shop(monkeypatch, capsys):
    """Given unrelated unfinished work, readiness explains its exclusion and still passes."""
    snapshot = load(SHOP)
    snapshot.add(Record({"kind": "flow", "id": "outside", "area": "shop"}))
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 0
    output = capsys.readouterr().out
    assert "outside: C5a flow/outside" in output
    assert "scope: flow/outside |" not in output
    assert "scope: parameter/hold | via: flow/launch" in output


def test_outside_parameter_finding_displays_registered_context(capsys):
    """ogy-q8iz: Given an unused parameter, scoped readiness shows its registered diagnostic context."""
    assert cli.run(["check", "tests/fixtures/v3/delegate-missing", "--ready", "flow/launch"]) == 1
    outside = next(line for line in capsys.readouterr().out.splitlines() if line.startswith("outside: C6b "))
    assert outside == (
        "outside: C6b parameter/deadline declare a consumer"
        " | category: hint | snapshot: . | responsible: owner"
        " | next: ask: What choice should govern parameter/deadline (C6b)?"
        " | affected: parameter/deadline"
    )


@pytest.mark.parametrize("flags", [["--observations"], ["--ready", "flow/launch", "--observ"]])
def test_observation_flags_are_exact_and_scoped(flags):
    with pytest.raises(SystemExit) as result:
        cli.run(["check", str(SHOP), *flags])
    assert result.value.code == 2


def test_readiness_can_explicitly_request_execution(monkeypatch, capsys):
    """Given readiness and explicit run, execute once and include its verification findings."""
    snapshot = load(SHOP)
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    calls = []

    def requested(base, selection):
        calls.append(selection)
        return replace(base, requested_contracts=(("decision/hold-policy", 0),))

    monkeypatch.setattr(cli, "requested_execution", requested)
    assert cli.run(["check", ".", "--ready", "flow/launch", "--run", "decision/hold-policy#verify/0"]) == 1
    assert calls == ["decision/hold-policy#verify/0"]
    assert "selected verification: blocked" in capsys.readouterr().out


def test_corrupt_outside_identity_prevents_explicit_execution(monkeypatch, capsys):
    """Given an unrelated identity collision, even --run cannot use a corrupt base."""
    snapshot = load(SHOP)
    snapshot.add(Record({"kind": "term", "id": "hold", "area": "shop"}))
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    monkeypatch.setattr(cli, "execute", lambda *a, **kw: pytest.fail("corrupt base executed"))
    assert cli.run(["check", ".", "--ready", "flow/launch", "--run", "decision/hold-policy#verify/0"]) == 3
    output = capsys.readouterr().out
    assert "R1" in output and "no trustworthy base" in output


def test_fresh_failed_evidence_does_not_certify_requested_success(monkeypatch, capsys):
    """Given fresh failing evidence, V1a freshness passes but selected V1b success fails."""
    snapshot = load(SHOP)
    snapshot.context = replace(snapshot.context, revision="a" * 40, trusted_runners=(TrustedRunner("expiry-boundary", "tools/expiry", 30),))
    host = "decision/hold-policy"
    # This scenario selects fixed evidence; alternative policy changes have their own freshness regressions.
    snapshot.entries[host].write("options", [])
    snapshot.entries[host].drop("proposal")
    snapshot.evidence_claims = (EvidenceClaim(host, 0, RecordedEvidence(bindings(snapshot, host, 0), "fail")),)
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    monkeypatch.setattr(cli, "execute", lambda *a, **kw: pytest.fail("readiness ran a contract"))
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 0
    output = capsys.readouterr().out
    assert "selected verification: pass" in output
    assert '"result": "fail"' in output
    assert '"code": "' + "a" * 40 + '"' in output
    snapshot.requested_contracts = ((host, 0),)
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 1
    output = capsys.readouterr().out
    assert "selected verification: blocked" in output and "V1b" in output


def generated_entries(depth, variant, defect):
    """Small schema subset: private actors/reasons, cross-area grants and a detached faulty island."""
    entries = {}

    def add(kind, identity, area, **fields):
        entries[f"{kind}/{identity}"] = {"kind": kind, "id": identity, "area": area, "says": identity, **fields}

    for area in ("west", "east"):
        add("area", area, area)
    for index in range(depth + 2):
        name = f"node-{index}"
        area = "west" if index % 2 else "east"
        add("actor", f"actor-{index}", area, nature="program")
        add("pain", f"pain-{index}", area)
        reason = [f"pain/pain-{index}"]
        add("parameter", f"limit-{index}", area, value=3, unit="days", because=reason)
        add(
            "flow",
            name,
            area,
            because=reason,
            entries=[{"id": "start", "kind": "start", "source": f"actor/actor-{index}", "to": f"flow/{name}#steps/work"}],
            steps=[
                {
                    "id": "work",
                    "who": f"actor/actor-{index}",
                    "does": "Work.",
                    "uses": [f"parameter/limit-{index}"],
                    "outcomes": [{"id": "done", "label": "Done", "to": {"complete": "Finished."}}],
                }
            ],
        )
        if index <= depth:
            grant: dict[str, Value] = {"id": "grant", "defers": [f"flow/{name}"]}
            if index < depth:
                grant["delegates"] = {"targets": [f"decision/grant-{index + 1}"]}
            choice = {} if variant == "unanswered" else {"answer": {"chose": "skip" if variant == "rejected" else "grant"}}
            add("decision", f"grant-{index}", area, because=reason, applies_to=[f"flow/{name}"], options=[grant, {"id": "skip"}], **choice)
    # Every snapshot has outside defects, even when the subject is ready. Same area never joins it.
    entries[f"flow/node-{depth + 1}"]["says"] = ""
    entries[f"parameter/limit-{depth + 1}"]["area"] = "outside-absent"
    target = entries[f"parameter/limit-{depth}"]
    if defect == "value":
        target["value"] = ""
    elif defect == "area":
        target["area"] = "absent"
    elif defect == "description":
        entries[f"flow/node-{depth}"]["says"] = ""
    return entries


def oracle_relations(owner, value, relations, areas):
    if isinstance(value, dict):
        for field, content in value.items():
            if field == "area":
                areas.add((owner, f"area/{content}"))
            elif field in {"because", "who", "source", "to", "uses", "defers", "targets", "applies_to"}:
                targets = content if isinstance(content, list) else [content]
                relations.update((owner, target.split("#")[0]) for target in targets if isinstance(target, str) and "/" in target)
                oracle_relations(owner, content, relations, areas)
            elif field not in {"options", "answer"}:
                oracle_relations(owner, content, relations, areas)
    elif isinstance(value, list):
        for item in value:
            oracle_relations(owner, item, relations, areas)


def entry_closure(entries, subject):
    """Relational fixed point over this generator's vocabulary; no production graph/link helpers."""
    relations = set()
    areas = set()

    for address, entry in entries.items():
        oracle_relations(address, entry, relations, areas)
        if entry["kind"] == "decision":
            chosen = entry.get("answer", {}).get("chose")
            for option in entry["options"]:
                if chosen is None or option["id"] == chosen:
                    oracle_relations(address, option, relations, areas)
    closure = {subject}
    while True:
        expanded = closure | {right for left, right in areas | relations if left in closure}
        expanded |= {left for left, right in relations if right in closure}
        if expanded == closure:
            return closure
        closure = expanded


def expected_identities(entries, subject):
    """Enumerate all possible faults of the generated subset, independently of plain check too."""
    closure = entry_closure(entries, subject)
    identities: set[tuple[str, str, str, tuple[tuple[str, str], ...], tuple[str, ...]]] = set()
    for address, entry in entries.items():
        if address not in closure:
            continue
        if f"area/{entry['area']}" not in entries:
            identities.add(("C1", "C1.entry-link", address, (("str", "area"),), tuple(sorted((address, f"area/{entry['area']}")))))
        if entry["kind"] == "parameter" and entry["value"] == "":
            identities.add(("C6a", "C6a.parameter-value", address, (), (address,)))
        if entry["kind"] == "flow" and not entry["says"]:
            identities.add(("C5a", "C5a.flow-description", address, (), (address,)))
    return identities


def assert_generated_readiness(entries, claim):
    expected = expected_identities(entries, "flow/node-0")
    assert {finding.identity for finding in claim.scoped} == expected
    assert claim.exit_code == int(bool(expected))


@pytest.mark.parametrize("depth", [1, 2, 4])
@pytest.mark.parametrize("variant", ["accepted", "unanswered", "rejected"])
@pytest.mark.parametrize("defect", ["none", "value", "area", "description"])
def test_generated_readiness_matches_independent_entry_oracle(tmp_path, capsys, depth, variant, defect):
    """ogy-3cqi: exact identities/status for nested grants, cross-area links and unrelated defects."""
    entries = generated_entries(depth, variant, defect)
    for address, data in entries.items():
        path = tmp_path / f"{address}.yml"
        path.parent.mkdir(exist_ok=True)
        path.write_text(any_yaml.dump(data))
    snapshot = load(tmp_path)
    claim = Readiness(snapshot, "flow/node-0", tuple(cli.check(snapshot)))
    assert_generated_readiness(entries, claim)
    assert any(f.subject == f"flow/node-{depth + 1}" for f in claim.findings)
    assert cli.run(["check", str(tmp_path), "--ready", "flow/node-0"]) == int(bool(expected_identities(entries, "flow/node-0")))
    output = capsys.readouterr().out
    actual_scope = {line.split()[1].split("#")[0] for line in output.splitlines() if line.startswith("scope:")}
    assert actual_scope == entry_closure(entries, "flow/node-0")
    assert ("ready" in output.splitlines()) == (claim.exit_code == 0)


@pytest.mark.parametrize("mutation", ["drop-edge", "no-findings"])
def test_independent_oracle_detects_broken_readiness(monkeypatch, mutation):
    """ogy-3cqi: the same assertion fails for a lost grant edge and for an empty finding result."""
    entries = generated_entries(2, "accepted", "value")
    snapshot = Snapshot()
    for data in entries.values():
        snapshot.add(Record(data))
    claim = Readiness(snapshot, "flow/node-0", tuple(cli.check(snapshot)))
    assert_generated_readiness(entries, claim)
    if mutation == "drop-edge":
        # Only remove the grant-1 -> grant-2 edge; the independent expectation retains it.
        broken_entries = deepcopy(entries)
        broken_entries["decision/grant-1"]["options"][0].pop("delegates")
        broken = Snapshot()
        for data in broken_entries.values():
            broken.add(Record(data))
        monkeypatch.setattr(readiness, "dependency_paths", lambda base, subject: dependency_paths(broken, subject))
    else:
        claim = replace(claim, findings=())
    with pytest.raises(AssertionError):
        assert_generated_readiness(entries, claim)
