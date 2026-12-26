"""Drive `ogy resolve` as an agent does: read the open choices, pick, and write them; or walk every path through them."""

from __future__ import annotations

import os
from collections.abc import Mapping
from itertools import product
from shutil import copytree
from typing import TYPE_CHECKING, cast

from git_porcelain import run_git
from tests.conftest import commit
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
    from ogy.entries.model import Value

BEFORE = "as before"


def clash(root):
    snapshot = load(root)
    assert not snapshot.errors, snapshot.errors
    return open_clash(snapshot)


def key(choice) -> str:
    return f"{choice.target}#answer" if choice.path == CARD else f"{choice.target} {'.'.join(choice.path)}"


def described(option):
    """An option as a scenario names it: the card's option id, a field's value, or "as before"."""
    if option.as_before:
        return BEFORE
    return option.value["option"] if isinstance(option.value, dict) and "option" in option.value else option.value


def offers(root) -> dict[str, list]:
    """Each open question with the options it shows."""
    return {key(choice): [described(option) for _, option in choice.options] for choice in clash(root).choices if not choice.tied}


def paths(found) -> list[dict[str, str]]:
    """Every complete set of picks a reading offers."""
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
    """The picks that choose what `wants` names, one entry per question asked."""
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
    result = settle(root, picked(found, wants))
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
        commit(repo, name)


def branch(repo, name: str, *writes, start: str = "main"):
    """A branch from `start` with each of `writes` applied to its base."""
    run_git(repo, "checkout", "-q", "-b", name, start, ambient=os.environ)
    for item in writes:
        item(repo / "entries")
    commit_all(repo, name)


def merge(repo, into: str, *others: str, take_side: str = "ours"):
    """Git's merge, with one side's files where its line merge stops."""
    run_git(repo, "checkout", "-q", into, ambient=os.environ)
    for other in others:
        try:
            run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", other, ambient=os.environ)
        except Exception:  # noqa: BLE001 - a Git text conflict
            run_git(repo, "checkout", "-q", f"--{take_side}", "--", "entries", ambient=os.environ)
            run_git(repo, "add", "-A", ambient=os.environ)
            run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "--no-edit", "-q", ambient=os.environ)


def every_path_settles(repo, capsys) -> int:
    """Each complete set of offered options, on its own copy: accepted, `check` green, and the next write is taken."""
    found = clash(repo / "entries")
    for number, picks in enumerate(paths(found)):
        copy = repo.parent / f"{repo.name}-path-{number}"
        copytree(repo, copy)
        root = copy / "entries"
        result = settle(root, picks)
        assert result.can_save, (picks, result.findings)
        after = load(root)
        assert not after.errors, (picks, after.errors)
        assert not after.forks, (picks, after.forks)
        assert run(["check", str(root)]) == 0, (picks, capsys.readouterr().out)
        write(root, "area/shop", {"says": "Written after."})
        assert not load(root).forks
    capsys.readouterr()
    return len(paths(found))
