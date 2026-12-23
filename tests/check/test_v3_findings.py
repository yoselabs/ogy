"""Structured claim findings preserve the existing checker and readiness evidence."""

import ast
import re
from collections import defaultdict
from dataclasses import replace
from itertools import pairwise
from pathlib import Path
from shutil import copytree
from typing import cast
lazy from collections.abc import Callable

import any_yaml
import pytest
from tests.v3_records import load_fixture, write_answer

from ogy.adapters.cli import run
from ogy.check.checks import check, plain_check
from ogy.check.graph import dependency_graph, dependency_paths
from ogy.check.readiness import explanation
from ogy.effective.assignments import effective_answers, projection_sources, supersession_cycles
from ogy.effective.candidates import OptionProjection, option_snapshot
from ogy.effective.links import Finding, check_links, walk
from ogy.entries.model import EffectiveAnswer, Record
from ogy.entries.records import record_data
from ogy.entries.rules import POLICIES, DiagnosticPolicy, Rule
from ogy.storage.snapshot import Context, Snapshot, load
from ogy.write.transactions import preview_batch

SOL = Path("evals/T1-capture/sol/entries")


def test_hint_registry_governs_every_built_variant():
    """Every remaining hint variant is nonblocking without an emit-site severity argument."""
    families = {"C1c", "C4d", "C6b", "C7a", "C7b", "C7c", "C8a", "C8b", "C11a", "C12a", "C12b"}
    for rule in Rule:
        finding = Finding(rule, "flow/launch", "Arbitrary text.", snapshot=Context())
        assert finding.hint == (rule.check in families)
        assert rule.blocking != finding.hint


def test_diagnostic_requires_context_at_construction():
    """ogy-a0md: Given an emitter without a snapshot, construction fails immediately."""
    construct = cast("Callable[..., Finding]", Finding)
    with pytest.raises(TypeError, match="snapshot"):
        construct(Rule.FLOW_START, "flow/work", "Missing start.")
    with pytest.raises(TypeError, match="context"):
        construct(Rule.FLOW_START, "flow/work", "Missing start.", snapshot=None)


def test_unregistered_policy_fails_at_construction(monkeypatch):
    """ogy-a0md: A known rule with missing routing cannot become a diagnostic."""
    monkeypatch.delitem(POLICIES, "C5a")
    with pytest.raises(KeyError, match="C5a"):
        Finding(Rule.FLOW_START, "flow/work", "Missing start.", snapshot=Context())


def test_diagnostic_registry_covers_every_used_code():
    """ogy-a0md: Any v3 rule reference or diagnostic code literal must be registered."""
    for path in sorted(Path("src/ogy").rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "Rule":
                assert node.attr in Rule.__members__, (path, node.lineno, node.attr)
                assert Rule[node.attr].check in POLICIES
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and re.fullmatch(r"[A-Z]\d+[a-z]?(?:\.[\w-]+)?", node.value):
                code, _, variant = node.value.partition(".")
                assert code in POLICIES, (path, node.lineno, code)
                if variant:
                    assert node.value in Rule, (path, node.lineno, node.value)


@pytest.mark.parametrize("missing", ["category", "party", "action"])
def test_registry_policy_requires_every_field(missing):
    """ogy-a0md: Missing metadata is rejected while registering its policy."""
    fields = {"category": "structure", "party": "agent", "action": "Repair it."}
    del fields[missing]
    construct = cast("Callable[..., DiagnosticPolicy]", DiagnosticPolicy)
    with pytest.raises(TypeError, match=missing):
        construct(**fields)


@pytest.mark.parametrize("rule", list(Rule))
@pytest.mark.parametrize("revision", [".", "a" * 40, None])
def test_every_registered_diagnostic_renders_complete_context(rule, revision):
    """ogy-a0md: Even failed resolution renders category, repair party, action and revision."""
    context = Context(revision=revision, requested_revision="requested")
    finding = Finding(rule, "decision/policy", "Failure.", snapshot=context)
    rendered = finding.line() + finding.details()
    assert f" | category: {finding.category}" in rendered
    assert f" | snapshot: {revision or 'none'}" in rendered
    assert f" | responsible: {finding.responsible_party}" in rendered
    assert f" | next: {finding.next_action}" in rendered
    assert finding.next_action
    assert " | requested revision: requested" in rendered


def test_recursion_failure_renders_bound_context():
    """ogy-a0md: Given an exhausted projection branch, its refusal keeps the input revision."""
    snapshot = Snapshot(context=Context(revision="b" * 40))
    option = Record({"id": "add", "sets": {"area/shop": {"area": "shop"}}})
    snapshot.add(Record({"kind": "decision", "id": "policy", "options": [record_data(option)]}))
    path = tuple(OptionProjection(f"decision/ancestor{index}", option) for index in range(32))
    (finding,) = check_links(snapshot, lambda current: [], path, projection_options=projection_sources)
    assert finding.variant == Rule.OPTION_DEPTH
    assert " | category: integrity | snapshot: " + "b" * 40 + " | responsible: agent | next: " in finding.details()


@pytest.mark.parametrize("ready", [False, True])
def test_reviewed_outcome_keeps_option_path(v3_root, capsys, ready):
    """ogy-nmch: An unchosen option adding the same reviewed outcome still blocks readiness."""
    reviewed = {"id": "work", "outcomes": [{"id": "done", "reads": ["term/missing#facts/value"]}]}
    option = {"id": "a", "accepts": [{"call": "unknown", "reviewed": reviewed, "obligations": []}]}
    entries = [
        {"kind": "area", "id": "shop", "area": "shop"},
        {"kind": "pain", "id": "need", "area": "shop"},
        {"kind": "pain", "id": "other", "area": "shop"},
        {"kind": "decision", "id": "d", "area": "shop", "because": ["pain/other"], "options": [option]},
        {
            "kind": "flow",
            "id": "work",
            "area": "shop",
            "says": "Work.",
            "because": ["pain/need"],
            "entries": [{"id": "start", "kind": "start", "source": "actor/agent"}],
            "steps": [
                {
                    "id": "work",
                    "who": "actor/agent",
                    "does": "Work.",
                    "outcomes": [{"id": "done", "label": "Done.", "to": {"complete": "Done."}}],
                }
            ],
        },
        {"kind": "actor", "id": "agent", "area": "shop", "nature": "ai"},
        {
            "kind": "decision",
            "id": "policy",
            "area": "shop",
            "applies_to": ["flow/work"],
            "because": ["pain/need"],
            "options": [{"id": "keep"}, {"id": "add", "sets": {"decision/d": {"options": [option, {**option, "id": "b"}]}}}],
        },
    ]
    for entry in entries:
        path = v3_root / f"{entry['kind']}/{entry['id']}.yml"
        path.parent.mkdir(exist_ok=True)
        any_yaml.replace(path, entry)
    write_answer(v3_root, "decision/policy", "keep")
    assert run(["check", str(v3_root), *(["--ready", "flow/work"] if ready else [])]) == int(ready)
    output = capsys.readouterr().out
    assert "decision/policy#options/add/decision/d" in output
    findings = check(load(v3_root))
    added = next(
        f for f in findings if f.variant == Rule.OPTION_LINK and "#options/add/" in f.subject and f.field_path.endswith("reads[0]")
    )
    assert added.occurrence == ("options", "b", "accepts", 0, "reviewed", "outcomes", "done", "reads", 0)


@pytest.mark.parametrize("projected", [False, True])
def test_duplicate_selected_options_report_integrity(v3_root, capsys, projected):
    """ogy-nmch: Loaded and option-produced duplicate chosen ids report R1 without crashing."""
    target = {"kind": "decision", "id": "target", "area": "shop", "options": [{"id": "x"}, {"id": "x"}]}
    entry = (
        {"kind": "decision", "id": "policy", "area": "shop", "options": [{"id": "add", "sets": {"decision/target": target}}]}
        if projected
        else target
    )
    (v3_root / "decision").mkdir()
    any_yaml.replace((v3_root / f"decision/{entry['id']}.yml"), entry)
    assert run(["check", str(v3_root)]) == 3
    assert "duplicate local id x" in capsys.readouterr().err


@pytest.mark.parametrize("variant", ["C1", "C1.option-link", None])
def test_finding_alias_rejects_unregistered_variant(variant):
    """ogy-nmch: Constructor validation also governs aliases and dataclass replacement."""
    constructor = Finding
    with pytest.raises(TypeError, match="registered rule variant"):
        constructor(variant, "decision/d", "Invalid.", snapshot=Context())
    with pytest.raises(TypeError, match="registered rule variant"):
        replace(constructor(Rule.OPTION_LINK, "decision/d", "Valid.", snapshot=Context()), variant=variant)


def test_reference_occurrences_preserve_nested_patch_and_mapping_keys():
    """ogy-nmch: Entry-root paths retain every option, patch, mapping and list component."""
    entry = Record(
        {
            "options": [
                {
                    "id": "a",
                    "sets": {
                        "decision/child": {
                            "options": [{"id": "b", "sets": {"term/item": {"facts": {"value": {"reads": ["term/missing#facts/value"]}}}}}]
                        }
                    },
                }
            ]
        }
    )
    links = [link for _, link in walk(entry, "decision", "decision/root", "decision/root")]
    reference = next(link for link in links if link.target == "term/missing#facts/value")
    assert reference.occurrence == (
        "options",
        "a",
        "sets",
        "decision/child",
        "options",
        "b",
        "sets",
        "term/item",
        "facts",
        "value",
        "reads",
        0,
    )
    assert {link.occurrence for link in links if link.patch_target} == {
        ("options", "a", "sets", "decision/child"),
        ("options", "a", "sets", "decision/child", "options", "b", "sets", "term/item"),
    }


def test_missing_description_survives_existing_missing_start():
    """ogy-nmch: Given a startless flow, removing its description adds an option failure."""
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "flow", "id": "work", "area": "shop", "says": "Work."}))
    snapshot.add(
        Record({"kind": "decision", "id": "policy", "area": "shop", "options": [{"id": "strip", "sets": {"flow/work": {"says": None}}}]})
    )
    projected = [f for f in check(snapshot) if "#options/strip/flow/work" in f.subject and f.check == "C5a"]
    assert len(projected) == 1
    assert projected[0].text == "describe the flow result"


def test_missing_guards_have_distinct_occurrences():
    """ogy-nmch: Given two unexplained guards, both survive deduplication and option differences."""
    snapshot = Snapshot()
    step = Record(
        {
            "id": "choose",
            "mode": "choice",
            "outcomes": [{"id": name, "label": name, "when": {"text": ""}, "to": {"complete": name}} for name in ("first", "second")],
        }
    )
    snapshot.add(Record({"kind": "flow", "id": "work", "area": "shop", "steps": [record_data(step)]}))
    step = snapshot.entries["flow/work"].records("steps")[0]
    guards = [f for f in check(snapshot) if f.check == "C5b" and "guard" in f.text]
    assert len(guards) == len({f.identity for f in guards}) == 2
    assert all(f.occurrence for f in guards)
    step.records("outcomes")[1].child("when").write("text", "Known.")
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "policy",
                "area": "shop",
                "options": [
                    {
                        "id": "strip",
                        "sets": {
                            "flow/work": {
                                "steps": [
                                    {
                                        **record_data(step),
                                        "outcomes": [
                                            {**record_data(outcome), "when": {"text": ""}} for outcome in step.records("outcomes")
                                        ],
                                    }
                                ]
                            }
                        },
                    }
                ],
            }
        )
    )
    assert len([f for f in check(snapshot) if "#options/strip/" in f.subject and "guard" in f.text]) == 1


@pytest.mark.parametrize("projected", ["loaded", "option", "replacement", "preview"])
@pytest.mark.parametrize("reverse", [False, True])
def test_duplicate_answer_ids_fail_before_indexing(projected, reverse, monkeypatch, capsys):
    """ogy-5deg: Either duplicate order fails before indexing, including inactive answers."""
    snapshot = Snapshot(
        answers=(
            EffectiveAnswer("same", "decision/first", Record({})),
            EffectiveAnswer("same", "decision/second", Record({}), effective=False),
        )
    )
    if reverse:
        snapshot = replace(snapshot, answers=tuple(reversed(snapshot.answers or ())))
    if projected == "option":
        snapshot = option_snapshot(snapshot, Record({"sets": {"area/shop": {"area": "shop"}}}))
    elif projected == "replacement":
        snapshot = replace(snapshot)
    elif projected == "preview":
        preview = preview_batch(snapshot, [])
        assert preview.snapshot is None
        assert any(f.variant == Rule.DUPLICATE_ANSWER for f in preview.findings)
    findings = check(snapshot)
    assert any(f.check == "R1" and "duplicate answer id same" in f.text for f in findings)
    duplicate = next(f for f in findings if f.variant == Rule.DUPLICATE_ANSWER)
    assert duplicate.category == "integrity" and duplicate.responsible_party == "agent"
    assert duplicate.next_action and duplicate.snapshot == snapshot.context
    assert check(replace(snapshot, answers=tuple(reversed(snapshot.answers or ())))) == findings
    with pytest.raises(ValueError, match="duplicate answer id same"):
        effective_answers(snapshot)
    assert snapshot.answers is not None
    with pytest.raises(ValueError, match="duplicate answer id same"):
        supersession_cycles(snapshot.answers)
    monkeypatch.setattr("ogy.adapters.verb_run.load", lambda *args, **kwargs: snapshot)
    assert run(["check", ".", "--ready", "flow/work"]) == 3
    assert "duplicate answer id same" in capsys.readouterr().err


def test_rewording_creates_no_delta_or_duplicate():
    """ogy-nmch: Given the same rule occurrence, changed wording and snapshot add no finding."""
    finding = Finding(Rule.FLOW_START, "flow/work", "First wording.", snapshot=Context())
    reworded = replace(finding, text="Second wording.", snapshot=Context(revision="a" * 40))
    assert len({finding, reworded}) == 1
    snapshot = Snapshot()
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "policy",
                "area": "shop",
                "options": [{"id": "wording", "sets": {"flow/work": {"area": "shop", "says": "Changed."}}}],
            }
        )
    )

    def checker(current):
        return [reworded if "flow/work" in current.entries else finding]

    assert not check_links(snapshot, checker, projection_options=projection_sources)


def test_emit_sites_use_registered_variants_without_ambiguous_reuse():
    """ogy-nmch: Every emitting rule is registered; shared sites need distinct explicit occurrences."""
    sites = defaultdict(list)
    for path in sorted(Path("src/ogy").rglob("*.py")):
        tree = ast.parse(path.read_text())
        for function in (node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)):
            bindings = {
                node.targets[0].id: node.value
                for node in ast.walk(function)
                if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
            }
            for call in ast.walk(function):
                if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != "Finding":
                    continue
                variant = call.args[0]
                variants = [variant]
                if isinstance(variant, ast.Name):
                    if variant.id in bindings:
                        selection = bindings[variant.id]
                        assert isinstance(selection, ast.Subscript) and isinstance(selection.value, ast.Dict)
                        variants = selection.value.values
                    else:
                        parameter = [arg.arg for arg in function.args.args].index(variant.id)
                        callers = [
                            node
                            for node in ast.walk(tree)
                            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == function.name
                        ]
                        assert callers, (path, function.name)
                        variants = list({ast.dump(node.args[parameter]): node.args[parameter] for node in callers}.values())
                occurrence = next((ast.dump(kw.value) for kw in call.keywords if kw.arg == "occurrence"), "")
                for item in variants:
                    assert isinstance(item, ast.Attribute) and isinstance(item.value, ast.Name) and item.value.id == "Rule"
                    assert item.attr in Rule.__members__, (path, call.lineno)
                    sites[item.attr].append((path, call.lineno, occurrence))
    assert sites
    for variant, emissions in sites.items():
        occurrences = [occurrence for _, _, occurrence in emissions]
        assert len(emissions) == 1 or (all(occurrences) and len(set(occurrences)) == len(emissions)), (variant, emissions)


@pytest.mark.parametrize(
    "code,hint,category",
    [
        ("C1", False, "structure"),
        ("C4a", False, "structure"),
        ("C5d", False, "structure"),
        ("C9d", False, "approval"),
        ("C10a", False, "approval"),
        ("C6b", True, "hint"),
        ("R1", False, "integrity"),
    ],
)
def test_category_and_next_action_do_not_depend_on_message_parsing(code, hint, category):
    """Given any check family, its category follows the code rather than diagnostic words."""
    variant = next(rule for rule in Rule if rule.check == code)
    finding = Finding(variant, "flow/launch", "Recover the missing fact.", snapshot=Context())
    assert finding.hint == hint
    assert finding.category == category
    assert finding.next_action
    reworded = replace(finding, text="A different instruction containing approval and verification.")
    assert reworded.category == category
    assert reworded.identity == finding.identity
    assert reworded.next_action == finding.next_action


def test_t1_findings_carry_context_without_changing_identities_or_edges():
    """Given frozen T1, metadata preserves structure and observation identities and explanation paths."""
    snapshot = load_fixture(SOL)
    baseline = check(snapshot)
    snapshot.context = Context(constitution="area/foundation", revision="a" * 40)
    findings = check(snapshot)
    assert {f.identity for f in findings} == {f.identity for f in baseline}
    assert len(findings) == 51
    assert sum(f.check in {"C5d", "C5f"} for f in findings) == 14
    assert sum(f.check.startswith(("C4", "C6")) for f in findings) == 32
    assert all(f.snapshot == snapshot.context for f in [*findings, *plain_check(snapshot)])
    assert all(f.category == ("hint" if f.hint else "structure") and f.next_action for f in findings)
    paths = dependency_paths(snapshot, "flow/launch")
    edges = dependency_graph(snapshot)
    for finding in findings:
        if not any(address.split("#")[0] in paths for address in finding.addresses):
            continue
        chain = explanation(finding, paths).split(" | via: ")[1].split(" -> ")
        assert all(right in edges.get(left, set()) for left, right in pairwise(chain))


def test_option_differences_preserve_claim_metadata_and_snapshot():
    """Given an option that adds a hole, only new findings retain the option and input context."""
    snapshot = load_fixture(SOL)
    snapshot.context = Context(revision="b" * 40)
    policy = snapshot.entries["decision/result-timing"]
    policy.write("options", [{"id": "missing", "sets": {"parameter/follow-up-deadline": {"uses": []}}}])
    # The invalid field is an integrity fault in the projection, not a new structural obligation.
    projected = [f for f in check(snapshot) if "#options/missing/" in f.subject]
    assert len(projected) == 1
    finding = projected[0]
    assert finding.category == "integrity"
    assert finding.snapshot == snapshot.context
    assert finding.responsible_party == "agent" and finding.next_action
    assert " | category: integrity | snapshot: " + "b" * 40 + " | responsible: agent | next: " in finding.details()
    assert {"parameter/follow-up-deadline", "decision/result-timing#options/missing"} <= set(finding.addresses)
    policy.write("options", [{"id": "unchanged", "sets": {"parameter/follow-up-deadline": {"value": "unknown"}}}])
    assert not any("#options/unchanged/" in f.subject for f in check(snapshot))


def test_cli_displays_metadata_beside_existing_explanations(tmp_path, capsys):
    """Given a structural readiness claim, the user sees category, snapshot, repair party and action."""
    copytree(SOL.parent, tmp_path, dirs_exist_ok=True)
    assert run(["check", str(tmp_path / "entries"), "--ready", "flow/launch"]) == 1
    lines = [line for line in capsys.readouterr().out.splitlines() if " | category: " in line]
    assert lines
    assert all(" | category: " in line and " | snapshot: . | responsible: " in line and " | next: " in line for line in lines)
    for line in lines:
        diagnostic = line.removeprefix("outside: ")
        category = "hint" if diagnostic.startswith("C8a ") else "structure"
        assert f" | category: {category} |" in line
        assert (" | affected: " if line.startswith("outside: ") else " | via: ") in line


def test_accepted_gaps_retain_structural_category_and_owner_repair_party():
    """An accepted limitation remains visible without inventing runtime responsibility or owner authority."""
    snapshot = load_fixture(Path("tests/fixtures/v3/delegate-missing/entries"))
    finding = next(f for f in check(snapshot) if f.check == "C5d")
    accepted = replace(finding, accepted_by="decision/exception")
    assert accepted.category == finding.category == "structure"
    assert accepted.responsible_party == "owner"
    assert accepted.next_action.startswith("ask: ")
    assert "decision/exception" in accepted.next_action
    assert accepted.snapshot == finding.snapshot


@pytest.mark.parametrize("identity", ["expiry", "deadline"])
def test_unknown_policy_value_requires_owner_answer(v3_root, identity):
    """ogy-3eqp: an unknown duration needs an answer, without an effective grant."""
    (v3_root / "parameter").mkdir()
    any_yaml.replace(
        (v3_root / f"parameter/{identity}.yml"), {"id": identity, "kind": "parameter", "area": "shop", "value": "unknown", "unit": "days"}
    )
    finding = next(f for f in check(load(v3_root)) if f.check == "C6a")
    assert finding.responsible_party == "owner"
    assert finding.next_action.startswith("ask: ")
    assert f"parameter/{identity}" in finding.next_action
    assert replace(finding, text="Different wording").next_action == finding.next_action


@pytest.mark.parametrize("answer,code", [({}, "R1"), ({"chose": "missing"}, "R1"), ({"chose": 3}, "R1")])
def test_answer_shape_is_agent_repair_and_missing_choice_requires_owner(v3_root, capsys, answer, code):
    """ogy-xjmg: R1 repairs structure; a valid but missing choice still needs the owner."""
    (v3_root / "decision").mkdir()
    any_yaml.replace(
        (v3_root / "decision/policy.yml"),
        {"id": "policy", "kind": "decision", "area": "shop", "options": [{"id": "keep"}], "answer": answer},
    )
    assert run(["check", str(v3_root)]) == (3 if code == "R1" else 0)
    line = next(line for line in capsys.readouterr().err.splitlines() if line.startswith(code + " "))
    if code == "R1":
        assert " | responsible: agent | next: Correct " in line
    else:
        assert " | responsible: owner | next: ask: " in line
    assert "decision/policy" in line


def test_dangling_reference_is_agent_repair():
    """ogy-3eqp: a typed dangling address permits a structural repair, without a policy choice."""
    snapshot = load_fixture(SOL)
    snapshot.entries["decision/result-timing"].write("uses", ["parameter/missing"])
    finding = next(f for f in check(snapshot) if f.check == "C1" and f.field_path == "uses[0]")
    assert finding.responsible_party == "agent"
    assert not finding.next_action.startswith("ask: ")


@pytest.mark.parametrize("command", ["check", "show"])
def test_loader_integrity_diagnostic_carries_metadata(tmp_path, capsys, command):
    """ogy-3eqp: both commands render loader refusals through structured findings."""
    (tmp_path / "entries").mkdir()
    (tmp_path / "entries" / "broken.yml").write_text("[broken")
    args = [command, *(["flow/launch"] if command == "show" else []), str(tmp_path / "entries")]
    assert run(args) == 3
    assert " | category: integrity | snapshot: . | responsible: agent | next: " in capsys.readouterr().err


def test_invalid_readiness_diagnostic_carries_metadata(tmp_path, capsys):
    """ogy-3eqp: a nonexistent readiness target remains a C1 failure with context."""
    copytree(SOL.parent, tmp_path, dirs_exist_ok=True)
    assert run(["check", str(tmp_path / "entries"), "--ready", "flow/missing"]) == 1
    line = capsys.readouterr().out.splitlines()[-1]
    assert line.startswith("C1 flow/missing ")
    assert " | category: structure | snapshot: . | responsible: agent | next: " in line
