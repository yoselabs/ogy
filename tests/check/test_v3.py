"""Read-only v3 checker acceptance scenarios (ogy-rhpn, slice 1)."""

import runpy
import shutil
import sys
from dataclasses import replace
from pathlib import Path

import any_yaml
import pytest
from tests.snapshot_templates import copy_template
from tests.v3_records import copy_frozen_fixture, edit_options, patch_record, write_answer

from ogy.adapters import cli_check
from ogy.adapters.cli import run
from ogy.check.checks import check
from ogy.entries.model import SHAPES, Record
from ogy.entries.records import record_data
from ogy.entries.schema import Reference
from ogy.storage.snapshot import load

FIXTURES = Path(__file__).parents[1] / "fixtures" / "v3"
SOL = Path(__file__).parents[2] / "evals/T1-capture/sol/entries"


def diagnostic_lines(output):
    return [
        line.split(" | ", 1)[0]
        for line in output.splitlines()
        if (" | category: " in line and not line.startswith("outside: ")) or line == "ready"
    ]


def test_delegate_capture_exposes_eventual_result_and_timing(capsys, t1_capture):
    assert run(["check", str(t1_capture / "sol/entries")]) == 0
    lines = diagnostic_lines(capsys.readouterr().out)
    assert len([line for line in lines if line.startswith(("C5d ", "C5f "))]) == 14
    assert {tuple(line.split()[:2]) for line in lines if line.startswith(("C5d ", "C5f "))} == {
        (check, f"flow/{flow}#steps/spawn") for check in ("C5d", "C5f") for flow in ("launch", "resume")
    }


@pytest.mark.parametrize("command", [[], ["check", str(FIXTURES / "pet-shop" / "entries")], ["show", "flow/launch"]])
def test_help_and_unknown_flags_are_read_only(command, capsys):
    assert run([*command, "--help"]) == 0
    assert "usage:" in capsys.readouterr().out
    assert run([*(command or ["check", str(FIXTURES / "pet-shop" / "entries")]), "--nonexistent"]) == 2
    assert "unrecognized arguments: --nonexistent" in capsys.readouterr().err


@pytest.mark.parametrize("fixture", ["pet-shop", "delegate-handled"])
def test_complete_flow_is_ready(fixture, capsys, v3_fixtures):
    assert run(["check", str(v3_fixtures / fixture / "entries"), "--ready", "flow/launch"]) == 0
    assert "ready" in capsys.readouterr().out


def test_detached_call_without_handling_is_incomplete(capsys, v3_fixtures):
    assert run(["check", str(v3_fixtures / "delegate-missing" / "entries")]) == 0
    lines = capsys.readouterr().out
    assert "C5d flow/launch#steps/spawn" in lines
    assert "C5f flow/launch#steps/spawn" in lines


@pytest.mark.parametrize(
    "content",
    [
        "id: broken\nkind: flow\narea: shop\nsays: Broken\nextra: true\n",
        "id: broken\nkind: flow\narea: shop\nsays: Broken\nsteps: wrong\n",
        "id: broken\nid: repeated\n",
        "[not, an, entry]",
    ],
)
def test_malformed_entry_is_refused_per_file(v3_root, capsys, content):
    path = v3_root / "flow/broken.yml"
    path.parent.mkdir()
    path.write_text(content)
    assert run(["check", str(v3_root)]) == 3
    output = capsys.readouterr().err
    assert "R1" in output and str(path) in output


def test_show_reads_entry(capsys, v3_fixtures):
    assert run(["show", "flow/launch", str(v3_fixtures / "delegate-handled" / "entries")]) == 0
    assert "spawn" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("fixture", "file", "old", "new", "check"),
    [
        ("delegate-handled", "flow/launch.yml", "who: actor/service", "who: parameter/deadline", "C1"),
        ("delegate-handled", "flow/launch.yml", "step: flow/launch#steps/handle-report", "step: flow/worker#steps/work", "C1"),
        ("delegate-handled", "flow/launch.yml", "flow/worker#outcomes/work/report", "flow/launch#outcomes/spawn/ack", "C1"),
        ("delegate-handled", "flow/launch.yml", "step: flow/launch#steps/handle-report", "complete: Delivered", "C5d"),
        ("delegate-handled", "parameter/deadline.yml", "value: 3", "value: unknown", "C5f"),
        ("pet-shop", "flow/launch.yml", "mode: automatic", "mode: unknown", "C5b"),
        ("pet-shop", "flow/launch.yml", "kind: start", "kind: interaction", "C5a"),
        ("pet-shop", "flow/launch.yml", "complete: Adopted", "actor: actor/clerk", "C5c"),
        ("pet-shop", "term/animal.yml", "initial: true", "initial: false", "C5g"),
        ("pet-shop", "term/animal.yml", "reserved:\n", "reserved:\n    terminal: true\n", "C5g"),
        ("pet-shop", "decision/hold-policy.yml", "chose: short", "chose: absent", "C1"),
        ("pet-shop", "decision/hold-policy.yml", "applies_to:\n- flow/launch", "applies_to:\n- flow/missing", "C1"),
    ],
)
def test_declared_obligations_are_checked(v3_root, capsys, *, fixture, file, old, new, check):
    shutil.copytree(FIXTURES / fixture / "entries", v3_root, dirs_exist_ok=True)
    path = v3_root / file
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new, 1))
    assert run(["check", str(v3_root)]) == 0
    assert any(line.startswith(check + " ") for line in diagnostic_lines(capsys.readouterr().out))


def test_hints_do_not_block_readiness(v3_root, capsys):
    shutil.copytree(FIXTURES / "pet-shop" / "entries", v3_root, dirs_exist_ok=True)
    path = v3_root / "flow/launch.yml"
    path.write_text("\n".join(line for line in path.read_text().splitlines() if "via:" not in line))
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 0
    assert "C5h" in capsys.readouterr().out


def test_readiness_includes_incoming_caller_obligations(capsys, v3_fixtures):
    assert run(["check", str(v3_fixtures / "delegate-missing" / "entries"), "--ready", "flow/worker"]) == 1
    assert "C5d flow/launch#steps/spawn" in capsys.readouterr().out


@pytest.mark.parametrize("mutation", ["duplicate", "wrong-path", "patch-type", "nested-field", "destination"])
def test_nested_shape_and_identity_faults_are_refused(v3_root, capsys, mutation):
    shutil.copytree(FIXTURES / "pet-shop" / "entries", v3_root, dirs_exist_ok=True)
    flow = v3_root / "flow/launch.yml"
    decision = v3_root / "decision/hold-policy.yml"
    if mutation == "duplicate":
        flow.write_text(flow.read_text().replace("id: wait", "id: reserve"))
    elif mutation == "wrong-path":
        flow.rename(v3_root / "flow/renamed.yml")
    elif mutation == "patch-type":
        decision.write_text(decision.read_text().replace("value: 3", "value: {bad: shape}"))
    elif mutation == "nested-field":
        flow.write_text(flow.read_text().replace("who: actor/clerk", "unknown-field: actor/clerk"))
    else:
        flow.write_text(flow.read_text().replace("complete: Adopted", "complete: Adopted\n      actor: actor/clerk"))
    assert run(["check", str(v3_root)]) == 3
    assert "R1" in capsys.readouterr().err


def test_read_commands_leave_inputs_unchanged(v3_root, capsys):
    shutil.copytree(FIXTURES / "delegate-handled" / "entries", v3_root, dirs_exist_ok=True)
    before = {path.relative_to(v3_root): path.read_bytes() for path in v3_root.rglob("*") if path.is_file()}
    assert run(["check", str(v3_root)]) == 0
    assert run(["show", "flow/launch", str(v3_root)]) == 0
    capsys.readouterr()
    assert {path.relative_to(v3_root): path.read_bytes() for path in v3_root.rglob("*") if path.is_file()} == before


def test_ready_follows_receiving_flow_and_its_missing_continuation(v3_root, capsys):
    shutil.copytree(FIXTURES / "delegate-handled" / "entries", v3_root, dirs_exist_ok=True)
    launch = v3_root / "flow/launch.yml"
    launch.write_text(launch.read_text().replace("step: flow/launch#steps/handle-report", "flow: flow/receiver"))
    receiver = v3_root / "flow/receiver.yml"
    any_yaml.replace(
        receiver,
        {
            "id": "receiver",
            "kind": "flow",
            "area": "shop",
            "says": "Attach the report.",
            "steps": [{"id": "attach", "who": "actor/service", "does": "Correlate request and report."}],
        },
    )
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    assert "C5c flow/receiver#steps/attach" in capsys.readouterr().out


@pytest.mark.parametrize("waits", ["true", "false"])
def test_waiting_and_detached_calls_both_owe_result_handling(v3_root, capsys, waits):
    shutil.copytree(FIXTURES / "delegate-missing" / "entries", v3_root, dirs_exist_ok=True)
    launch = v3_root / "flow/launch.yml"
    launch.write_text(launch.read_text().replace("waits: false", "waits: " + waits))
    assert run(["check", str(v3_root)]) == 0
    output = capsys.readouterr().out
    assert "C5d flow/launch#steps/spawn" in output and "C5f flow/launch#steps/spawn" in output


def test_closed_cycle_requires_completion_or_designed_continuing_responsibility(v3_root, capsys):
    shutil.copytree(FIXTURES / "delegate-handled" / "entries", v3_root, dirs_exist_ok=True)
    worker = v3_root / "flow/worker.yml"
    worker.write_text(worker.read_text().replace("complete: Report available.", "step: flow/worker#steps/work"))
    assert run(["check", str(v3_root), "--ready", "flow/worker"]) == 1
    assert "C5c flow/worker#steps/work closed continuation" in capsys.readouterr().out


def test_state_move_cannot_cross_term_owners(v3_root, capsys):
    shutil.copytree(FIXTURES / "pet-shop" / "entries", v3_root, dirs_exist_ok=True)
    animal = v3_root / "term/animal.yml"
    (v3_root / "term/other.yml").write_text(animal.read_text().replace("id: animal", "id: other"))
    flow = v3_root / "flow/launch.yml"
    flow.write_text(flow.read_text().replace("to: term/animal#states/reserved", "to: term/other#states/reserved"))
    assert run(["check", str(v3_root)]) == 0
    assert "move states must have the same term owner" in capsys.readouterr().out


def test_module_entry_point_help(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["ogy", "--help"])
    with pytest.raises(SystemExit) as exited:  # `python -m ogy` exits the process with the CLI's code
        runpy.run_module("ogy", run_name="__main__")
    assert exited.value.code == 0
    assert "candidate writer" in capsys.readouterr().out


def test_missing_semantic_descriptions_remain_incomplete_drafts(v3_root, capsys):
    path = v3_root / "flow/draft.yml"
    path.parent.mkdir()
    path.write_text("id: draft\nkind: flow\narea: drafts\n")
    assert run(["check", str(v3_root)]) == 0
    output = capsys.readouterr().out
    assert "C5a flow/draft describe the flow result" in output
    assert "R1" not in output


@pytest.mark.parametrize("initiated", [False, True])
def test_event_and_call_cycles_need_an_outside_initiator(v3_root, capsys, initiated):
    shutil.copytree(FIXTURES / "delegate-handled" / "entries", v3_root, dirs_exist_ok=True)
    path = v3_root / "flow/launch.yml"
    data = record_data(load(v3_root).entries["flow/launch"])
    data["entries"] = [{"id": "loop", "kind": "event", "source": "flow/launch#outcomes/spawn/ack"}]
    if initiated:
        data["entries"].append({"id": "outside", "kind": "start", "source": "actor/service"})
    any_yaml.replace(path, data)
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == (0 if initiated else 1)
    assert ("C5a flow/launch" in capsys.readouterr().out) is not initiated


def test_detached_ack_must_be_immediate(v3_root, capsys):
    shutil.copytree(FIXTURES / "delegate-handled" / "entries", v3_root, dirs_exist_ok=True)
    path = v3_root / "flow/launch.yml"
    path.write_text(path.read_text().replace("id: ack", "id: ack\n    after: parameter/deadline"))
    assert run(["check", str(v3_root)]) == 0
    assert "C5c flow/launch#steps/spawn detached call needs an immediate continuation" in capsys.readouterr().out


@pytest.mark.parametrize("invalid", ["false", "true", "[]", "[3]", "unknown", "''"])
def test_silence_duration_requires_a_known_scalar(v3_root, capsys, invalid):
    shutil.copytree(FIXTURES / "delegate-handled" / "entries", v3_root, dirs_exist_ok=True)
    path = v3_root / "parameter/deadline.yml"
    path.write_text(path.read_text().replace("value: 3", "value: " + invalid))
    assert run(["check", str(v3_root)]) == 0
    assert "C5f flow/launch#steps/spawn" in capsys.readouterr().out


@pytest.mark.parametrize("malformed", [False, True])
def test_readiness_scopes_links_but_refuses_a_malformed_base(v3_root, capsys, malformed):
    shutil.copytree(FIXTURES / "delegate-handled" / "entries", v3_root, dirs_exist_ok=True)
    path = v3_root / "decision/unrelated.yml"
    path.parent.mkdir()
    path.write_text("id: unrelated\nkind: decision\narea: shop\napplies_to: [flow/missing]\n")
    if malformed:
        path.write_text(path.read_text() + "typo: null\n")
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == (3 if malformed else 0)
    captured = capsys.readouterr()
    output = captured.err if malformed else captured.out
    assert ("R1" in output) if malformed else output.endswith("ready\n")


def test_unknown_null_patch_field_is_refused(v3_root, capsys):
    shutil.copytree(FIXTURES / "pet-shop" / "entries", v3_root, dirs_exist_ok=True)
    path = v3_root / "decision/hold-policy.yml"
    path.write_text(path.read_text().replace("value: 3", "value: 3\n      typo: null"))
    assert run(["check", str(v3_root)]) == 3
    assert "typo: unknown field" in capsys.readouterr().err


@pytest.mark.parametrize(
    "command",
    [
        ["check", str(FIXTURES / "pet-shop" / "entries"), "--rea", "flow/launch"],
        ["--hel", "check", str(FIXTURES / "pet-shop" / "entries")],
        ["show", "flow/launch", "--hel"],
    ],
)
def test_flag_abbreviations_are_refused(command, capsys):
    assert run(command) == 2
    assert "unrecognized arguments:" in capsys.readouterr().err


@pytest.mark.parametrize("missing", [False, True])
def test_option_links_resolve_creations_in_the_same_option_only(v3_root, capsys, missing):
    shutil.copytree(FIXTURES / "pet-shop" / "entries", v3_root, dirs_exist_ok=True)
    data = record_data(load(v3_root).entries["decision/hold-policy"])
    data["options"] = [
        {
            "id": "create",
            "sets": {
                "actor/new": {"area": "shop", "nature": "program"},
                "term/animal": {"facts": {"provided": {"says": "Provided externally.", "source": "actor/new"}}},
            },
        }
    ]
    if missing:
        data["options"] = [
            {"id": "create", "sets": {"actor/new": {"area": "shop", "nature": "program"}}},
            {"id": "separate", "sets": {"term/animal": {"facts": {"provided": {"source": "actor/new"}}}}},
        ]
    data["proposal"] = {"chose": "create"}
    any_yaml.replace((v3_root / "decision/hold-policy.yml"), data)
    assert run(["check", str(v3_root)]) == 0
    assert ("target actor/new" in capsys.readouterr().out) is missing


def test_proposal_must_pick_an_existing_option(v3_root, capsys):
    shutil.copytree(FIXTURES / "pet-shop" / "entries", v3_root, dirs_exist_ok=True)
    path = v3_root / "decision/hold-policy.yml"
    path.write_text(path.read_text().replace("chose: short", "chose: absent"))
    assert run(["check", str(v3_root)]) == 0
    assert "proposal picks missing option absent" in capsys.readouterr().out


def gap_fixture(tmp_path: Path, variant: str = "accepted") -> None:
    copy_template(tmp_path, build_gap, variant, copy_root_mode=True)


def build_gap(tmp_path: Path, variant: str) -> None:
    copy_frozen_fixture(FIXTURES / "gap-decisions/accepted.yml", tmp_path, reviewed=False, dirs_exist_ok=True)
    path = tmp_path / "decision/no-follow-up.yml"
    decision = load(tmp_path).entries["decision/no-follow-up"]
    acceptance = edit_options(decision)[0].records("accepts")[0]
    if variant == "unanswered":
        decision.write("proposal", {"chose": "accept"})
    elif variant == "handling-only":
        acceptance.write("obligations", [record_data(item) for item in acceptance.records("obligations")[:-1]])
    elif variant == "timing-only":
        acceptance.write("obligations", [{"kind": "timing", "result": "silence"}])
    any_yaml.replace(path, record_data(decision))
    if variant != "unanswered":
        write_answer(tmp_path, "decision/no-follow-up", "handle" if variant == "rejected" else "accept")


GAP_OBLIGATIONS = {
    "failure": ("C5d", "declare handling action and continuation for failure"),
    "report": ("C5d", "declare handling action and continuation for flow/worker#outcomes/work/report"),
    "silence": ("C5d", "declare handling action and continuation for silence"),
    "timing": ("C5f", "supply a known silence duration; execution timeout does not time caller silence"),
}


def gap_lines(accepted=(), subject="flow/launch#steps/spawn"):
    return {
        f"{check} {subject} {'accepted gap (decision/no-follow-up) ' if name in accepted else ''}{text}"
        for name, (check, text) in GAP_OBLIGATIONS.items()
    }


@pytest.mark.parametrize(
    ("variant", "accepted"),
    [
        ("accepted", ("failure", "report", "silence", "timing")),
        ("unanswered", ()),
        ("rejected", ()),
        ("handling-only", ("failure", "report", "silence")),
        ("timing-only", ("timing",)),
    ],
)
def test_bounded_gap_acceptance(v3_root, capsys, variant, accepted):
    """Given a reviewed call, only obligations accepted by its answer cease blocking readiness (ogy-w4pr)."""
    gap_fixture(v3_root, variant)
    before = {path: path.read_bytes() for path in v3_root.rglob("*.yml")}
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == int(variant != "accepted")
    lines = diagnostic_lines(capsys.readouterr().out)
    assert lines == sorted(gap_lines(accepted)) + (["ready"] if variant == "accepted" else [])
    assert {path: path.read_bytes() for path in v3_root.rglob("*.yml")} == before


def test_new_completion_is_outside_reviewed_gap(v3_root, capsys):
    """Given accepted gaps, a later worker completion still blocks the caller (ogy-w4pr)."""
    gap_fixture(v3_root)
    shutil.copyfile(FIXTURES / "gap-decisions/new-worker.yml", v3_root / "flow/worker.yml")
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    lines = diagnostic_lines(capsys.readouterr().out)
    assert sorted(lines) == sorted(
        gap_lines(GAP_OBLIGATIONS)
        | {"C5d flow/launch#steps/spawn declare handling action and continuation for flow/worker#outcomes/work/cancelled"}
    )


@pytest.mark.parametrize("change", ["call", "result", "other-call"])
def test_gap_acceptance_is_bound_to_reviewed_meaning(v3_root, capsys, change):
    """A changed call, result, identity or invalid selection cannot inherit an exception (ogy-w4pr)."""
    gap_fixture(v3_root)
    if change in {"call", "other-call"}:
        path = v3_root / "flow/launch.yml"
        old, new = ("does: Launch work.", "does: Launch different work.") if change == "call" else ("id: spawn", "id: another")
    elif change == "result":
        path = v3_root / "flow/worker.yml"
        old, new = "Report available.", "Partial report available."
    else:
        path = v3_root / "decision/no-follow-up.yml"
        old, new = "chose: accept", "chose: absent"
    path.write_text(path.read_text().replace(old, new))
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    lines = diagnostic_lines(capsys.readouterr().out)
    accepted = ("failure", "silence", "timing") if change == "result" else ()
    subject = "flow/launch#steps/another" if change == "other-call" else "flow/launch#steps/spawn"
    assert {line for line in lines if line.startswith(("C5d ", "C5f "))} == gap_lines(accepted, subject)


def test_ready_includes_granting_decision_integrity(v3_root, capsys):
    """A broken reference in the granting decision blocks its caller's claim (ogy-w4pr)."""
    gap_fixture(v3_root)
    path = v3_root / "decision/no-follow-up.yml"
    data = record_data(load(v3_root).entries["decision/no-follow-up"])
    data["applies_to"] = ["flow/launch#steps/gone"]
    any_yaml.replace(path, data)
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    assert "C1 decision/no-follow-up target flow/launch#steps/gone must resolve" in capsys.readouterr().out


@pytest.mark.parametrize("recipient", [None, "unknown", "", "flow/missing"])
def test_unidentified_recipient_cannot_be_accepted(v3_root, capsys, recipient):
    """Even an exact reviewed call cannot excuse an unidentified recipient (ogy-w4pr)."""
    gap_fixture(v3_root)
    snapshot = load(v3_root)
    step = snapshot.entries["flow/launch"].records("steps")[0]
    step.drop("to")
    if recipient is not None:
        step.write("to", recipient)
    step.write("mode", "call")
    decision = snapshot.entries["decision/no-follow-up"]
    acceptance = edit_options(decision)[0].records("accepts")[0]
    acceptance.write("reviewed", record_data(step))
    acceptance.write(
        "obligations",
        [{"kind": "handling", "result": result} for result in ("failure", "silence")]
        + [{"kind": "description", "result": "results"}, {"kind": "timing", "result": "silence"}],
    )
    any_yaml.replace((v3_root / "flow/launch.yml"), record_data(snapshot.entries["flow/launch"]))
    any_yaml.replace((v3_root / "decision/no-follow-up.yml"), record_data(decision))
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    lines = diagnostic_lines(capsys.readouterr().out)
    expected = gap_lines() - {"C5d flow/launch#steps/spawn declare handling action and continuation for flow/worker#outcomes/work/report"}
    expected.add(
        f"C5d flow/launch#steps/spawn declare known results for {recipient if recipient is not None else 'unknown'}; "
        "recipient alone leaves success handling owed"
    )
    assert {line for line in lines if line.startswith(("C5d ", "C5f "))} == expected


def test_completion_handling_does_not_accept_missing_description(v3_root, capsys):
    """Handling and description of the same reviewed completion are separate obligations (ogy-w4pr)."""
    gap_fixture(v3_root)
    snapshot = load(v3_root)
    report = snapshot.entries["flow/worker"].records("steps")[0].records("outcomes")[0]
    report.child("to").write("complete", "")
    decision = snapshot.entries["decision/no-follow-up"]
    obligation = edit_options(decision)[0].records("accepts")[0].records("obligations")[0]
    obligation.write("reviewed", record_data(report))
    any_yaml.replace((v3_root / "flow/worker.yml"), record_data(snapshot.entries["flow/worker"]))
    any_yaml.replace((v3_root / "decision/no-follow-up.yml"), record_data(decision))
    write_answer(v3_root, "decision/no-follow-up", "accept", synthetic=True)
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    description = "C5d flow/launch#steps/spawn declare known result description for flow/worker#outcomes/work/report"
    assert {line for line in diagnostic_lines(capsys.readouterr().out) if line.startswith(("C5d ", "C5f "))} == (
        gap_lines(GAP_OBLIGATIONS) | {description}
    )
    acceptance = edit_options(decision)[0].records("accepts")[0]
    acceptance.write(
        "obligations",
        [
            *[record_data(item) for item in acceptance.records("obligations")],
            {"kind": "description", "result": "flow/worker#outcomes/work/report", "reviewed": record_data(report)},
        ],
    )
    any_yaml.replace((v3_root / "decision/no-follow-up.yml"), record_data(decision))
    # The worker's independent C5c still blocks; both caller obligations are now accepted.
    write_answer(v3_root, "decision/no-follow-up", "accept", synthetic=True)
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    assert {line for line in diagnostic_lines(capsys.readouterr().out) if line.startswith(("C5d ", "C5f "))} == (
        gap_lines(GAP_OBLIGATIONS) | {description.replace("declare known", "accepted gap (decision/no-follow-up) declare known")}
    )


@pytest.mark.parametrize(
    ("kind", "result"),
    [
        ("timing", "failure"),
        ("timing", "results"),
        ("timing", "flow/worker#outcomes/work/report"),
        ("handling", "results"),
        ("description", "failure"),
        ("description", "silence"),
        ("handling", "bogus"),
    ],
)
def test_invalid_obligation_kind_result_is_refused(v3_root, capsys, kind, result):
    """An impossible timing/result combination is refused at load (ogy-w4pr)."""
    gap_fixture(v3_root)
    decision = load(v3_root).entries["decision/no-follow-up"]
    edit_options(decision)[0].records("accepts")[0].write("obligations", [{"kind": kind, "result": result}])
    any_yaml.replace((v3_root / "decision/no-follow-up.yml"), record_data(decision))
    assert run(["check", str(v3_root)]) == 3
    assert "R1" in capsys.readouterr().err


def test_gap_acceptance_does_not_cross_qualified_calls(v3_root, capsys):
    """Identical spawn steps in different flows cannot share a bounded exception (ogy-w4pr)."""
    gap_fixture(v3_root)
    shutil.copyfile(FIXTURES / "gap-decisions/resume.yml", v3_root / "flow/resume.yml")
    snapshot = load(v3_root)
    assert snapshot.entries["flow/launch"].records("steps")[0] == snapshot.entries["flow/resume"].records("steps")[0]
    expected = gap_lines(GAP_OBLIGATIONS) | gap_lines(subject="flow/resume#steps/spawn")
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    assert set(diagnostic_lines(capsys.readouterr().out)) == expected
    assert run(["check", str(v3_root), "--ready", "flow/resume"]) == 1
    assert set(diagnostic_lines(capsys.readouterr().out)) == expected


@pytest.mark.parametrize("variant", ["accepted", "unanswered", "rejected", "handling-only", "timing-only"])
@pytest.mark.parametrize(
    "mutation", ["uses", "created-outcome", "unchosen-reference", "patch-reference", "decision-chain", "flow-structure"]
)
def test_granting_closure_findings_block_readiness(v3_root, capsys, variant, mutation):
    """Every variant checks inclusion/exclusion of granting-closure findings (ogy-3cqi)."""
    gap_fixture(v3_root, variant)
    run(["check", str(v3_root)])
    baseline = set(diagnostic_lines(capsys.readouterr().out))
    snapshot = load(v3_root)
    decision = snapshot.entries["decision/no-follow-up"]
    deadline = snapshot.entries["parameter/deadline"]
    if mutation == "uses":
        decision.write("uses", ["parameter/deadline"])
        deadline.write("area", "missing")
    elif mutation == "created-outcome":
        edit_options(decision)[1].write(
            "sets",
            {
                "flow/extra": {
                    "area": "shop",
                    "steps": [{"id": "s", "who": "actor/service", "outcomes": [{"id": "o", "to": {"step": "flow/extra#steps/gone"}}]}],
                }
            },
        )
    elif mutation == "unchosen-reference":
        edit_options(decision)[1].write("sets", {"parameter/deadline": {}})
        deadline.write("area", "missing")
    elif mutation == "patch-reference":
        edit_options(decision)[0].write("sets", {"decision/extra": {"area": "shop", "uses": ["parameter/deadline"]}})
        deadline.write("area", "missing")
    elif mutation == "flow-structure":
        edit_options(decision)[1].write("sets", {"flow/extra": {}})
        any_yaml.replace((v3_root / "flow/extra.yml"), {"id": "extra", "kind": "flow", "area": "shop"})
    else:
        decision.write("because", ["decision/other"])
        other = {
            "id": "other",
            "kind": "decision",
            "area": "shop",
            "because": ["decision/no-follow-up"],
            "uses": ["parameter/deadline"],
        }
        any_yaml.replace((v3_root / "decision/other.yml"), other)
        deadline.write("area", "missing")
    any_yaml.replace((v3_root / "decision/no-follow-up.yml"), record_data(decision))
    any_yaml.replace((v3_root / "parameter/deadline.yml"), record_data(deadline))
    if variant != "unanswered":
        write_answer(v3_root, "decision/no-follow-up", "handle" if variant == "rejected" else "accept", synthetic=True)
    assert run(["check", str(v3_root)]) == 0
    added = set(diagnostic_lines(capsys.readouterr().out)) - baseline
    expected = {"C1", "C5a", "C5c"} if mutation == "created-outcome" else {"C5a" if mutation == "flow-structure" else "C1"}
    if mutation in {"created-outcome", "patch-reference", "flow-structure", "decision-chain"}:
        expected.add("C4b" if mutation == "decision-chain" else "C4a")
    if mutation in {"patch-reference", "decision-chain"}:
        expected.add("C8a")
    assert {line.split()[0] for line in added} == expected
    isolated = mutation in {"unchosen-reference", "flow-structure"} and variant in {"accepted", "handling-only", "timing-only"}
    ready = isolated and variant == "accepted"
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == int(not ready)
    lines = set(diagnostic_lines(capsys.readouterr().out))
    assert ("ready" in lines) == ready
    for line in added:
        outside = isolated or (variant == "rejected" and mutation == "decision-chain")
        outside |= variant == "rejected" and mutation == "patch-reference" and line.startswith("C1 parameter/deadline ")
        assert (line in lines) != outside


@pytest.mark.parametrize("bypass", ["nested-grants", "cross-flow-start"])
def test_readiness_rejects_grant_and_incoming_start_bypasses(v3_root, capsys, bypass):
    """A granted flow cannot hide its next grant or an invalid incoming start (ogy-w4pr)."""
    gap_fixture(v3_root)
    shutil.copyfile(FIXTURES / "gap-decisions/resume.yml", v3_root / "flow/resume.yml")
    decision = load(v3_root).entries["decision/no-follow-up"]
    edit_options(decision)[0].write("sets", {"flow/resume": {}})
    if bypass == "nested-grants":
        shutil.copyfile(FIXTURES / "gap-decisions/second.yml", v3_root / "decision/second.yml")
        write_answer(v3_root, "decision/second", "accept", identity="second")
        expected = "C1 decision/second"
    else:
        resume = load(v3_root).entries["flow/resume"]
        resume.drop("entries")
        resume.records("steps")[0].drop("to")
        any_yaml.replace((v3_root / "flow/resume.yml"), record_data(resume))
        shutil.copyfile(FIXTURES / "gap-decisions/rogue.yml", v3_root / "flow/rogue.yml")
        expected = "C1 flow/rogue"
    any_yaml.replace((v3_root / "decision/no-follow-up.yml"), record_data(decision))
    assert run(["check", str(v3_root)]) == 0
    plain = capsys.readouterr().out
    assert expected in plain
    if bypass == "cross-flow-start":
        assert "C5a flow/resume" in plain
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    assert expected in capsys.readouterr().out


@pytest.mark.parametrize("broken", [False, True])
@pytest.mark.parametrize("variant", ["accepted", "unanswered"])
@pytest.mark.parametrize(
    "mutation",
    ["flow", "step", "outcome", "timer", "completion", "receiver", "grant", "option", "patch", "incoming"],
)
def test_ready_implies_no_unaccepted_plain_finding_in_closure(v3_root, capsys, broken, variant, mutation):
    """Forty generated snapshots compare ready with plain check, including unrelated faults (ogy-w4pr)."""
    gap_fixture(v3_root, variant)
    snapshot = load(v3_root)
    flow = snapshot.entries["flow/launch"]
    step = flow.records("steps")[0]
    outcome = step.records("outcomes")[0]
    decision = snapshot.entries["decision/no-follow-up"]
    option = edit_options(decision)[1]
    closure = {"flow/launch", "flow/worker", "decision/no-follow-up", "actor/service", "area/shop"}
    value = "" if broken else "Known."
    if mutation == "flow":
        flow.write("says", value)
    elif mutation == "step":
        step.write("does", value)
    elif mutation == "outcome":
        outcome.write("label", value)
    elif mutation == "timer":
        closure.add("parameter/deadline")
        outcome.write("after", "parameter/deadline")
        snapshot.entries["parameter/deadline"].write("value", "unknown" if broken else 3)
    elif mutation == "completion":
        snapshot.entries["flow/worker"].records("steps")[0].records("outcomes")[0].child("to").write("complete", value)
    elif mutation in {"receiver", "incoming"}:
        extra = Record(
            {
                "id": "extra",
                "kind": "flow",
                "area": "shop",
                "says": "Receive work.",
                "steps": [
                    {
                        "id": "receive",
                        "who": "actor/service",
                        "does": value,
                        "outcomes": [{"id": "done", "label": "Done", "to": {"complete": "Received."}}],
                    }
                ],
            }
        )
        if mutation == "receiver":
            outcome.write("to", {"flow": "flow/extra"})
        else:
            extra.write("entries", [{"id": "start", "kind": "start", "source": "actor/service", "to": "flow/extra#steps/receive"}])
            extra.records("steps")[0].records("outcomes")[0].write("to", {"flow": "flow/launch"})
        any_yaml.replace((v3_root / "flow/extra.yml"), record_data(extra))
        closure.add("flow/extra")
    elif mutation == "grant":
        decision.write("uses", ["parameter/missing" if broken else "parameter/deadline"])
        closure.add("parameter/missing" if broken else "parameter/deadline")
    elif mutation == "option":
        option.write("delegates", {"targets": ["decision/missing" if broken else "decision/no-follow-up"], "when": {"text": "Small."}})
        closure.add("flow/missing")
    else:
        option.write("sets", {"decision/created": {"area": "shop", "uses": ["parameter/missing" if broken else "parameter/deadline"]}})
        closure.update({"decision/created", "parameter/missing" if broken else "parameter/deadline"} if variant == "unanswered" else ())
    for entry in snapshot.entries.values():
        any_yaml.replace((v3_root / f"{entry.address}.yml"), record_data(entry))
    # Sharing an area name alone is not an address-valued reference.
    any_yaml.replace((v3_root / "flow/unrelated.yml"), {"id": "unrelated", "kind": "flow", "area": "shop"})
    plain = check(load(v3_root))
    assert any(finding.subject == "flow/unrelated" for finding in plain)
    expected = [finding for finding in plain if any(address.split("#")[0] in closure for address in finding.addresses)]
    blockers = [finding for finding in expected if not finding.hint and not finding.accepted_by]
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == bool(blockers)
    lines = diagnostic_lines(capsys.readouterr().out)
    assert ("ready" in lines) == (not blockers)
    assert {finding.line() for finding in expected} == set(lines) - {"ready"}


def test_finding_naming_closure_blocks_even_when_its_subject_is_outside(v3_root, capsys):
    """Readiness also considers addresses named by a plain-check finding (ogy-w4pr)."""
    gap_fixture(v3_root)
    shutil.copyfile(FIXTURES / "gap-decisions/resume.yml", v3_root / "flow/resume.yml")
    resume = load(v3_root).entries["flow/resume"]
    recipient = Record({"id": "outside", "kind": "actor", "area": "shop", "says": "External recipient.", "nature": "program"})
    any_yaml.replace((v3_root / "actor/outside.yml"), record_data(recipient))
    step = resume.records("steps")[0]
    step.write("to", "actor/outside")
    step.records("outcomes")[0].write("covers", ["flow/worker#outcomes/work/report"])
    any_yaml.replace((v3_root / "flow/resume.yml"), record_data(resume))
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    lines = diagnostic_lines(capsys.readouterr().out)
    assert any(line.startswith("C1 flow/resume#outcomes/spawn/ack covers flow/worker#") for line in lines)
    assert any(line.startswith("C5d flow/resume") for line in lines)


@pytest.mark.parametrize("counterexample", ["parameter-reason", "foreign-coverage"])
def test_every_reference_joins_readiness_closure(v3_root, capsys, counterexample):
    """Parameter patches and incoming coverage cannot bypass plain-check C1 (ogy-w4pr)."""
    gap_fixture(v3_root)
    if counterexample == "parameter-reason":
        worker = load(v3_root).entries["flow/worker"]
        worker.records("steps")[0].write("uses", ["parameter/deadline"])
        any_yaml.replace((v3_root / "flow/worker.yml"), record_data(worker))
        shutil.copyfile(FIXTURES / "gap-decisions/parameter-reason.yml", v3_root / "decision/deadline-policy.yml")
    else:
        shutil.copyfile(FIXTURES / "gap-decisions/foreign-coverage.yml", v3_root / "flow/foreign.yml")
        actor = {"id": "reporter", "kind": "actor", "area": "shop", "nature": "program"}
        any_yaml.replace((v3_root / "actor/reporter.yml"), actor)
    assert run(["check", str(v3_root)]) == 0
    plain = diagnostic_lines(capsys.readouterr().out)
    errors = {line for line in plain if line.startswith("C1 ")}
    assert errors
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    assert errors <= set(diagnostic_lines(capsys.readouterr().out))


def test_readiness_uses_structured_addresses_when_diagnostics_change(v3_root, capsys, monkeypatch):
    """Diagnostic wording cannot alter the claim's findings (ogy-w4pr)."""
    gap_fixture(v3_root)
    findings = [finding for finding in check(load(v3_root)) if finding.subject != "parameter/deadline"]
    renamed = [replace(finding, text="Opaque diagnostic.") for finding in findings]
    assert all(finding.subject in finding.addresses for finding in renamed)
    assert any("flow/worker#outcomes/work/report" in finding.addresses for finding in renamed)
    renamed.append(replace(renamed[0], subject="flow/outside", addresses=("flow/worker",), accepted_by=""))
    monkeypatch.setattr(cli_check, "run_checks", lambda snapshot: renamed)
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    assert len(diagnostic_lines(capsys.readouterr().out)) == len(renamed)


def test_new_address_field_is_checked_and_traversed(v3_root, capsys, monkeypatch):
    """An added field needs no extractor, C1 or closure code change (ogy-w4pr)."""
    gap_fixture(v3_root)
    monkeypatch.setitem(SHAPES["parameter"], "new_reference", Reference("links"))
    parameter = load(v3_root).entries["parameter/deadline"]
    parameter.write("new_reference", ["flow/worker", "decision/missing"])
    any_yaml.replace((v3_root / "parameter/deadline.yml"), record_data(parameter))
    assert run(["check", str(v3_root)]) == 0
    errors = {line for line in diagnostic_lines(capsys.readouterr().out) if line.startswith("C1 ")}
    assert any("decision/missing" in line for line in errors)
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    assert errors <= set(diagnostic_lines(capsys.readouterr().out))


@pytest.mark.parametrize("mutation", ["applies_to", "targets", "inputs", "removed-patch", "removed-existing", "prose"])
def test_schema_references_and_option_removals(v3_root, capsys, mutation):
    """Declared links fail C1; prose never joins readiness (ogy-w4pr)."""
    gap_fixture(v3_root)
    snapshot = load(v3_root)
    decision = snapshot.entries["decision/no-follow-up"]
    option = edit_options(decision)[1]
    if mutation == "applies_to":
        decision.write("applies_to", ["#steps/x"])
    elif mutation == "targets":
        option.write("delegates", {"targets": ["#steps/x"], "when": {"text": "Small."}})
    elif mutation == "inputs":
        decision.write("verify", [{"runner": "fixture", "inputs": ["#steps/x"]}])
    elif mutation.startswith("removed"):
        option.write("sets", {"flow/worker": None})
        if mutation == "removed-patch":
            patch_record(option).write("decision/new", {"area": "shop", "applies_to": ["flow/worker"]})
    else:
        any_yaml.replace((v3_root / "flow/unrelated.yml"), {"id": "unrelated", "kind": "flow", "area": "shop", "says": "flow/worker"})
    any_yaml.replace((v3_root / "decision/no-follow-up.yml"), record_data(decision))
    assert run(["check", str(v3_root)]) == 0
    plain = capsys.readouterr().out
    if mutation == "prose":
        assert "C5a flow/unrelated" in plain
        assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 0
        assert "ready" in capsys.readouterr().out
    elif mutation == "removed-existing":
        assert "C1 " not in plain  # the option is not chosen: its world is skipped (ogy-5soj8)
    elif mutation == "removed-patch":
        assert "decision/no-follow-up#options/handle/decision/new" in plain  # its own new entry is still checked
    else:
        assert "C1 " in plain
        assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
        assert "C1 " in capsys.readouterr().out
