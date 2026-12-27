"""`ogy resolve <base>` as Git's pre-merge-commit hook, as the README gives it: a clean merge that clashes is stopped."""

from __future__ import annotations

import os
import sys

from git_porcelain import RealRepo, run_git
from tests.conftest import commit
from tests.events.settling import clash, settle
from tests.events.test_v3_merge import base
from tests.write.test_v3_switches import choose

from ogy.adapters.cli import run
from ogy.storage.snapshot import load


def hooked(tmp_path, bobs_card: str, bobs_option: str):
    """Alice and Bob each answer on a branch of their own; the hook is installed and Alice is about to merge Bob."""
    repo = tmp_path / "repo"
    repo.mkdir()
    root = base(repo)
    for name, card, option in (("alice", "says", "apply"), ("bob", bobs_card, bobs_option)):
        run_git(repo, "checkout", "-q", "-b", name, "main", ambient=os.environ)
        assert choose(root, option, decision=f"decision/{card}").can_save
        commit(repo, name)
    run_git(repo, "checkout", "-q", "alice", ambient=os.environ)
    hook = repo / ".git" / "hooks" / "pre-merge-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(f'#!/bin/sh\nexec "{sys.executable}" -m ogy resolve entries\n')
    hook.chmod(0o755)
    return repo, root


def head(repo) -> str:
    return run_git(repo, "rev-parse", "HEAD", ambient=os.environ).strip()


def merge(repo):
    return RealRepo(repo, ambient=os.environ).try_run(repo, "merge", "--no-edit", "bob")


def test_a_clean_merge_that_clashes_is_stopped_with_the_resolve_screen(tmp_path, capsys):
    repo, root = hooked(tmp_path, "says", "omit")
    before = head(repo)

    stopped = merge(repo)

    printed = f"{stopped.out}\n{stopped.err}"
    assert stopped.rc != 0, printed
    assert "ogy resolve entries --file <file>" in printed, printed
    assert "apply" in printed and "omit" in printed, printed
    assert head(repo) == before
    assert (repo / ".git" / "MERGE_HEAD").exists()

    # What to do next: settle, then make the commit Git held back.
    found = clash(root)
    [choice] = [choice for choice in found.choices if not choice.when and not choice.tied]
    result = settle(root, {choice.id: choice.options[0][0]})
    assert result.can_save, result.findings
    run_git(repo, "add", "-A", ambient=os.environ)
    run_git(repo, "commit", "-q", "--no-edit", ambient=os.environ)
    assert head(repo) != before and not load(root).forks
    capsys.readouterr()
    assert run(["check", str(root)]) == 0, capsys.readouterr()


def test_a_clean_merge_without_a_clash_goes_through(tmp_path):
    repo, root = hooked(tmp_path, "size", "apply")
    before = head(repo)

    merged = merge(repo)

    assert merged.rc == 0, merged
    assert head(repo) != before and not load(root).forks
