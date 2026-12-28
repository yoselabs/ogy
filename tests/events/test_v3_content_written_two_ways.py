import contextlib
import os

import any_yaml
from git_porcelain import run_git
from tests.conftest import commit, init_repo
from tests.events import whole
from tests.events.settling import branch, commit_all, settle

from ogy.adapters.cli import run
from ogy.storage.snapshot import load


def as_blocks(patch):

    def done(root) -> None:
        patch(root)
        for path in (root / "history" / "content").glob("*.yml"):
            any_yaml.replace(path, any_yaml.load_plain(path.read_text()))

    return done


def test_one_content_written_two_ways_opens_without_a_question(tmp_path, capsys):
    repo = tmp_path / "repo"
    (repo / "entries").mkdir(parents=True)
    init_repo(repo)
    whole.base(repo / "entries")
    commit(repo, "base")
    patch = whole.patch("term/noise", {"avoid": ["roar"]})
    branch(repo, "a", patch)
    branch(repo, "b", as_blocks(patch))
    run_git(repo, "checkout", "-q", "a", ambient=os.environ)
    with contextlib.suppress(Exception):
        run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", "b", ambient=os.environ)
    unmerged = run_git(repo, "diff", "--name-only", "--diff-filter=U", ambient=os.environ).split()
    assert unmerged, "the two writers no longer conflict"
    assert all("/history/content/" in name for name in unmerged), unmerged
    assert not load(repo / "entries").errors, [error.text for error in load(repo / "entries").errors]
    assert run(["check", str(repo / "entries")]) == 1
    shown = capsys.readouterr().out
    kept = next(line for line in shown.splitlines() if line.startswith("Next: git checkout --ours -- "))
    assert all(str(repo / name) in kept for name in unmerged), shown
    run_git(repo, "checkout", "--ours", "--", *unmerged, ambient=os.environ)
    run_git(repo, "add", *unmerged, ambient=os.environ)
    settle(repo / "entries", {"1": "a"})
    commit_all(repo, "settled")
    assert not any("<<<<<<<" in path.read_text() for path in (repo / "entries").rglob("*.yml"))
    assert run(["check", str(repo / "entries")]) == 0
