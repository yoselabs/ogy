"""Selected trusted execution scenarios (ogy-zq78)."""

import json
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import any_yaml
import pytest
from git_porcelain import Sha, Tree, blob_sha
from stream_proc import Captured, alive, proc_start

from ogy.v3 import cli, execution
from ogy.v3 import git_reader as reader
from ogy.v3.cli import check
from ogy.v3.evidence import bindings
from ogy.v3.execution import execute
from ogy.v3.model import EvidenceClaim, RecordedEvidence, validate_entry
from ogy.v3.snapshot import load, read_context


def revision_tree(files, sha):
    modes = {name: ("100755" if not name.endswith(".yml") else "100644", blob_sha(data)) for name, data in files.items()}
    return Tree(sha, lambda: modes, files.get)


@pytest.fixture
def shop_revision(tmp_path, monkeypatch):
    """A revision reader fixture never mutates Git; every executable belongs to tmp_path."""
    runner = tmp_path / "expiry-boundary"
    runner.write_text(
        f"#!{sys.executable} -I\n"
        "import json, os, pathlib, sys\n"
        "data = json.load(sys.stdin)\n"
        "assert 'SECRET_TOKEN' not in os.environ\n"
        # uv's relocatable interpreter adds LD_LIBRARY_PATH on startup, after launch.
        "assert set(os.environ) <= {'HOME', 'TMPDIR', 'LANG', 'LC_CTYPE', 'LD_LIBRARY_PATH'}, sorted(os.environ)\n"
        f"assert pathlib.Path.cwd() != pathlib.Path({str(tmp_path)!r})\n"
        "pathlib.Path('changed-by-runner').write_text('temporary only')\n"
        "assert data['bindings']['host']['value'] == 5\n"
        "assert data['bindings']['runner'] == 'expiry-boundary'\n"
    )
    files = {
        "base.yml": any_yaml.dump(
            {
                "format": "ogy-v3",
                "constitution": "area/constitution",
                "trusted_runners": {"expiry-boundary": {"path": runner.name, "timeout": 1}},
            }
        ).encode(),
        "entries/parameter/hold.yml": any_yaml.dump(
            {
                "kind": "parameter",
                "id": "hold",
                "area": "shop",
                "value": 5,
                "verify": [{"runner": "expiry-boundary"}],
            }
        ).encode(),
        runner.name: runner.read_bytes(),
    }
    tree = revision_tree(files, Sha("a" * 40))

    class Repository:
        def __init__(self, path, *, ambient, env):
            assert env == {"GIT_NO_REPLACE_OBJECTS": "1"}

        def run(self, cwd, *args, pin):
            return SimpleNamespace(out=str(tmp_path))

        def commit(self, revision):
            return tree.sha

        def tree(self, revision):
            return tree

        def read_regular_many(self, revision, paths):
            assert revision == str(tree.sha)
            return {path: files.get(path) for path in paths}

    monkeypatch.setattr(reader, "RealRepo", Repository)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SECRET_TOKEN", "fixture-secret")
    snapshot = load(tmp_path / "entries", revision="saved")
    assert not snapshot.errors
    return snapshot, files, tree


@pytest.mark.parametrize("mode,expected", [("pass", "pass"), ("fail", "fail"), ("timeout", "unavailable"), ("missing", "unavailable")])
def test_explicit_shop_adapter_reports_bound_results(shop_revision, tmp_path, mode, expected):
    """Given trusted five-day expiry, explicitly run its revision adapter in isolation."""
    snapshot, files, tree = shop_revision
    if mode == "fail":
        files["expiry-boundary"] += b"sys.exit(1)\n"
    elif mode == "timeout":
        files["expiry-boundary"] += b"while True: pass\n"
    elif mode == "missing":
        files.pop("expiry-boundary")
    snapshot.execution_tree = revision_tree(files, tree.sha)
    outcome = execute(snapshot, "parameter/hold", 0)
    assert outcome.claim.recorded is not None
    assert outcome.claim.recorded.result == expected, outcome.reason
    assert outcome.claim.recorded.bindings.text("code") == str(tree.sha)
    assert not (tmp_path / "changed-by-runner").exists()
    checked = replace(snapshot, evidence_claims=(outcome.claim,), requested_contracts=(("parameter/hold", 0),))
    assert any(f.check == "V1b" for f in check(checked)) == (expected != "pass")


def test_untrusted_contract_never_launches(shop_revision, monkeypatch):
    snapshot, _, _ = shop_revision
    snapshot.context = replace(snapshot.context, trusted_runners=())
    monkeypatch.setattr("ogy.v3.execution.capture", lambda *a, **kw: pytest.fail("untrusted launch"))
    outcome = execute(snapshot, "parameter/hold", 0)
    assert outcome.claim.recorded is not None
    assert outcome.claim.recorded.result == "not-run"
    checked = replace(snapshot, requested_contracts=(("parameter/hold", 0),), evidence_claims=(outcome.claim,))
    finding = next(f for f in check(checked) if f.check == "V1b")
    assert finding.responsible_party == "owner"
    assert finding.field_path == "verify[0].runner"


@pytest.mark.parametrize("flags", [[], ["--ready", "flow/missing"], ["--help"]])
def test_plain_ready_and_help_never_launch(shop_revision, monkeypatch, capsys, flags):
    snapshot, _, _ = shop_revision
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    monkeypatch.setattr("ogy.v3.execution.capture", lambda *a, **kw: pytest.fail("implicit launch"))
    try:
        cli.run(["check", "entries", *flags])
    except SystemExit as result:
        assert result.code == 0 and flags == ["--help"]


def test_cli_shows_temporary_evidence_record(shop_revision, monkeypatch, capsys):
    snapshot, _, _ = shop_revision
    snapshot.evidence_claims = (EvidenceClaim("parameter/hold", 0, RecordedEvidence(bindings(snapshot, "parameter/hold", 0), "fail")),)
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    cli.run(["check", "entries", "--run", "parameter/hold#verify/0"])
    output = capsys.readouterr().out
    record = json.loads(next(line for line in output.splitlines() if line.startswith('{"host"')))
    assert record["recorded"]["result"] == "pass"
    assert record["recorded"]["bindings"]["code"] == "a" * 40
    assert record["scope"] == "Run exit only; detached descendants are not tracked."
    assert "V1b" not in output


@pytest.mark.parametrize("second", ["parameter/hold#verify/0", "parameter/other#verify/0"])
@pytest.mark.parametrize("equals", [(False, False), (False, True), (True, False), (True, True)])
def test_repeated_run_is_usage_error_before_execution(monkeypatch, capsys, second, equals):
    """ogy-zq78: repeated selections must be refused before loading or executing."""
    monkeypatch.setattr(cli, "load", lambda *a, **kw: pytest.fail("repeated --run loaded a snapshot"))
    monkeypatch.setattr(cli, "execute", lambda *a, **kw: pytest.fail("repeated --run executed"))
    flags = []
    for selection, joined in zip(("parameter/hold#verify/0", second), equals, strict=True):
        flags.extend([f"--run={selection}"] if joined else ["--run", selection])
    with pytest.raises(SystemExit) as result:
        cli.run(["check", "entries", *flags])
    assert result.value.code == 2
    assert "--run may only be specified once" in capsys.readouterr().err


@pytest.mark.parametrize(
    "selection", ["parameter/hold", "parameter/hold#verify/-1", "parameter/hold#verify/1", "parameter/missing#verify/0"]
)
def test_invalid_selection_is_usage_error_without_launch(shop_revision, monkeypatch, selection):
    snapshot, _, _ = shop_revision
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    monkeypatch.setattr("ogy.v3.execution.capture", lambda *a, **kw: pytest.fail("invalid launch"))
    with pytest.raises(SystemExit) as result:
        cli.run(["check", "entries", "--run", selection])
    assert result.value.code == 2


def test_launch_environment_is_strict_and_evaluated_runner_ignores_worktree(shop_revision, tmp_path, monkeypatch):
    snapshot, _, _ = shop_revision
    (tmp_path / "expiry-boundary").write_text("must never execute the working copy")
    (tmp_path / "base.yml").write_text("trusted_runners: forged")
    real_capture = execution.capture

    def launch(argv, **kwargs):
        assert set(kwargs["env"]) == {"HOME", "TMPDIR", "LANG"}
        assert Path(kwargs["cwd"]).is_relative_to(Path(kwargs["env"]["TMPDIR"]))
        return real_capture(argv, **kwargs)

    monkeypatch.setattr(execution, "capture", launch)
    recorded = execute(snapshot, "parameter/hold", 0).claim.recorded
    assert recorded is not None and recorded.result == "pass"


@pytest.mark.parametrize("mode", ["working-copy", "missing-tree", "wrong-tree", "unknown-input"])
def test_unavailable_binding_never_launches(shop_revision, monkeypatch, mode):
    snapshot, _, _ = shop_revision
    if mode == "working-copy":
        snapshot.context = replace(snapshot.context, revision=".")
    elif mode == "missing-tree":
        snapshot.execution_tree = None
    elif mode == "wrong-tree":
        snapshot.context = replace(snapshot.context, revision="c" * 40)
    else:
        snapshot.entries["parameter/hold"].records("verify")[0].write("inputs", ["parameter/absent"])
    monkeypatch.setattr("ogy.v3.execution.capture", lambda *a, **kw: pytest.fail("unavailable launch"))
    recorded = execute(snapshot, "parameter/hold", 0).claim.recorded
    assert recorded is not None and recorded.result == "unavailable"


@pytest.mark.parametrize("name,mode", [("linked", "120000"), ("submodule", "160000"), ("../escape", "100644"), (".env", "100644")])
def test_unsafe_tree_is_refused_before_blob_reads(shop_revision, monkeypatch, name, mode):
    snapshot, files, tree = shop_revision
    modes = {**tree.files, name: (mode, Sha("d" * 40))}
    files[name] = b"must not read"
    snapshot.execution_tree = Tree(tree.sha, lambda: modes, lambda *a: pytest.fail("unsafe tree read"))
    monkeypatch.setattr("ogy.v3.execution.capture", lambda *a, **kw: pytest.fail("unsafe launch"))
    recorded = execute(snapshot, "parameter/hold", 0).claim.recorded
    assert recorded is not None and recorded.result == "unavailable"


@pytest.mark.parametrize("flags", [["--ru", "x"], ["--runner", "x"]])
def test_execution_flags_are_exact(shop_revision, monkeypatch, flags):
    monkeypatch.setattr("ogy.v3.execution.capture", lambda *a, **kw: pytest.fail("invalid launch"))
    with pytest.raises(SystemExit) as result:
        cli.run(["check", "entries", *flags])
    assert result.value.code == 2


@pytest.mark.parametrize(
    "result,stale", [("pass", False), ("pass", True), ("fail", False), ("not-run", False), ("unavailable", False), (None, False)]
)
def test_success_request_uses_freshness_without_running(shop_revision, monkeypatch, result, stale):
    snapshot, _, _ = shop_revision
    recorded = None if result is None else RecordedEvidence(bindings(snapshot, "parameter/hold", 0), result)
    snapshot.evidence_claims = (EvidenceClaim("parameter/hold", 0, recorded),)
    snapshot.requested_contracts = (("parameter/hold", 0),)
    if stale:
        snapshot.entries["parameter/hold"].write("value", 3)
    monkeypatch.setattr(execution, "capture", lambda *a, **kw: pytest.fail("check launched"))
    findings = [finding for finding in check(snapshot) if finding.check == "V1b"]
    assert bool(findings) == (stale or result != "pass")
    if findings:
        assert findings[0].responsible_party == "agent"
        assert findings[0].occurrence == ("verify", 0, "evidence", "result")


def test_projected_policy_fails_success_without_reexecuting_parent(shop_revision, monkeypatch):
    snapshot, _, _ = shop_revision
    snapshot.evidence_claims = (EvidenceClaim("parameter/hold", 0, RecordedEvidence(bindings(snapshot, "parameter/hold", 0), "pass")),)
    snapshot.requested_contracts = (("parameter/hold", 0),)
    snapshot.add(
        validate_entry(
            {
                "kind": "decision",
                "id": "expiry",
                "area": "shop",
                "options": [{"id": "three", "sets": {"parameter/hold": {"value": 3}}}],
            }
        )
    )
    monkeypatch.setattr(execution, "capture", lambda *a, **kw: pytest.fail("projection launched"))
    findings = [finding for finding in check(snapshot) if finding.check == "V1b"]
    assert len(findings) == 1
    assert findings[0].subject == "decision/expiry#options/three/parameter/hold"
    assert snapshot.entries["parameter/hold"].value("value") == 5


@pytest.mark.parametrize(
    "runners",
    [
        None,
        [],
        {"": {}},
        {"expiry": {"path": "../outside", "timeout": 1}},
        {"expiry": {"path": "/outside", "timeout": 1}},
        {"expiry": {"path": "tool", "timeout": True}},
        {"expiry": {"path": "tool", "timeout": 0}},
        {"expiry": {"path": "tool", "timeout": float("inf")}},
        {"expiry": {"path": "tool", "timeout": 1, "extra": True}},
    ],
)
def test_trust_configuration_fails_closed(runners):
    content = any_yaml.dump({"format": "ogy-v3", "constitution": "area/constitution", "trusted_runners": runners}).encode()
    with pytest.raises(ValueError):
        read_context(content, "a" * 40)


@pytest.mark.parametrize(
    "names",
    [
        ("Runner", "runner"),
        ("\u00e9", "e\u0301"),
        ("\u00c9", "e\u0301"),
        ("tools/Runner", "TOOLS/runner"),
        ("tools/one", "TOOLS/two"),
        ("Runner", "runner/child"),
        ("e\u0301/one", "\u00e9/two"),
    ],
)
def test_destination_collisions_refuse_before_copy_or_launch(shop_revision, tmp_path, monkeypatch, names):
    snapshot, _, tree = shop_revision
    runner = snapshot.context.trusted_runners[0]
    snapshot.context = replace(snapshot.context, trusted_runners=(replace(runner, path=names[0]),))
    modes = {**tree.files, **dict.fromkeys(names, ("100755", Sha("d" * 40)))}
    collision = Tree(tree.sha, lambda: modes, lambda *a: pytest.fail("collision blob read"))
    destination = tmp_path / "copy"
    with pytest.raises(ValueError, match="collision"):
        execution.materialize(collision, destination)
    assert not destination.exists()
    snapshot.execution_tree = collision
    monkeypatch.setattr(execution, "capture", lambda *a, **kw: pytest.fail("collision launch"))
    outcome = execute(snapshot, "parameter/hold", 0)
    assert outcome.claim.recorded is not None
    assert outcome.claim.recorded.result == "unavailable"
    assert "collision" in outcome.reason


@pytest.mark.parametrize("tampering", ["copy", "blob"])
def test_copied_runner_must_match_revision_blob(shop_revision, monkeypatch, tampering):
    snapshot, files, _ = shop_revision
    if tampering == "copy":
        materialize = execution.materialize

        def corrupt(tree, destination):
            materialize(tree, destination)
            (destination / "expiry-boundary").write_bytes(b"overwritten")

        monkeypatch.setattr(execution, "materialize", corrupt)
    else:
        files["expiry-boundary"] = b"not the revision blob"
    monkeypatch.setattr(execution, "capture", lambda *a, **kw: pytest.fail("mismatched runner launch"))
    outcome = execute(snapshot, "parameter/hold", 0)
    assert outcome.claim.recorded is not None
    assert outcome.claim.recorded.result == "unavailable"
    assert "blob" in outcome.reason


@pytest.mark.parametrize("exit_code", [0, 1])
@pytest.mark.parametrize("elapsed", [0.009, 0.010, 0.012])
def test_deadline_overrides_shelf_completed_exit(shop_revision, monkeypatch, exit_code, elapsed):
    snapshot, _, _ = shop_revision
    runner = snapshot.context.trusted_runners[0]
    snapshot.context = replace(snapshot.context, trusted_runners=(replace(runner, timeout=0.010),))
    ticks = iter((0.0, elapsed))
    monkeypatch.setattr(execution, "monotonic", lambda: next(ticks))
    monkeypatch.setattr(execution, "capture", lambda *a, **kw: Captured(exit_code, b"", b"", 0.001, timed_out=False))
    outcome = execute(snapshot, "parameter/hold", 0)
    expected = "unavailable" if elapsed >= 0.010 else ("pass" if exit_code == 0 else "fail")
    assert outcome.claim.recorded is not None
    assert outcome.claim.recorded.result == expected


@pytest.mark.parametrize("command", ["check", "show"])
@pytest.mark.parametrize("revision", [[], ["--rev", "saved"]])
@pytest.mark.parametrize("ready", [[], ["--ready", "flow/missing"], ["--ready="], ["--ready"], ["--ready", ""]])
@pytest.mark.parametrize("run_flags", [[], ["--run="], ["--run"], ["--run", "parameter/hold#verify/0"]])
@pytest.mark.parametrize("reverse", [False, True])
def test_only_explicit_run_with_valid_claim_can_launch(shop_revision, monkeypatch, *, command, revision, ready, run_flags, reverse):
    if command == "check" and not ready and run_flags == ["--run", "parameter/hold#verify/0"]:
        return  # The explicit execution scenario above covers the sole permitted combination.
    snapshot, _, _ = shop_revision
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    monkeypatch.setattr(execution, "capture", lambda *a, **kw: pytest.fail("forbidden launch"))
    monkeypatch.setattr(cli, "execute", lambda *a, **kw: pytest.fail("forbidden execution"))
    flags = [*(run_flags if reverse else ready), *(ready if reverse else run_flags)]
    positionals = ["entries"] if command == "check" else ["parameter/hold", "entries"]
    invalid = bool(
        (command == "show" and (ready or run_flags))
        or ready in (["--ready="], ["--ready"], ["--ready", ""])
        or run_flags in (["--run="], ["--run"])
    )
    if invalid:
        with pytest.raises(SystemExit) as result:
            cli.run([command, *positionals, *revision, *flags])
        assert result.value.code == 2
    else:
        cli.run([command, *positionals, *revision, *flags])


@pytest.mark.parametrize("flags", [[], ["--ready", "flow/missing"], ["--run", "parameter/hold#verify/0"]])
def test_missing_runner_is_r1_without_execution(shop_revision, tmp_path, monkeypatch, capsys, flags):
    _, files, _ = shop_revision
    entry = tmp_path / "entries/parameter/hold.yml"
    entry.parent.mkdir(parents=True)
    data = any_yaml.load(files["entries/parameter/hold.yml"].decode())
    assert isinstance(data, dict)
    data["verify"] = [{}]
    any_yaml.replace(entry, data)
    (tmp_path / "base.yml").write_bytes(files["base.yml"])
    monkeypatch.setattr(execution, "capture", lambda *a, **kw: pytest.fail("missing runner launch"))
    assert cli.run(["check", str(tmp_path / "entries"), *flags]) == 3
    output = capsys.readouterr().out
    assert "R1" in output and "verify[0].runner" in output


def test_timeout_removes_child_and_grandchild(shop_revision, tmp_path, monkeypatch):
    snapshot, files, tree = shop_revision
    runner = tmp_path / "expiry-boundary"
    runner.write_text(
        f"#!{sys.executable} -I\n"
        "import os, signal\n"
        "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
        "child = os.fork()\n"
        "if child == 0:\n"
        "    grandchild = os.fork()\n"
        "    if grandchild == 0:\n"
        "        while True: signal.pause()\n"
        "    print(os.getpid(), grandchild, flush=True)\n"
        "while True: signal.pause()\n"
    )
    files[runner.name] = runner.read_bytes()
    snapshot.execution_tree = revision_tree(files, tree.sha)
    capture = execution.capture
    observed = []

    def launch(*args, **kwargs):
        outcome = capture(*args, **kwargs)
        observed.append(outcome)
        return outcome

    monkeypatch.setattr(execution, "capture", launch)
    outcome = execute(snapshot, "parameter/hold", 0)
    assert outcome.claim.recorded is not None
    assert outcome.claim.recorded.result == "unavailable"
    assert observed[0].timed_out and not observed[0].survivors
    pids = [int(pid) for pid in observed[0].text.split()]
    assert len(pids) == 2
    assert all(not alive(pid, proc_start(pid)) for pid in pids)
