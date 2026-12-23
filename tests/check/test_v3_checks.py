"""Reason, parameter, data supply and readiness explanation scenarios."""

from dataclasses import replace
from itertools import pairwise, permutations
from pathlib import Path

import any_yaml
import pytest
from tests.v3_records import copy_frozen_fixture, load_fixture, write_answer

from ogy.adapters.cli import run
from ogy.check.checks import check
from ogy.check.data import check_data, check_supply
from ogy.check.graph import dependency_graph, dependency_paths
from ogy.check.reasons import grounded
from ogy.entries import reference_walk
from ogy.entries.records import record_data
from ogy.storage.snapshot import Snapshot, load
lazy from ogy.entries.model import Record, Value


@pytest.mark.parametrize("seed", [False, True])
def test_fact_cycles_need_external_supply_under_every_entry_order(seed):
    """ogy-lhq1: Cycles cannot supply themselves, and derivations require every input."""
    entries = {
        "actor/provider": Record({"kind": "actor", "id": "provider"}),
        "term/a": Record({"kind": "term", "id": "a", "facts": {"value": {"reads": ["term/b#facts/value"]}}}),
        "term/b": Record({"kind": "term", "id": "b", "facts": {"value": {"reads": ["term/a#facts/value"]}}}),
        "term/c": Record(
            {
                "kind": "term",
                "id": "c",
                "facts": {"value": {"reads": ["term/a#facts/value", "term/c#facts/outside"]}, "outside": {"source": "actor/provider"}},
            }
        ),
    }
    if seed:
        entries["term/a"].mapping("facts")["value"].write("reads", [])
        entries["term/a"].mapping("facts")["value"].write("source", "actor/provider")
    for order in permutations(entries):
        snapshot = Snapshot(entries={address: entries[address] for address in order})
        findings = check_supply(snapshot)
        assert {finding.subject for finding in findings} == (set() if seed else {"term/a#facts/value", "term/b#facts/value"})


@pytest.mark.parametrize("seed", [False, True])
def test_reason_cycles_need_external_grounding_under_every_entry_order(seed):
    """ogy-lhq1: Only a real path to pain grounds a circular chain of reasons."""
    entries = {
        "decision/a": Record({"kind": "decision", "id": "a", "because": ["decision/b", *(["pain/root"] if seed else [])]}),
        "decision/b": Record({"kind": "decision", "id": "b", "because": ["decision/a"]}),
        "flow/work": Record({"kind": "flow", "id": "work", "because": ["decision/a"]}),
        "pain/root": Record({"kind": "pain", "id": "root"}),
    }
    for order in permutations(entries):
        snapshot = Snapshot(entries={address: entries[address] for address in order})
        assert grounded(snapshot) == (set(entries) if seed else {"pain/root"})


@pytest.mark.parametrize("writer", [False, True])
@pytest.mark.parametrize("fields", [("after",), ("reads",), ("writes",), ("after", "reads", "writes")])
def test_data_roles_survive_reference_path_formatting(v3_root, monkeypatch, writer, fields):
    """ogy-nsps: Formatting cannot hide timers, consumers or writers."""
    fixture(v3_root, **{"parameter/hold": {"value": 0}})
    snapshot = load(v3_root)
    snapshot.entries["term/item"].mapping("facts")["contact"].drop("source")
    step = snapshot.entries["flow/launch"].records("steps")[0]
    outcome = step.records("outcomes")[0]
    outcome.write("after", "parameter/hold")
    if writer:
        outcome.write("writes", ["term/item#facts/contact"])
    expected = {(finding.check, finding.subject) for finding in check_data(snapshot)}
    assert ("C6a", "parameter/hold") in expected
    assert (("C6c", "term/item#facts/contact") in expected) != writer
    original = reference_walk.field_links

    def formatted(*args, **kwargs):
        for link in original(*args, **kwargs):
            yield replace(link, field_path="opaque::slot(number)") if any(key in link.occurrence for key in fields) else link

    monkeypatch.setattr(reference_walk, "field_links", formatted)
    assert {(finding.check, finding.subject) for finding in check_data(snapshot)} == expected


def fixture(root, **changes):
    entries: dict[str, dict[str, Value]] = {
        "area/shop": {"says": "Shop."},
        "pain/delay": {"says": "Work is delayed."},
        "actor/service": {"says": "Service.", "nature": "program"},
        "decision/policy": {"says": "Which policy?", "because": ["pain/delay"], "options": [{"id": "yes"}, {"id": "no"}]},
        "parameter/hold": {"says": "Hold.", "because": ["decision/policy"], "value": 3, "unit": "days"},
        "term/item": {"says": "Item.", "facts": {"contact": {"says": "Contact.", "source": "actor/service"}}},
        "flow/launch": {
            "says": "Work.",
            "because": ["decision/policy"],
            "entries": [{"id": "request", "kind": "start", "source": "actor/service"}],
            "steps": [
                {
                    "id": "work",
                    "who": "actor/service",
                    "does": "Use contact.",
                    "reads": ["term/item#facts/contact"],
                    "uses": ["parameter/hold"],
                    "outcomes": [{"id": "done", "label": "Done", "to": {"complete": "Delivered."}}],
                }
            ],
        },
    }
    for address, patch in changes.items():
        entries[address].update(patch)
        entries[address] = {key: value for key, value in entries[address].items() if value is not None}
    for address, data in entries.items():
        kind, identity = address.split("/")
        path = root / f"{address}.yml"
        path.parent.mkdir(exist_ok=True)
        any_yaml.replace(path, {"id": identity, "kind": kind, "area": "shop", **data})


def test_unknown_movement_does_not_supply_an_onward_state_action(v3_root):
    """ogy-oh0h: An unresolved move remains incomplete and creates no onward state edge."""
    fixture(v3_root)
    term = v3_root / "term/item.yml"
    any_yaml.replace(
        term,
        {
            "id": "item",
            "kind": "term",
            "area": "shop",
            "states": {"new": {"says": "New.", "initial": True}},
        },
    )
    flow = load(v3_root).entries["flow/launch"]
    flow.records("steps")[0].records("outcomes")[0].write("moves", [{"from": ["unknown", "term/item#states/new"], "to": "unknown"}])
    any_yaml.replace((v3_root / "flow/launch.yml"), record_data(flow))
    findings = check(load(v3_root))
    assert any(f.variant.value == "C5g.move-states" for f in findings)
    assert any(f.subject == "term/item#states/new" and "onward action" in f.text for f in findings)


@pytest.mark.parametrize("reason", [None, "unknown", [], ["unknown"]])
@pytest.mark.parametrize("kind", ["flow/launch", "decision/policy", "parameter/hold"])
def test_missing_reason_and_grounding(v3_root, kind, reason):
    fixture(v3_root, **{kind: {"because": reason}})
    findings = check(load(v3_root))
    assert {f.check for f in findings if f.subject == kind} >= ({"C4a"} if reason is None else {"C4a", "C4b"})


def test_grounded_fixture_is_clean(v3_root, capsys):
    fixture(v3_root)
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 0
    assert capsys.readouterr().out.endswith("ready\n")


@pytest.mark.parametrize("rooted", [False, True])
def test_reason_cycle_needs_an_outside_root(v3_root, rooted):
    fixture(
        v3_root,
        **{
            "decision/policy": {"because": ["decision/policy", *(["pain/delay"] if rooted else [])]},
        },
    )
    findings = check(load(v3_root))
    assert any(f.check == "C4b" and f.subject == "decision/policy" for f in findings) != rooted


@pytest.mark.parametrize("settled", [False, True])
def test_only_answered_constitution_decisions_are_roots(v3_root, settled):
    fixture(v3_root)
    area = v3_root / "area/constitution.yml"
    any_yaml.replace(area, {"id": "constitution", "kind": "area", "area": "constitution", "says": "Foundations."})
    data = record_data(load(v3_root).entries["decision/policy"])
    data.update(area="constitution", options=[{"id": "keep", "label": "Keep it."}])
    data.pop("because")
    any_yaml.replace((v3_root / "decision/policy.yml"), data)
    if settled:
        write_answer(v3_root, "decision/policy", "keep")
    findings = check(load(v3_root))
    assert any(f.check == "C4b" and f.subject == "flow/launch" for f in findings) != settled


@pytest.mark.parametrize("grounded", [False, True])
@pytest.mark.parametrize("data_kind", ["facts", "states"])
def test_modeled_data_needs_own_or_consuming_reason(v3_root, grounded, data_kind):
    fixture(
        v3_root,
        **{
            "term/item": {"facts": {}, data_kind: {"contact": {"says": "Contact."}}, "because": ["pain/delay"] if grounded else "unknown"},
            "flow/launch": {"steps": []},
        },
    )
    assert any(f.check == "C4c" for f in check(load(v3_root))) != grounded


def test_plain_definition_owes_no_reason(v3_root):
    fixture(v3_root, **{"term/item": {"facts": {}}})
    assert not any(f.check == "C4c" for f in check(load(v3_root)))


@pytest.mark.parametrize(
    ("value", "unit", "broken"),
    [
        (None, "days", True),
        ("unknown", "days", True),
        (3, "unknown", True),
        (3, "", True),
        (3, "one of", True),
        ([], "one of", True),
        (["unknown"], "one of", True),
        (["a", "b"], "one of", False),
        (False, "enabled", False),
        (0, "days", False),
        ("0.01", "EUR", False),
    ],
)
def test_exact_parameter_value_and_unit(v3_root, value, unit, broken):
    fixture(v3_root, **{"parameter/hold": {"value": value, "unit": unit}})
    assert any(f.check == "C6a" for f in check(load(v3_root))) == broken


@pytest.mark.parametrize("consumed", [False, True])
def test_unused_parameter_is_only_a_hint(v3_root, consumed):
    fixture(v3_root)
    flow = load(v3_root).entries["flow/launch"]
    flow.records("steps")[0].write("uses", ["parameter/hold"] if consumed else [])
    any_yaml.replace((v3_root / "flow/launch.yml"), record_data(flow))
    hints = [f for f in check(load(v3_root)) if f.check == "C6b"]
    assert bool(hints) != consumed
    assert all(f.hint for f in hints)


@pytest.mark.parametrize("supply", ["missing", "unknown", "provider", "step", "outcome", "derivation", "cycle"])
def test_consumed_fact_supply(v3_root, supply):
    fixture(v3_root)
    snapshot = load(v3_root)
    term = snapshot.entries["term/item"]
    fact = term.mapping("facts")["contact"]
    fact.drop("source")
    step = snapshot.entries["flow/launch"].records("steps")[0]
    if supply in {"provider", "unknown"}:
        fact.write("source", "actor/service" if supply == "provider" else "unknown")
    elif supply == "step":
        step.write("writes", ["term/item#facts/contact"])
    elif supply == "outcome":
        step.records("outcomes")[0].write("writes", ["term/item#facts/contact"])
    elif supply in {"derivation", "cycle"}:
        fact.write("reads", ["term/item#facts/base"])
        term.child("facts").write(
            "base", {"says": "Base.", **({"source": "actor/service"} if supply == "derivation" else {"reads": ["term/item#facts/contact"]})}
        )
    for address in ("term/item", "flow/launch"):
        any_yaml.replace((v3_root / f"{address}.yml"), record_data(snapshot.entries[address]))
    assert any(f.check == "C6c" for f in check(load(v3_root))) == (supply in {"missing", "unknown", "cycle"})


@pytest.mark.parametrize("cycle_size", [1, 2])
@pytest.mark.parametrize("writer", [False, True])
def test_fact_derivation_cycle_needs_independent_supply(v3_root, capsys, cycle_size, writer):
    fixture(v3_root)
    snapshot = load(v3_root)
    term = snapshot.entries["term/item"]
    names = ["contact", "base"][:cycle_size]
    term.write(
        "facts",
        {
            name: {"says": f"{name.title()}.", "source": "actor/service", "reads": [f"term/item#facts/{names[(index + 1) % cycle_size]}"]}
            for index, name in enumerate(names)
        },
    )
    if writer:
        snapshot.entries["flow/launch"].records("steps")[0].write("writes", [f"term/item#facts/{names[-1]}"])
    for address in ("term/item", "flow/launch"):
        any_yaml.replace((v3_root / f"{address}.yml"), record_data(snapshot.entries[address]))
    findings = check(load(v3_root))
    assert {f.subject for f in findings if f.check == "C6c"} == (set() if writer else {f"term/item#facts/{name}" for name in names})
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == int(not writer)
    assert capsys.readouterr().out.endswith("ready\n") == writer


def test_readiness_explains_reason_dependency_exactly(v3_root, capsys):
    fixture(v3_root, **{"parameter/hold": {"value": "unknown"}})
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    output = capsys.readouterr().out
    assert "\n".join(line for line in output.splitlines() if line.startswith("# snapshot:") or " | category: " in line) + "\n" == (
        "# snapshot: . | format: ogy-v3\n"
        "C6a parameter/hold supply an exact value and unit"
        " | category: structure | snapshot: . | responsible: owner | next: ask: What exact value and unit should parameter/hold use?"
        " | via: flow/launch -> flow/launch#steps/work -> parameter/hold\n"
    )


def test_call_findings_are_grouped_and_explain_eventual_result(capsys, v3_fixtures):
    directory = v3_fixtures / "delegate-missing" / "entries"
    assert run(["check", str(directory), "--ready", "flow/launch"]) == 1
    output = capsys.readouterr().out
    assert "\n".join(line for line in output.splitlines() if line.startswith("# snapshot:") or " | category: " in line) + "\n" == (
        "# snapshot: . | format: ogy-v3\n"
        "C5d flow/launch#steps/spawn declare handling action and continuation for failure"
        " | category: structure | snapshot: . | responsible: owner"
        " | next: ask: What choice should govern flow/launch#steps/spawn (handling/failure)?"
        " | obligation: handling | via: flow/launch -> flow/launch#steps/spawn\n"
        "C5d flow/launch#steps/spawn declare handling action and continuation for flow/worker#outcomes/work/report"
        " | category: structure | snapshot: . | responsible: owner"
        " | next: ask: What choice should govern flow/launch#steps/spawn (handling/flow/worker#outcomes/work/report)?"
        " | obligation: handling | via: flow/launch -> flow/launch#steps/spawn -> flow/worker#outcomes/work/report\n"
        "C5d flow/launch#steps/spawn declare handling action and continuation for silence"
        " | category: structure | snapshot: . | responsible: owner"
        " | next: ask: What choice should govern flow/launch#steps/spawn (handling/silence)?"
        " | obligation: handling | via: flow/launch -> flow/launch#steps/spawn\n"
        "C5f flow/launch#steps/spawn supply a known silence duration; execution timeout does not time caller silence"
        " | category: structure | snapshot: . | responsible: owner"
        " | next: ask: What choice should govern flow/launch#steps/spawn (timing/silence)?"
        " | obligation: timing | via: flow/launch -> flow/launch#steps/spawn\n"
        "outside: C6b parameter/deadline declare a consumer"
        " | category: hint | snapshot: . | responsible: owner"
        " | next: ask: What choice should govern parameter/deadline (C6b)?"
        " | affected: parameter/deadline\n"
    )


@pytest.mark.parametrize(
    ("patch", "expected"),
    [
        ({"because": "unknown"}, {"C4a", "C4b"}),
        ({"value": "unknown"}, {"C6a"}),
    ],
)
def test_new_checks_apply_to_option_snapshots_and_readiness(v3_root, capsys, patch, expected):
    fixture(v3_root, **{"decision/policy": {"options": [{"id": "change", "sets": {"parameter/hold": patch}}]}})
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(v3_root), *claim]) == int(bool(claim))
        lines = [line for line in capsys.readouterr().out.splitlines() if " | category: " in line and " | category: hint |" not in line]
        assert {line.split()[0] for line in lines} == expected
        assert all("decision/policy#options/change/parameter/hold" in line for line in lines)


def test_unused_parameter_hint_does_not_block_readiness(v3_root, capsys):
    fixture(v3_root)
    flow = load(v3_root).entries["flow/launch"]
    flow.records("steps")[0].drop("uses")
    any_yaml.replace((v3_root / "flow/launch.yml"), record_data(flow))
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 0
    lines = [line for line in capsys.readouterr().out.splitlines() if " | category: " in line or line == "ready"]
    assert lines[-1] == "ready"
    assert lines[0].startswith("C6b parameter/hold declare a consumer | category: hint | snapshot: . | responsible: owner")
    assert " | via: " in lines[0]


def test_unanswered_unknown_option_is_not_constitutional_assent(v3_root):
    """ogy-uirf: Given an unknown option without an answer, no dependent is grounded."""
    fixture(v3_root, **{"decision/policy": {"area": "constitution", "because": None, "options": [{"id": "unknown"}]}})
    findings = check(load(v3_root))
    assert any(f.check == "C4b" and f.subject == "flow/launch" for f in findings)


@pytest.mark.parametrize("kind", ["actor/service", "area/shop", "term/item"])
def test_optional_reason_chains_also_need_grounding(v3_root, kind):
    """ogy-uirf: Every schema reason participates in C4b, even if optional."""
    fixture(v3_root, **{kind: {"because": ["decision/policy"]}, "decision/policy": {"because": []}})
    assert any(f.check == "C4b" and f.subject == kind for f in check(load(v3_root)))


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")])
def test_parameter_value_must_be_finite(v3_root, value):
    """ogy-uirf: A nonfinite deadline is not an exact parameter."""
    fixture(v3_root, **{"parameter/hold": {"value": value}})
    assert any(f.check == "C6a" and f.subject == "parameter/hold" for f in check(load(v3_root)))


@pytest.mark.parametrize("value,unit", [(3, " \t"), (float("nan"), "days"), (float("inf"), "days"), (0, "days"), (-1, "days"), (3, "EUR")])
def test_timer_requires_positive_finite_duration_in_time_units(v3_root, value, unit):
    """ogy-uirf: Given an invalid duration, a timer cannot establish readiness."""
    fixture(v3_root, **{"parameter/hold": {"value": value, "unit": unit}})
    flow = load(v3_root).entries["flow/launch"]
    flow.records("steps")[0].records("outcomes")[0].write("after", "parameter/hold")
    any_yaml.replace((v3_root / "flow/launch.yml"), record_data(flow))
    assert any(f.check == "C5f" for f in check(load(v3_root)))
    assert any(f.check == "C6a" for f in check(load(v3_root)))


@pytest.mark.parametrize("answered", [False, True])
def test_answered_delegation_condition_consumes_facts_and_parameters(v3_root, capsys, answered):
    """ogy-uirf: A chosen grant condition reads an unsupplied fact and uses its parameter."""
    fixture(v3_root)
    snapshot = load(v3_root)
    snapshot.entries["term/item"].write("because", ["pain/delay"])
    snapshot.entries["term/item"].mapping("facts")["contact"].drop("source")
    step = snapshot.entries["flow/launch"].records("steps")[0]
    step.drop("reads")
    step.drop("uses")
    snapshot.entries["decision/policy"].write(
        "options",
        [
            {
                "id": "grant",
                "delegates": {"targets": ["area/shop"], "when": {"reads": ["term/item#facts/contact"], "uses": ["parameter/hold"]}},
            }
        ],
    )
    for address in ("term/item", "flow/launch", "decision/policy"):
        any_yaml.replace((v3_root / f"{address}.yml"), record_data(snapshot.entries[address]))
    if answered:
        write_answer(v3_root, "decision/policy", "grant")
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == int(answered)
    output = capsys.readouterr().out
    assert ("C6c term/item#facts/contact" in output) == answered
    assert ("C6b parameter/hold" in output) != answered


def test_sibling_fact_explanations_do_not_invent_edges(v3_root, capsys):
    """ogy-uirf: Reading siblings does not make one depend on the other."""
    fixture(v3_root, **{"term/item": {"facts": {"a": {"says": "A."}, "b": {"says": "B."}}}})
    flow = load(v3_root).entries["flow/launch"]
    flow.records("steps")[0].write("reads", ["term/item#facts/a", "term/item#facts/b"])
    any_yaml.replace((v3_root / "flow/launch.yml"), record_data(flow))
    paths = dependency_paths(load(v3_root), "flow/launch")
    assert all((left, right) != ("term/item#facts/a", "term/item#facts/b") for path in paths.values() for left, right in pairwise(path))
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    output = capsys.readouterr().out
    assert "term/item#facts/a -> term/item#facts/b" not in output
    assert output.count("C6c term/item#facts/") == 2


@pytest.mark.parametrize(
    "directory",
    [
        *sorted(path for path in (Path(__file__).parents[1] / "fixtures/v3").iterdir() if (path / "entries/flow").is_dir()),
        *sorted((Path(__file__).parents[1] / "fixtures/v3/gap-decisions").glob("*.yml")),
        Path("evals/T1-capture/sol/entries"),
    ],
    ids=lambda path: path.name,
)
def test_every_displayed_chain_edge_exists_in_closure_graph(directory, v3_root, capsys):
    """ogy-uirf: Every fixture's displayed readiness chain follows actual closure edges."""
    destination = v3_root.parent / "fixture"
    directory = copy_frozen_fixture(directory, destination, reviewed=False, dirs_exist_ok=directory.is_file())
    snapshot = load(directory)
    assert not snapshot.errors
    edges = dependency_graph(snapshot)
    for flow in snapshot.flows():
        run(["check", str(directory), "--ready", flow.address])
        for line in capsys.readouterr().out.splitlines():
            if " | via: " not in line:
                continue
            chain = line.split(" | via: ")[1].split(" -> ")
            assert chain[0] == flow.address
            assert all(right in edges.get(left, set()) for left, right in pairwise(chain)), line


def test_frozen_t1_reason_and_data_findings_are_unchanged():
    """ogy-uirf: T1 keeps its fourteen spawn findings and the same 32 C4/C6 findings."""
    findings = check(load_fixture(Path("evals/T1-capture/sol/entries")))
    decisions = {
        f"decision/{identity}"
        for identity in (
            "resume-eligibility",
            "live-access",
            "refresh-policy",
            "result-responsibility",
            "result-timing",
            "late-and-concurrent-results",
        )
    }
    parameters = {
        f"parameter/{identity}"
        for identity in ("worker-timeout", "activity-cap", "web-idle", "page-poll", "web-start-wait", "follow-up-deadline")
    }
    expected = {
        "C4a": decisions | parameters | {"flow/launch", "flow/inspect"},
        "C4b": decisions | parameters | {"parameter/web-port", "flow/launch", "flow/inspect", "flow/resume", "flow/refresh"},
        "C6a": {"parameter/follow-up-deadline"},
    }
    assert {(f.check, f.subject) for f in findings if f.check.startswith(("C4", "C6"))} == {
        (check_id, subject) for check_id, subjects in expected.items() for subject in subjects
    }
    assert len(findings) == 51
