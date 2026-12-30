from __future__ import annotations

import json
import os
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import product
from shutil import copytree
from typing import TYPE_CHECKING, cast

from git_porcelain import run_git
from tests.conftest import commit_files
from tests.repository_images import PreparedRepositories
from tests.write.test_v3_mutations import inspected
from tests.write.test_v3_switches import choose

from ogy.adapters.cli import run
from ogy.effective.assignments import effective_answers
from ogy.events.history_plan import active
from ogy.events.history_writes import CARD
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.write.resolve import open_clash, resolve_clash
from ogy.write.writer import save_batch

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from ogy.entries.model import Value
    from ogy.events.history_resolve import Clash
    from ogy.storage.snapshot import Snapshot

BEFORE = "as before"
BRANCHES = PreparedRepositories()


@dataclass(frozen=True)
class BranchWrite:
    target: str
    fields: dict[str, object] | None = None
    option: str | None = None

    @property
    def key(self) -> str | None:
        value = [self.target, self.fields, self.option]
        try:
            key = json.dumps(value, allow_nan=False)
        except TypeError, ValueError:
            return None
        return key if repr(json.loads(key)) == repr(value) else None

    def __call__(self, root: Path) -> None:
        if self.fields is not None:
            write(root, self.target, self.fields)
        else:
            assert self.option is not None
            answer(root, self.target, self.option)


def clash(root: Path, *, snapshot: Snapshot | None = None) -> Clash:
    snapshot = load(root) if snapshot is None else snapshot
    assert not snapshot.errors, snapshot.errors
    return open_clash(snapshot)


def key(choice) -> str:
    return f"{choice.target}#answer" if choice.path == CARD else f"{choice.target} {'.'.join(choice.path)}"


def described(option):
    if option.as_before:
        return BEFORE
    return option.value["option"] if isinstance(option.value, dict) and "option" in option.value else option.value


def offers(root) -> dict[str, list]:
    return {key(choice): [described(option) for _, option in choice.options] for choice in clash(root).choices if not choice.tied}


def paths(found) -> list[dict[str, str]]:
    primary = [choice for choice in found.choices if not choice.when and not choice.tied]
    result = []
    for first in product(*(choice.options for choice in primary)):
        chosen = {choice.id: name for choice, (name, _) in zip(primary, first, strict=True)}
        later = [choice for choice in active(list(found.choices), chosen) if choice.when and not choice.tied]
        result.extend(
            chosen | {choice.id: name for choice, (name, _) in zip(later, second, strict=True)}
            for second in product(*(choice.options for choice in later))
        )
    return result


def settle(root, picks: dict[str, str], *, seen=None, by="owner"):
    request = {
        "seen": seen or clash(root).fingerprint,
        "by": by,
        "where": "test",
        "choices": [{"choice": name, "option": option, "said": f"{option}, as said."} for name, option in picks.items()],
    }
    return resolve_clash(root, cast("Value", request))[0]


def picked(found, wants: dict) -> dict[str, str]:
    chosen: dict[str, str] = {}
    for choice in found.choices:
        if choice.tied:
            continue
        if choice.when and not any(chosen.get(name) == option for name, option in choice.when):
            continue
        assert key(choice) in wants, f"unexpected question {key(choice)}: {[described(o) for _, o in choice.options]}"
        matches = [name for name, option in choice.options if described(option) == wants[key(choice)]]
        assert matches, (key(choice), [described(option) for _, option in choice.options])
        chosen[choice.id] = matches[0]
    return chosen


def take(root, wants: dict):
    found = clash(root)
    result = settle(root, picked(found, wants), seen=found.fingerprint)
    assert result.can_save, result.findings
    after = load(root)
    assert not after.errors, after.errors
    assert not after.forks, after.forks
    return after


def answered(root) -> set[tuple[str, str]]:
    return {(answer.decision, answer.option.text("id")) for answer in effective_answers(load(root))}


def field(root, address: str, path: str):
    value = load(root).entries[address].data
    for name in path.split("."):
        value = value.get(name) if isinstance(value, Mapping) else None
    return value


def write(root, target: str, fields: dict):
    baseline = read_baseline(root)
    result = save_batch(root, baseline, inspected(baseline.snapshot, target, "patch", fields))
    assert result.can_save, result.findings


def answer(root, decision: str, option: str = "apply"):
    result = choose(root, option, decision=f"decision/{decision}")
    assert result.can_save, result.findings


def commit_all(repo, name: str):
    if run_git(repo, "status", "--porcelain", ambient=os.environ).strip():
        commit_files(repo, name)


def branch(repo: Path, name: str, *writes: Callable[[Path], None], start: str = "main") -> None:
    def build() -> None:
        run_git(repo, "checkout", "-q", "-b", name, start, ambient=os.environ)
        for item in writes:
            item(repo / "entries")
        commit_all(repo, name)

    steps: list[str] = ["branch", name, start]
    for item in writes:
        if not isinstance(item, BranchWrite):
            build()
            return
        key = item.key
        if key is None:
            build()
            return
        steps.append(key)
    BRANCHES.apply(repo, tuple(steps), build)


def merge(repo, into: str, *others: str, take_side: str = "ours"):
    run_git(repo, "checkout", "-q", into, ambient=os.environ)
    for other in others:
        try:
            run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", other, ambient=os.environ)
        except Exception:  # noqa: BLE001
            run_git(repo, "checkout", "-q", f"--{take_side}", "--", "entries", ambient=os.environ)
            run_git(repo, "add", "-A", ambient=os.environ)
            run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "--no-edit", "-q", ambient=os.environ)


def every_path_settles(repo, capsys) -> int:
    found = clash(repo / "entries")
    offered = paths(found)
    for number, picks in enumerate(offered):
        copy = repo.parent / f"{repo.name}-path-{number}"
        copytree(repo, copy)
        root = copy / "entries"
        result = settle(root, picks, seen=found.fingerprint)
        assert result.can_save, (picks, result.findings)
        after = load(root)
        assert not after.errors, (picks, after.errors)
        assert not after.forks, (picks, after.forks)
        assert run(["check", str(root)]) == 0, (picks, capsys.readouterr().out)
        write(root, "area/shop", {"says": "Written after."})
        assert not load(root).forks
    capsys.readouterr()
    return len(offered)
