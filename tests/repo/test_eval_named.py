"""decision/change-names-its-eval: a guarded commit names its eval or says untested; a named record exists (ogy-046k5)."""

import os
from types import SimpleNamespace
lazy from pathlib import Path

import pytest
from git_porcelain import RealRepo
from scripts.eval_named import ROOT, guarded, main, named, refusal, resolves


def ledger(tmp_path: Path, name: str = "2026-12-20-ogy-abc12-a-title.md") -> Path:
    (tmp_path / "evals/records/ledger").mkdir(parents=True)
    (tmp_path / "evals/records/ledger" / name).write_text("### x\n")
    return tmp_path


@pytest.mark.parametrize(
    ("paths", "expected"),
    [
        (["skills/ogy-capture/SKILL.md"], 1),
        (["src/ogy/entries/rules.py"], 1),
        (["src/ogy/check/guards.py", "README.md"], 1),
        (["ontologies/x.yml"], 1),
        (["src/ogy/adapters/cli.py", "tests/test_x.py"], 0),
    ],
)
def test_guarded_paths(paths, expected):
    assert len(guarded(paths)) == expected


@pytest.mark.parametrize(
    ("subject", "record"),
    [("fix it (evals: ogy-abc12)", "ogy-abc12"), ("fix it (evals: untested)", "untested"), ("fix it", None), ("(evals: x) fix it", None)],
)
def test_named_reads_only_the_subject_end(subject, record):
    assert named(subject) == record


def test_refusals(tmp_path):
    root = ledger(tmp_path)
    skill = ["skills/a/SKILL.md"]
    assert refusal("change it", skill, root)
    assert refusal("change it (evals: untested)", skill, root) is None
    assert refusal("change it (evals: ogy-abc12)", skill, root) is None
    assert "names no file" in (refusal("change it (evals: ogy-zzzzz)", skill, root) or "")
    assert refusal("change it", ["src/ogy/adapters/cli.py"], root) is None
    assert refusal("Merge pull request #1", skill, root) is None


def test_hook_reads_the_message_file(tmp_path, monkeypatch):
    message = tmp_path / "msg"
    message.write_text("plain change\n")
    monkeypatch.setattr(
        "scripts.eval_named.RealRepo",
        lambda *a, **k: SimpleNamespace(index_from_env=lambda env: SimpleNamespace(changed_paths=lambda: ("skills/a/SKILL.md",))),
    )
    assert main([str(message)]) == 1
    message.write_text("plain change (evals: untested)\n")
    assert main([str(message)]) == 0


def test_every_named_record_in_the_log_exists():
    """The last 300 commits: each `(evals: <record>)` resolves to a ledger file or says untested."""
    repo = RealRepo(ROOT, ambient=os.environ)
    subjects = [entry.subject for entry in repo.history(["HEAD"], limit=300)]
    missing = [(s, r) for s in subjects if (r := named(s)) and not resolves(r)]
    assert not missing
