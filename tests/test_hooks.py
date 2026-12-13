"""`ogy hook`: the one entry point every Git hook calls; it decides from the ref being updated whether the update is a land."""

import io
import json
import os
from typing import TypedDict, Unpack
lazy from collections.abc import Mapping, Sequence
lazy from pathlib import Path

import pytest
from blueprint import hook_config
from git_porcelain import GitUnavailable, RealIndex, RealRepo, run_git
from tests.conftest import IDENTITY, init_repo
lazy from git_porcelain.real import Done

from ogy import affected, cli, hooks
from ogy.mcp_server import NO_TOOL
from ogy.target import Target

ZERO = "0" * 40


@pytest.fixture
def fresh(tmp_path: Path) -> Path:
    """A repository `ogy init` just set up, with one principle the agent proposed that waits for the owner's yes, so it is not
    ready to land (init itself seeds no principle: decision what-a-new-kb-starts-with)."""
    init_repo(tmp_path)
    assert cli.run(["--repo", str(tmp_path), "init", "--land", "main"])[0] == cli.OK
    with (tmp_path / "ogy.yml").open("a") as settings:  # the suffixes a Python repository declares
        settings.write("evidence: {code: [.py]}\nproof: [.py]\n")
    waits(tmp_path)
    run_git(tmp_path, "add", "-A", ambient=os.environ)
    return tmp_path


def waits(repo: Path) -> None:
    """Propose one principle; nobody agreed to it yet."""
    record = '[{"address": "constitution/principle/plain-words", "says": "Plain words.", "why": "Readers."}]'
    assert cli.run(["--repo", str(repo), "put", record])[0] == cli.OK


def hook(repo: Path, monkeypatch: pytest.MonkeyPatch, name: str, stdin: str = "") -> tuple[int, list[str]]:
    monkeypatch.setattr("sys.stdin", io.StringIO(stdin))
    return cli.run(["--repo", str(repo), "hook", name])


def first_commit(repo: Path) -> str:
    run_git(repo, *IDENTITY, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "init", ambient=os.environ)
    return run_git(repo, "rev-parse", "HEAD", ambient=os.environ).strip()


def test_a_fresh_repository_makes_its_first_commit_on_main(fresh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A commit is never a land: the owner agrees in review before the first push to main, not before the first commit."""
    code, lines = hook(fresh, monkeypatch, "pre-commit")
    assert code == cli.OK, lines
    assert not any("term-not-agreed" in line for line in lines)


def test_the_pre_commit_check_reads_the_staged_tree(fresh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    broken = fresh / "docs/kb/product/shared/actors.yml"
    broken.write_text(broken.read_text() + "- {id: ghost, nature: robot, says: A ghost.}\n")
    assert hook(fresh, monkeypatch, "pre-commit")[0] == cli.OK  # unstaged: the commit does not hold it
    run_git(fresh, "add", "-A", ambient=os.environ)
    code, lines = hook(fresh, monkeypatch, "pre-commit")
    assert code == cli.FINDINGS and any("ghost" in line for line in lines), lines


def test_a_push_to_main_lands_and_runs_the_landing_checks(fresh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sha = first_commit(fresh)
    code, lines = hook(fresh, monkeypatch, "pre-push", f"refs/heads/main {sha} refs/heads/main {ZERO}\n")
    assert code == cli.FINDINGS and any("term-not-agreed" in line for line in lines), lines
    assert any(line.startswith("land refs/heads/main") for line in lines), lines


def test_a_push_of_another_branch_is_no_land(fresh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sha = first_commit(fresh)
    code, lines = hook(fresh, monkeypatch, "pre-push", f"refs/heads/later {sha} refs/heads/later {ZERO}\n")
    assert code == cli.OK and not any("term-not-agreed" in line for line in lines), lines
    code, lines = hook(fresh, monkeypatch, "pre-push", f"refs/heads/main {sha} refs/heads/feature/main {ZERO}\n")
    assert code == cli.OK, lines  # the remote ref decides, not the local one


@pytest.mark.parametrize("old", ["-bad", "missing-commit"])
def test_a_malformed_remote_revision_uses_no_push_base(fresh: Path, monkeypatch: pytest.MonkeyPatch, old: str) -> None:
    """ogy-cdhf: Given an invalid remote revision, pre-push checks a land without that base."""
    sha = first_commit(fresh)
    text = f"refs/heads/main {sha} refs/heads/main {old}\n"
    assert hooks.pushed(fresh, text) == [hooks.Update("refs/heads/main", sha, None, land=True)]
    assert hook(fresh, monkeypatch, "pre-push", text) == hook(
        fresh, monkeypatch, "pre-push", f"refs/heads/main {sha} refs/heads/main {ZERO}\n"
    )


def test_a_non_landing_push_never_probes_the_remote_commit(fresh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """ogy-cdhf: Given a remote probe that would fail, a non-land still checks normally."""
    sha = first_commit(fresh)
    old = "b" * 40
    real = RealRepo.try_run

    def command(self: RealRepo, cwd: Path, *args: str, **kwargs: Unpack[TryRun]) -> Done:
        if args[0] == "rev-parse" and f"{old}^{{commit}}" in args:
            return Done(128, b"", "fatal: broken remote probe")
        return real(self, cwd, *args, **kwargs)

    monkeypatch.setattr(RealRepo, "try_run", command)
    code, lines = hook(fresh, monkeypatch, "pre-push", f"HEAD {sha} refs/heads/later {old}\n")
    assert code == cli.OK and lines[0] == f"check refs/heads/later at {sha[:12]}", lines


def test_detached_head_supports_gate_commit_and_push_hooks(fresh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """ogy-cdhf: Given a real detached HEAD, gate and commit do not land; the remote push ref still decides."""
    sha = first_commit(fresh)
    run_git(fresh, "checkout", "-q", "--detach", sha, ambient=os.environ)
    assert hook(fresh, monkeypatch, "gate") == (cli.OK, ["check HEAD at .", "ok"])
    code, lines = hook(fresh, monkeypatch, "pre-commit")
    assert code == cli.OK, lines
    assert lines[0].startswith("check HEAD at "), lines
    assert hook(fresh, monkeypatch, "pre-push", f"HEAD {sha} refs/heads/later {sha}\n")[0] == cli.OK
    code, lines = hook(fresh, monkeypatch, "pre-push", f"HEAD {sha} refs/heads/main {sha}\n")
    assert code == cli.FINDINGS and lines[0] == f"land refs/heads/main at {sha[:12]}", lines


def test_a_deletion_and_a_tag_check_nothing(fresh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sha = first_commit(fresh)
    lines = f"(delete) {ZERO} refs/heads/main {sha}\nrefs/tags/v1 {sha} refs/tags/v1 {ZERO}\n"
    assert hook(fresh, monkeypatch, "pre-push", lines) == (cli.OK, [])


def test_every_ref_of_a_push_is_decided_on_its_own(fresh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sha = first_commit(fresh)
    text = f"refs/heads/later {sha} refs/heads/later {ZERO}\nrefs/heads/main {sha} refs/heads/main {ZERO}\n"
    code, lines = hook(fresh, monkeypatch, "pre-push", text)
    assert code == cli.FINDINGS and [line.split()[0] for line in lines if line.startswith(("land ", "check "))] == ["check", "land"]


def test_the_hooks_init_writes_call_the_one_entry_point(fresh: Path) -> None:
    for name in ("pre-commit", "pre-push"):
        text = (fresh / ".githooks" / name).read_text()
        assert f'hook {name} "$@"' in text and "--landing" not in text and "write-tree" not in text, text
        assert (fresh / ".githooks" / name).stat().st_mode & 0o111
    lines = cli.run(["--repo", str(fresh), "init", "--check"])[1]
    assert lines == ["ogy is set up here"], lines
    (fresh / ".githooks/pre-push").unlink()
    assert any("pre-push" in line for line in cli.run(["--repo", str(fresh), "init", "--check"])[1])


def test_hook_is_no_mcp_tool() -> None:
    assert "hook" in NO_TOOL


def test_the_gate_lands_with_main_checked_out_and_not_on_a_branch(fresh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    first_commit(fresh)
    code, lines = hook(fresh, monkeypatch, "gate")
    assert code == cli.FINDINGS and lines[0] == "land refs/heads/main at ." and any("term-not-agreed" in line for line in lines)
    run_git(fresh, "switch", "-q", "-c", "later", ambient=os.environ)
    assert hook(fresh, monkeypatch, "gate") == (cli.OK, ["check refs/heads/later at .", "ok"])


def test_a_branch_push_checks_against_the_merge_base_like_a_removal(fresh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An entry born on a branch and pushed, then removed there: the removal records nothing (the merge base never had it), so
    the next push of the branch is checked against the merge base too, not the commit the remote branch held."""
    sha = first_commit(fresh)
    run_git(fresh, "switch", "-q", "-c", "later", ambient=os.environ)
    actors = fresh / "docs/kb/product/shared/actors.yml"
    actors.write_text(actors.read_text() + "- {id: clerk, nature: human, says: A clerk at the desk.}\n")
    run_git(fresh, "add", "-A", ambient=os.environ)
    pushed = first_commit(fresh)
    code, lines = cli.run(["--repo", str(fresh), "--rev", ".", "remove", "product/shared/actor/clerk", "--why", "No clerks"])
    assert code == cli.OK, lines
    run_git(fresh, "add", "-A", ambient=os.environ)
    now = first_commit(fresh)
    code, lines = hook(fresh, monkeypatch, "pre-push", f"refs/heads/later {now} refs/heads/later {pushed}\n")
    assert code == cli.OK, lines
    code, lines = hook(fresh, monkeypatch, "pre-push", f"refs/heads/later {now} refs/heads/main {sha}\n")
    assert code == cli.FINDINGS and any("term-not-agreed" in line for line in lines), lines  # a half-finished land is refused


def test_a_land_is_checked_against_the_commit_main_held(fresh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    actors = fresh / "docs/kb/product/shared/actors.yml"
    before = actors.read_text()
    actors.write_text(before + "- {id: clerk, nature: human, says: A clerk at the desk.}\n")
    run_git(fresh, "add", "-A", ambient=os.environ)
    old = first_commit(fresh)
    actors.write_text(before)  # gone by hand, no removed.yml item
    run_git(fresh, "add", "-A", ambient=os.environ)
    new = first_commit(fresh)
    code, lines = hook(fresh, monkeypatch, "pre-push", f"refs/heads/main {new} refs/heads/main {old}\n")
    assert code == cli.FINDINGS and any("removed-unrecorded" in line and "clerk" in line for line in lines), lines


def test_ogys_own_push_runs_the_landing_hook_outside_the_gate_record() -> None:
    """Fable's second review, problem 3: gate-runner skips `just check` for a tree that already passed, so `git push origin HEAD:main`
    would skip the landing check; ogy's own pre-push runs `ogy hook pre-push` (`just kb`) before gate-runner decides. blueprint
    allows no second pre-push hook, so it is the first command of the gate hook's entry."""
    text = (Path(__file__).parent.parent / ".config" / "pre-commit-config.yaml").read_text()
    gate = [line for line in text.splitlines() if line.lstrip().startswith("entry:") and "gate_runner pre-push" in line]
    assert len(gate) == 1 and "just kb && " in gate[0] and gate[0].index("just kb") < gate[0].index("gate_runner"), gate


def test_the_land_branch_is_the_one_ogy_yml_names(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Fable's second review, problem 4: `ogy init` records the land branch, and the hooks read it; no `main` is assumed."""
    init_repo(tmp_path, "trunk")
    assert cli.run(["--repo", str(tmp_path), "init", "--land", "trunk"])[0] == cli.OK
    assert "land: trunk" in (tmp_path / "ogy.yml").read_text()
    waits(tmp_path)
    run_git(tmp_path, "add", "-A", ambient=os.environ)
    sha = first_commit(tmp_path)
    code, lines = hook(tmp_path, monkeypatch, "pre-push", f"refs/heads/trunk {sha} refs/heads/trunk {ZERO}\n")
    assert code == cli.FINDINGS and lines[0].startswith("land refs/heads/trunk"), lines
    assert hook(tmp_path, monkeypatch, "pre-push", f"refs/heads/trunk {sha} refs/heads/main {ZERO}\n")[0] == cli.OK
    (tmp_path / "ogy.yml").write_text("ontology: software\n")
    for name in ("pre-push", "gate"):
        code, lines = hook(tmp_path, monkeypatch, name, f"refs/heads/trunk {sha} refs/heads/trunk {ZERO}\n")
        assert code == cli.USAGE and lines == ["ogy.yml names no land branch (`land:`): run `ogy init`"], lines


class TryRun(TypedDict, total=False, closed=True):
    """The keyword options of `RealRepo.try_run`."""

    pin: bool
    stdin: str | None
    env: Mapping[str, str] | None
    timeout: float | None


def _spawned(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, ...]]:
    seen: list[tuple[str, ...]] = []
    real = RealRepo.try_run

    def counting(self: RealRepo, cwd: Path, *args: str, **kwargs: Unpack[TryRun]) -> Done:
        seen.append(args)
        return real(self, cwd, *args, **kwargs)

    monkeypatch.setattr(RealRepo, "try_run", counting)
    return seen


@pytest.fixture
def cited(fresh: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository whose first commit holds a knowledge base that cites `lib.py`, with the hook's first run behind it."""
    (fresh / "lib.py").write_text("def lend() -> None:\n    return None\n")
    actors = fresh / "docs/kb/product/shared/actors.yml"
    actors.write_text(actors.read_text().replace("  nature: human\n", "  nature: human\n  src: ['code:lib.py#lend']\n", 1))
    run_git(fresh, "add", "-A", ambient=os.environ)
    assert hook(fresh, monkeypatch, "pre-commit")[0] == cli.OK
    first_commit(fresh)
    return fresh


def test_affected_selection_a_commit_that_changes_nothing_the_check_reads_does_no_work(
    cited: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ogy-ujtl: With GIT_INDEX_FILE unset, unchanged checked files cost two Git commands and no entry reads."""
    monkeypatch.delenv("GIT_INDEX_FILE", raising=False)
    (cited / "notes.txt").write_text("not a cited file\n")
    run_git(cited, "add", "-A", ambient=os.environ)
    seen = _spawned(monkeypatch)
    code, lines = hook(cited, monkeypatch, "pre-commit")
    assert code == cli.OK, lines
    assert [args[0] for args in seen] == ["rev-parse", "--literal-pathspecs"], seen


@pytest.mark.parametrize("paths", ['[""]', '"lib.py"', None, "invalid JSON", "[null]", "[42]"])
@pytest.mark.parametrize("broken", [False, True])
def test_malformed_cited_cache_checks_the_full_staged_tree(
    cited: Path, monkeypatch: pytest.MonkeyPatch, paths: str | None, broken: bool
) -> None:
    """ogy-ujtl: Given a matching malformed cache, pre-commit checks staged contents instead of trusting or failing selection."""
    cache = cited / ".git" / affected.CACHE
    known = json.loads(cache.read_text())
    text = '{"tree": ' + json.dumps(known["tree"])
    cache.write_text(text + ("}" if paths is None else ', "paths": ' + paths + "}"))
    if broken:
        (cited / "lib.py").write_text("def borrow() -> None:\n    return None\n")
        run_git(cited, "add", "-A", ambient=os.environ)
    code, lines = hook(cited, monkeypatch, "pre-commit")
    assert code == (cli.FINDINGS if broken else cli.OK), lines
    assert any("missing-code" in line for line in lines) == broken, lines
    assert any(line.startswith("check ") for line in lines), lines


@pytest.mark.parametrize("operation", ["diff", "write-tree"])
def test_real_index_failures_propagate(cited: Path, monkeypatch: pytest.MonkeyPatch, operation: str) -> None:
    """ogy-ujtl: Given an actual Git failure with a valid cache, neither selection nor staged capture hides it."""
    (cited / "lib.py").write_text("def borrow() -> None:\n    return None\n")
    run_git(cited, "add", "-A", ambient=os.environ)
    real = RealRepo.try_run

    def fail(self: RealRepo, cwd: Path, *args: str, **kwargs: Unpack[TryRun]) -> Done:
        if operation in args:
            return Done(128, b"", "fatal: index read failed")
        return real(self, cwd, *args, **kwargs)

    monkeypatch.setattr(RealRepo, "try_run", fail)
    with pytest.raises(GitUnavailable, match="index read failed"):
        hook(cited, monkeypatch, "pre-commit")


@pytest.mark.parametrize("selected", [None, ".git/alternate-index", os.fsdecode(b".git/alternate-\xff")])
@pytest.mark.parametrize("chdir", [False, True])
def test_pre_commit_uses_one_index_for_selection_and_contents(
    cited: Path, monkeypatch: pytest.MonkeyPatch, selected: str | None, chdir: bool
) -> None:
    """ogy-ujtl: Given staged invalid KB data, selection and contents agree even after a chdir; unstaged data is ignored."""
    monkeypatch.chdir(cited)
    default = cited / ".git/index"
    before = default.read_bytes()
    if selected is not None:
        (cited / selected).write_bytes(before)
        monkeypatch.setenv("GIT_INDEX_FILE", selected)
    kb = "docs/kb/product/shared/actors.yml"
    actors = cited / kb
    clean = actors.read_bytes()
    broken = clean + b"- {id: ghost, nature: robot, says: A ghost.}\n"
    actors.write_bytes(broken)
    assert hook(cited, monkeypatch, "pre-commit") == (cli.OK, [])
    git = RealRepo(cited, ambient=os.environ)
    git.run(cited, "add", "--", kb, env={} if selected is None else {"GIT_INDEX_FILE": selected})
    actors.write_bytes(clean)
    changed_paths = RealIndex.changed_paths

    def detect(self: RealIndex, base: str | None = None, *, include: Sequence[str] = ()) -> tuple[str, ...]:
        paths = changed_paths(self, base, include=include)
        assert paths == (kb,)
        if chdir:
            monkeypatch.chdir(cited.parent)
        return paths

    monkeypatch.setattr(RealIndex, "changed_paths", detect)
    code, lines = hook(cited, monkeypatch, "pre-commit")
    assert code == cli.FINDINGS and any("ghost" in line for line in lines), lines
    if selected is not None:
        assert default.read_bytes() == before


def test_a_change_to_a_cited_file_is_checked(cited: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A code rename that breaks a `code:` source is the case `check-every-commit` was decided for."""
    (cited / "lib.py").write_text("def borrow() -> None:\n    return None\n")
    run_git(cited, "add", "-A", ambient=os.environ)
    code, lines = hook(cited, monkeypatch, "pre-commit")
    assert code == cli.FINDINGS and any("missing-code" in line for line in lines), lines


def test_a_change_under_the_knowledge_base_is_checked(cited: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    kb = cited / "docs/kb/product/shared/actors.yml"
    kb.write_text(kb.read_text() + "- {id: ghost, nature: robot, says: A ghost.}\n")
    run_git(cited, "add", "-A", ambient=os.environ)
    assert hook(cited, monkeypatch, "pre-commit")[0] == cli.FINDINGS


def test_with_no_remembered_paths_the_hook_checks(fresh: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """It cannot tell what the commit affects, so it checks (a clone, a new Git directory)."""
    first_commit(fresh)
    (fresh / "notes.txt").write_text("x\n")
    run_git(fresh, "add", "-A", ambient=os.environ)
    seen = _spawned(monkeypatch)
    assert hook(fresh, monkeypatch, "pre-commit")[0] == cli.OK
    assert len(seen) > 2


def test_a_failed_cache_replace_keeps_the_previous_cited_paths(cited: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Given an interrupted cache replacement, the hook's previous record remains intact."""
    path = cited / ".git" / affected.CACHE
    before = path.read_bytes()

    def fail_replace(self: Path, target: Path) -> None:
        message = "interrupted replacement"
        raise OSError(message)

    monkeypatch.setattr(Path, "replace", fail_replace)
    with pytest.raises(OSError, match="interrupted replacement"):
        affected.remember(cited, "docs/kb", "HEAD", Target(cited).read()[1])
    assert path.read_bytes() == before


def test_this_repo_has_exactly_one_hook_config_and_it_is_where_blueprint_installs_from() -> None:
    """A second, divergent hook config must never exist: the file ogy's gate reads is the one blueprint's `hook_config.locate` finds
    (and `prek install -c` bakes in), so a reinstall by any session agrees with it."""
    root = Path(__file__).parent.parent
    present = [rel for rel in (hook_config.MOVED, hook_config.ROOT) if (root / rel).is_file()]
    assert present == [hook_config.MOVED] and hook_config.locate(root) == hook_config.MOVED, present
