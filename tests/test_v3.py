"""Read-only v3 checker acceptance scenarios (ogy-rhpn, slice 1)."""

import runpy
import shutil
import sys
from pathlib import Path

import any_yaml
import pytest

from ogy.v3.cli import run
from ogy.v3.snapshot import load

FIXTURES = Path(__file__).parent / "fixtures" / "v3"
SOL = Path(__file__).parents[1] / "evals/T1-capture/sol/entries"


def test_delegate_capture_exposes_eventual_result_and_timing(capsys):
    assert run(["check", str(SOL)]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert {tuple(line.split()[:2]) for line in lines} == {
        (check, f"flow/{flow}#steps/spawn") for check in ("C5d", "C5f") for flow in ("launch", "resume")
    }


@pytest.mark.parametrize("command", [[], ["check", str(FIXTURES / "pet-shop")], ["show", "flow/launch"]])
def test_help_and_unknown_flags_are_read_only(command, capsys):
    with pytest.raises(SystemExit) as exited:
        run([*command, "--help"])
    assert exited.value.code == 0
    assert "usage:" in capsys.readouterr().out
    with pytest.raises(SystemExit) as exited:
        run([*(command or ["check", str(FIXTURES / "pet-shop")]), "--nonexistent"])
    assert exited.value.code == 2
    assert "unrecognized arguments: --nonexistent" in capsys.readouterr().err


@pytest.mark.parametrize("fixture", ["pet-shop", "delegate-handled"])
def test_complete_flow_is_ready(fixture, capsys):
    assert run(["check", str(FIXTURES / fixture), "--ready", "flow/launch"]) == 0
    assert "ready" in capsys.readouterr().out


def test_detached_call_without_handling_is_incomplete(capsys):
    assert run(["check", str(FIXTURES / "delegate-missing")]) == 1
    lines = capsys.readouterr().out
    assert "C5d flow/launch#steps/spawn" in lines
    assert "C5f flow/launch#steps/spawn" in lines


def test_new_remote_completion_reopens_ready_caller(tmp_path, capsys):
    shutil.copytree(FIXTURES / "delegate-handled", tmp_path, dirs_exist_ok=True)
    args = ["check", str(tmp_path), "--ready", "flow/launch"]
    assert run(args) == 0
    capsys.readouterr()
    worker = tmp_path / "flow/worker.yml"
    entry = load(tmp_path).entries["flow/worker"]
    data = entry.data
    outcomes = entry.records("steps")[0].data["outcomes"]
    assert isinstance(outcomes, list)
    outcomes.insert(
        0,
        {
            "id": "cancelled",
            "label": "Cancelled",
            "when": {"text": "Cancelled externally"},
            "to": {"complete": "Cancelled report"},
        },
    )
    worker.write_text(any_yaml.dump(data))
    assert run(args) == 1
    assert "flow/worker#outcomes/work/cancelled" in capsys.readouterr().out


@pytest.mark.parametrize(
    "content",
    [
        "id: broken\nkind: flow\narea: shop\nsays: Broken\nextra: true\n",
        "id: broken\nkind: flow\narea: shop\nsays: Broken\nsteps: wrong\n",
        "id: broken\nid: repeated\n",
        "[not, an, entry]",
    ],
)
def test_malformed_entry_is_refused_per_file(tmp_path, capsys, content):
    path = tmp_path / "flow/broken.yml"
    path.parent.mkdir()
    path.write_text(content)
    assert run(["check", str(tmp_path)]) == 3
    output = capsys.readouterr().out
    assert "R1" in output and str(path) in output


def test_show_reads_entry(capsys):
    assert run(["show", "flow/launch", str(FIXTURES / "delegate-handled")]) == 0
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
def test_declared_obligations_are_checked(tmp_path, capsys, *, fixture, file, old, new, check):
    shutil.copytree(FIXTURES / fixture, tmp_path, dirs_exist_ok=True)
    path = tmp_path / file
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new, 1))
    assert run(["check", str(tmp_path)]) == 1
    assert any(line.startswith(check + " ") for line in capsys.readouterr().out.splitlines())


def test_hints_do_not_block_readiness(tmp_path, capsys):
    shutil.copytree(FIXTURES / "pet-shop", tmp_path, dirs_exist_ok=True)
    path = tmp_path / "flow/launch.yml"
    path.write_text("\n".join(line for line in path.read_text().splitlines() if "via:" not in line))
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 0
    assert "C5h" in capsys.readouterr().out


def test_readiness_excludes_unrelated_caller_obligations(capsys):
    assert run(["check", str(FIXTURES / "delegate-missing"), "--ready", "flow/worker"]) == 0
    assert capsys.readouterr().out == "ready\n"


@pytest.mark.parametrize("mutation", ["duplicate", "wrong-path", "patch-type", "nested-field", "destination"])
def test_nested_shape_and_identity_faults_are_refused(tmp_path, capsys, mutation):
    shutil.copytree(FIXTURES / "pet-shop", tmp_path, dirs_exist_ok=True)
    flow = tmp_path / "flow/launch.yml"
    decision = tmp_path / "decision/hold-policy.yml"
    if mutation == "duplicate":
        flow.write_text(flow.read_text().replace("id: wait", "id: reserve"))
    elif mutation == "wrong-path":
        flow.rename(tmp_path / "flow/renamed.yml")
    elif mutation == "patch-type":
        decision.write_text(decision.read_text().replace("value: 3", "value: {bad: shape}"))
    elif mutation == "nested-field":
        flow.write_text(flow.read_text().replace("who: actor/clerk", "unknown-field: actor/clerk"))
    else:
        flow.write_text(flow.read_text().replace("complete: Adopted", "complete: Adopted\n      actor: actor/clerk"))
    assert run(["check", str(tmp_path)]) == 3
    assert "R1" in capsys.readouterr().out


def test_read_commands_leave_inputs_unchanged(tmp_path, capsys):
    shutil.copytree(FIXTURES / "delegate-handled", tmp_path, dirs_exist_ok=True)
    before = {path.relative_to(tmp_path): path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}
    assert run(["check", str(tmp_path)]) == 0
    assert run(["show", "flow/launch", str(tmp_path)]) == 0
    capsys.readouterr()
    assert {path.relative_to(tmp_path): path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()} == before


def test_ready_follows_receiving_flow_and_its_missing_continuation(tmp_path, capsys):
    shutil.copytree(FIXTURES / "delegate-handled", tmp_path, dirs_exist_ok=True)
    launch = tmp_path / "flow/launch.yml"
    launch.write_text(launch.read_text().replace("step: flow/launch#steps/handle-report", "flow: flow/receiver"))
    receiver = tmp_path / "flow/receiver.yml"
    receiver.write_text(
        any_yaml.dump(
            {
                "id": "receiver",
                "kind": "flow",
                "area": "shop",
                "says": "Attach the report.",
                "steps": [{"id": "attach", "who": "actor/service", "does": "Correlate request and report."}],
            }
        )
    )
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 1
    assert "C5c flow/receiver#steps/attach" in capsys.readouterr().out


@pytest.mark.parametrize("waits", ["true", "false"])
def test_waiting_and_detached_calls_both_owe_result_handling(tmp_path, capsys, waits):
    shutil.copytree(FIXTURES / "delegate-missing", tmp_path, dirs_exist_ok=True)
    launch = tmp_path / "flow/launch.yml"
    launch.write_text(launch.read_text().replace("waits: false", "waits: " + waits))
    assert run(["check", str(tmp_path)]) == 1
    output = capsys.readouterr().out
    assert "C5d flow/launch#steps/spawn" in output and "C5f flow/launch#steps/spawn" in output


def test_actor_recipient_has_unknown_success_even_with_failure_and_silence_handlers(tmp_path, capsys):
    shutil.copytree(FIXTURES / "delegate-handled", tmp_path, dirs_exist_ok=True)
    launch = tmp_path / "flow/launch.yml"
    launch.write_text(launch.read_text().replace("to: flow/worker", "to: actor/service"))
    assert run(["check", str(tmp_path)]) == 1
    assert "declare known results for actor/service" in capsys.readouterr().out


def test_closed_cycle_requires_completion_or_designed_continuing_responsibility(tmp_path, capsys):
    shutil.copytree(FIXTURES / "delegate-handled", tmp_path, dirs_exist_ok=True)
    worker = tmp_path / "flow/worker.yml"
    worker.write_text(worker.read_text().replace("complete: Report available.", "step: flow/worker#steps/work"))
    assert run(["check", str(tmp_path), "--ready", "flow/worker"]) == 1
    assert "C5c flow/worker#steps/work closed continuation" in capsys.readouterr().out


def test_state_move_cannot_cross_term_owners(tmp_path, capsys):
    shutil.copytree(FIXTURES / "pet-shop", tmp_path, dirs_exist_ok=True)
    animal = tmp_path / "term/animal.yml"
    (tmp_path / "term/other.yml").write_text(animal.read_text().replace("id: animal", "id: other"))
    flow = tmp_path / "flow/launch.yml"
    flow.write_text(flow.read_text().replace("to: term/animal#states/reserved", "to: term/other#states/reserved"))
    assert run(["check", str(tmp_path)]) == 1
    assert "move states must have the same term owner" in capsys.readouterr().out


def test_module_entry_point_help(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["ogy3", "--help"])
    with pytest.raises(SystemExit) as exited:
        runpy.run_module("ogy.v3", run_name="__main__")
    assert exited.value.code == 0
    assert "Read-only v3" in capsys.readouterr().out


def test_missing_semantic_descriptions_remain_incomplete_drafts(tmp_path, capsys):
    path = tmp_path / "flow/draft.yml"
    path.parent.mkdir()
    path.write_text("id: draft\nkind: flow\narea: unknown\n")
    assert run(["check", str(tmp_path)]) == 1
    output = capsys.readouterr().out
    assert "C5a flow/draft describe the flow result" in output
    assert "R1" not in output


@pytest.mark.parametrize("initiated", [False, True])
def test_event_and_call_cycles_need_an_outside_initiator(tmp_path, capsys, initiated):
    shutil.copytree(FIXTURES / "delegate-handled", tmp_path, dirs_exist_ok=True)
    path = tmp_path / "flow/launch.yml"
    data = load(tmp_path).entries["flow/launch"].data
    data["entries"] = [{"id": "loop", "kind": "event", "source": "flow/launch#outcomes/spawn/ack"}]
    if initiated:
        data["entries"].append({"id": "outside", "kind": "start", "source": "actor/service"})
    path.write_text(any_yaml.dump(data))
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == (0 if initiated else 1)
    assert ("C5a flow/launch" in capsys.readouterr().out) is not initiated


def test_detached_ack_must_be_immediate(tmp_path, capsys):
    shutil.copytree(FIXTURES / "delegate-handled", tmp_path, dirs_exist_ok=True)
    path = tmp_path / "flow/launch.yml"
    path.write_text(path.read_text().replace("id: ack", "id: ack\n    after: parameter/deadline"))
    assert run(["check", str(tmp_path)]) == 1
    assert "C5c flow/launch#steps/spawn detached call needs an immediate continuation" in capsys.readouterr().out


@pytest.mark.parametrize("invalid", ["false", "true", "[]", "[3]", "unknown", "''"])
def test_silence_duration_requires_a_known_scalar(tmp_path, capsys, invalid):
    shutil.copytree(FIXTURES / "delegate-handled", tmp_path, dirs_exist_ok=True)
    path = tmp_path / "parameter/deadline.yml"
    path.write_text(path.read_text().replace("value: 3", "value: " + invalid))
    assert run(["check", str(tmp_path)]) == 1
    assert "C5f flow/launch#steps/spawn" in capsys.readouterr().out


@pytest.mark.parametrize("malformed", [False, True])
def test_readiness_scopes_links_but_refuses_a_malformed_base(tmp_path, capsys, malformed):
    shutil.copytree(FIXTURES / "delegate-handled", tmp_path, dirs_exist_ok=True)
    path = tmp_path / "decision/unrelated.yml"
    path.parent.mkdir()
    path.write_text("id: unrelated\nkind: decision\narea: shop\napplies_to: [flow/missing]\n")
    if malformed:
        path.write_text(path.read_text() + "typo: null\n")
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == (3 if malformed else 0)
    output = capsys.readouterr().out
    assert ("R1" in output) if malformed else output.endswith("ready\n")


def test_unknown_null_patch_field_is_refused(tmp_path, capsys):
    shutil.copytree(FIXTURES / "pet-shop", tmp_path, dirs_exist_ok=True)
    path = tmp_path / "decision/hold-policy.yml"
    path.write_text(path.read_text().replace("value: 3", "value: 3\n      typo: null"))
    assert run(["check", str(tmp_path)]) == 3
    assert "typo: unknown field" in capsys.readouterr().out


@pytest.mark.parametrize(
    "command",
    [
        ["check", str(FIXTURES / "pet-shop"), "--rea", "flow/launch"],
        ["--hel", "check", str(FIXTURES / "pet-shop")],
        ["show", "flow/launch", "--hel"],
    ],
)
def test_flag_abbreviations_are_refused(command, capsys):
    with pytest.raises(SystemExit) as exited:
        run(command)
    assert exited.value.code == 2
    assert "unrecognized arguments:" in capsys.readouterr().err


@pytest.mark.parametrize("missing", [False, True])
def test_option_links_resolve_creations_in_the_same_option_only(tmp_path, capsys, missing):
    shutil.copytree(FIXTURES / "pet-shop", tmp_path, dirs_exist_ok=True)
    data = load(tmp_path).entries["decision/hold-policy"].data
    data["options"] = [
        {
            "id": "create",
            "sets": {
                "actor/new": {"nature": "program"},
                "term/animal": {"facts": {"provided": {"says": "Provided externally.", "source": "actor/new"}}},
            },
        }
    ]
    if missing:
        data["options"] = [
            {"id": "create", "sets": {"actor/new": {"nature": "program"}}},
            {"id": "separate", "sets": {"term/animal": {"facts": {"provided": {"source": "actor/new"}}}}},
        ]
    data["proposal"] = {"chose": "create"}
    (tmp_path / "decision/hold-policy.yml").write_text(any_yaml.dump(data))
    assert run(["check", str(tmp_path)]) == int(missing)
    assert ("target actor/new" in capsys.readouterr().out) is missing


def test_proposal_must_pick_an_existing_option(tmp_path, capsys):
    shutil.copytree(FIXTURES / "pet-shop", tmp_path, dirs_exist_ok=True)
    path = tmp_path / "decision/hold-policy.yml"
    path.write_text(path.read_text().replace("chose: short", "chose: absent"))
    assert run(["check", str(tmp_path)]) == 1
    assert "proposal picks missing option absent" in capsys.readouterr().out


def gap_fixture(tmp_path, variant="accepted"):
    shutil.copytree(FIXTURES / "delegate-missing", tmp_path, dirs_exist_ok=True)
    (tmp_path / "decision").mkdir()
    path = tmp_path / "decision/no-follow-up.yml"
    shutil.copyfile(FIXTURES / "gap-decisions/accepted.yml", path)
    decision = load(tmp_path).entries["decision/no-follow-up"]
    acceptance = decision.records("options")[0].records("accepts")[0]
    if variant == "unanswered":
        decision.data.pop("answer")
        decision.data["proposal"] = {"chose": "accept"}
    elif variant == "rejected":
        decision.child("answer").data["chose"] = "handle"
    elif variant == "handling-only":
        acceptance.data["obligations"] = [item.data for item in acceptance.records("obligations")[:-1]]
    elif variant == "timing-only":
        acceptance.data["obligations"] = [{"kind": "timing", "result": "silence"}]
    path.write_text(any_yaml.dump(decision.data))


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
def test_bounded_gap_acceptance(tmp_path, capsys, variant, accepted):
    """Given a reviewed call, only obligations accepted by its answer cease blocking readiness (ogy-w4pr)."""
    gap_fixture(tmp_path, variant)
    before = {path: path.read_bytes() for path in tmp_path.rglob("*.yml")}
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == int(variant != "accepted")
    lines = capsys.readouterr().out.splitlines()
    assert lines == sorted(gap_lines(accepted)) + (["ready"] if variant == "accepted" else [])
    assert {path: path.read_bytes() for path in tmp_path.rglob("*.yml")} == before


def test_new_completion_is_outside_reviewed_gap(tmp_path, capsys):
    """Given accepted gaps, a later worker completion still blocks the caller (ogy-w4pr)."""
    gap_fixture(tmp_path)
    shutil.copyfile(FIXTURES / "gap-decisions/new-worker.yml", tmp_path / "flow/worker.yml")
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert sorted(lines) == sorted(
        gap_lines(GAP_OBLIGATIONS)
        | {"C5d flow/launch#steps/spawn declare handling action and continuation for flow/worker#outcomes/work/cancelled"}
    )


@pytest.mark.parametrize("change", ["call", "result", "other-call", "missing-option"])
def test_gap_acceptance_is_bound_to_reviewed_meaning(tmp_path, capsys, change):
    """A changed call, result, identity or invalid selection cannot inherit an exception (ogy-w4pr)."""
    gap_fixture(tmp_path)
    if change in {"call", "other-call"}:
        path = tmp_path / "flow/launch.yml"
        old, new = ("does: Launch work.", "does: Launch different work.") if change == "call" else ("id: spawn", "id: another")
    elif change == "result":
        path = tmp_path / "flow/worker.yml"
        old, new = "Report available.", "Partial report available."
    else:
        path = tmp_path / "decision/no-follow-up.yml"
        old, new = "chose: accept", "chose: absent"
    path.write_text(path.read_text().replace(old, new))
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 1
    lines = capsys.readouterr().out.splitlines()
    accepted = ("failure", "silence", "timing") if change == "result" else ()
    subject = "flow/launch#steps/another" if change == "other-call" else "flow/launch#steps/spawn"
    assert {line for line in lines if line.startswith(("C5d ", "C5f "))} == gap_lines(accepted, subject)


def test_ready_includes_granting_decision_integrity(tmp_path, capsys):
    """A broken reference in the granting decision blocks its caller's claim (ogy-w4pr)."""
    gap_fixture(tmp_path)
    path = tmp_path / "decision/no-follow-up.yml"
    data = load(tmp_path).entries["decision/no-follow-up"].data
    data["applies_to"] = ["flow/launch#steps/gone"]
    path.write_text(any_yaml.dump(data))
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 1
    assert "C1 decision/no-follow-up target flow/launch#steps/gone must resolve" in capsys.readouterr().out


@pytest.mark.parametrize("recipient", [None, "unknown", "", "flow/missing"])
def test_unidentified_recipient_cannot_be_accepted(tmp_path, capsys, recipient):
    """Even an exact reviewed call cannot excuse an unidentified recipient (ogy-w4pr)."""
    gap_fixture(tmp_path)
    snapshot = load(tmp_path)
    step = snapshot.entries["flow/launch"].records("steps")[0]
    step.data.pop("to")
    if recipient is not None:
        step.data["to"] = recipient
    step.data["mode"] = "call"
    decision = snapshot.entries["decision/no-follow-up"]
    acceptance = decision.records("options")[0].records("accepts")[0]
    acceptance.data["reviewed"] = step.data
    acceptance.data["obligations"] = [{"kind": "handling", "result": result} for result in ("failure", "silence")] + [
        {"kind": "description", "result": "results"},
        {"kind": "timing", "result": "silence"},
    ]
    (tmp_path / "flow/launch.yml").write_text(any_yaml.dump(snapshot.entries["flow/launch"].data))
    (tmp_path / "decision/no-follow-up.yml").write_text(any_yaml.dump(decision.data))
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 1
    lines = capsys.readouterr().out.splitlines()
    expected = gap_lines() - {"C5d flow/launch#steps/spawn declare handling action and continuation for flow/worker#outcomes/work/report"}
    expected.add(
        f"C5d flow/launch#steps/spawn declare known results for {recipient if recipient is not None else 'unknown'}; "
        "recipient alone leaves success handling owed"
    )
    assert {line for line in lines if line.startswith(("C5d ", "C5f "))} == expected


def test_completion_handling_does_not_accept_missing_description(tmp_path, capsys):
    """Handling and description of the same reviewed completion are separate obligations (ogy-w4pr)."""
    gap_fixture(tmp_path)
    snapshot = load(tmp_path)
    report = snapshot.entries["flow/worker"].records("steps")[0].records("outcomes")[0]
    report.child("to").data["complete"] = "unknown"
    decision = snapshot.entries["decision/no-follow-up"]
    obligation = decision.records("options")[0].records("accepts")[0].records("obligations")[0]
    obligation.data["reviewed"] = report.data
    (tmp_path / "flow/worker.yml").write_text(any_yaml.dump(snapshot.entries["flow/worker"].data))
    (tmp_path / "decision/no-follow-up.yml").write_text(any_yaml.dump(decision.data))
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 1
    description = "C5d flow/launch#steps/spawn declare known result description for flow/worker#outcomes/work/report"
    assert {line for line in capsys.readouterr().out.splitlines() if line.startswith(("C5d ", "C5f "))} == (
        gap_lines(GAP_OBLIGATIONS) | {description}
    )
    acceptance = decision.records("options")[0].records("accepts")[0]
    acceptance.data["obligations"] = [
        *[item.data for item in acceptance.records("obligations")],
        {"kind": "description", "result": "flow/worker#outcomes/work/report", "reviewed": report.data},
    ]
    (tmp_path / "decision/no-follow-up.yml").write_text(any_yaml.dump(decision.data))
    # The worker's independent C5c still blocks; both caller obligations are now accepted.
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 1
    assert {line for line in capsys.readouterr().out.splitlines() if line.startswith(("C5d ", "C5f "))} == (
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
def test_invalid_obligation_kind_result_is_refused(tmp_path, capsys, kind, result):
    """An impossible timing/result combination is refused at load (ogy-w4pr)."""
    gap_fixture(tmp_path)
    decision = load(tmp_path).entries["decision/no-follow-up"]
    decision.records("options")[0].records("accepts")[0].data["obligations"] = [{"kind": kind, "result": result}]
    (tmp_path / "decision/no-follow-up.yml").write_text(any_yaml.dump(decision.data))
    assert run(["check", str(tmp_path)]) == 3
    assert "R1" in capsys.readouterr().out


def test_gap_acceptance_does_not_cross_qualified_calls(tmp_path, capsys):
    """Identical spawn steps in different flows cannot share a bounded exception (ogy-w4pr)."""
    gap_fixture(tmp_path)
    shutil.copyfile(FIXTURES / "gap-decisions/resume.yml", tmp_path / "flow/resume.yml")
    snapshot = load(tmp_path)
    assert snapshot.entries["flow/launch"].records("steps")[0] == snapshot.entries["flow/resume"].records("steps")[0]
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 0
    assert capsys.readouterr().out.splitlines() == [*sorted(gap_lines(GAP_OBLIGATIONS)), "ready"]
    assert run(["check", str(tmp_path), "--ready", "flow/resume"]) == 1
    assert capsys.readouterr().out.splitlines() == sorted(gap_lines(subject="flow/resume#steps/spawn"))


@pytest.mark.parametrize("variant", ["accepted", "unanswered", "rejected", "handling-only", "timing-only"])
@pytest.mark.parametrize(
    "mutation", ["uses", "created-outcome", "unchosen-reference", "patch-reference", "decision-chain", "flow-structure"]
)
def test_granting_closure_findings_block_readiness(tmp_path, capsys, variant, mutation):
    """Every new plain-check finding in a granting closure blocks the claim (ogy-w4pr)."""
    gap_fixture(tmp_path, variant)
    run(["check", str(tmp_path)])
    baseline = set(capsys.readouterr().out.splitlines())
    snapshot = load(tmp_path)
    decision = snapshot.entries["decision/no-follow-up"]
    deadline = snapshot.entries["parameter/deadline"]
    if mutation == "uses":
        decision.data["uses"] = ["parameter/deadline"]
        deadline.data["area"] = "missing"
    elif mutation == "created-outcome":
        decision.records("options")[1].data["sets"] = {
            "flow/extra": {
                "area": "shop",
                "steps": [{"id": "s", "who": "actor/service", "outcomes": [{"id": "o", "to": {"step": "flow/extra#steps/gone"}}]}],
            }
        }
    elif mutation == "unchosen-reference":
        decision.records("options")[1].data["defers"] = ["parameter/deadline"]
        deadline.data["area"] = "missing"
    elif mutation == "patch-reference":
        decision.records("options")[0].data["sets"] = {"decision/extra": {"uses": ["parameter/deadline"]}}
        deadline.data["area"] = "missing"
    elif mutation == "flow-structure":
        decision.records("options")[1].data["defers"] = ["flow/extra"]
        (tmp_path / "flow/extra.yml").write_text(any_yaml.dump({"id": "extra", "kind": "flow", "area": "shop"}))
    else:
        decision.data["because"] = ["decision/other"]
        other = {
            "id": "other",
            "kind": "decision",
            "area": "shop",
            "because": ["decision/no-follow-up"],
            "uses": ["parameter/deadline"],
        }
        (tmp_path / "decision/other.yml").write_text(any_yaml.dump(other))
        deadline.data["area"] = "missing"
    (tmp_path / "decision/no-follow-up.yml").write_text(any_yaml.dump(decision.data))
    (tmp_path / "parameter/deadline.yml").write_text(any_yaml.dump(deadline.data))
    assert run(["check", str(tmp_path)]) == 1
    added = set(capsys.readouterr().out.splitlines()) - baseline
    assert added and all(line.startswith("C5a " if mutation == "flow-structure" else "C1 ") for line in added)
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 1
    lines = set(capsys.readouterr().out.splitlines())
    assert "ready" not in lines
    if variant in {"accepted", "handling-only", "timing-only"}:
        assert added <= lines
