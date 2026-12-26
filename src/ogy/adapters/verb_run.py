"""What every verb shares: the options all verbs take, how a verb reads its snapshot, and how its text and exit code leave it."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Annotated

import verbs
from pydantic import Field

from ogy.adapters.command_output import Out, print_findings
from ogy.adapters.refusals import UsageRefusedError, refusal
from ogy.effective.links import Finding
from ogy.entries.rules import Rule
from ogy.storage.git_reader import GitError, SnapshotUsageError, repository_root
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.storage.storage_lock import BusyError

if TYPE_CHECKING:
    from collections.abc import Callable

    from ogy.storage.snapshot import LoadError, Snapshot
    from ogy.storage.storage import StorageBaseline

__all__ = ["EarlierError", "Out", "PinnedTarget", "Target", "contain_batch", "execute", "explicit", "load_earlier", "locate"]

FINDINGS = 1  # the verb ran and found something: still an answer; from 2 the call is refused


@dataclass(frozen=True)
class Target:
    """The options every verb takes: where the knowledge base's repository is and which revision of it to read."""

    repo: Annotated[Path | None, Field(description="discover from this directory (symlinks resolved); default: current directory")] = None
    rev: Annotated[str | None, Field(description="read this repository revision; default: working copy (.)")] = None


@dataclass(frozen=True)
class PinnedTarget(Target):
    """A server's own repository and working copy: `directory` and a batch file stay inside it."""


def explicit(target: Target) -> bool:
    """Whether the caller named a repository or a revision."""
    return target.repo is not None or target.rev is not None


def locate(target: Target, directory: Path | None, default: Path = Path()) -> Path:
    """The directory a verb reads: as given; over a pinned server read against its repository, held inside it, symlinks resolved."""
    if not isinstance(target, PinnedTarget) or target.repo is None:
        return default if directory is None else directory
    home = target.repo.resolve()
    held = (home / directory).resolve() if directory is not None else home
    if not held.is_relative_to(home):
        message = "directory must stay inside the repository (including symlink targets)"
        raise UsageRefusedError(message)
    return held


def contain_batch(target: Target, directory: Path | None, batch: Path | None) -> Path | None:
    """A batch file named by an MCP caller, made absolute and held inside the repository (the pinned one, else `repo`, else the
    directory), symlinks resolved: a relative name is read against that folder, not the server's working directory. The CLI reads
    it against the working directory as the shell does."""
    if batch is None or verbs.surface() != "mcp":
        return batch
    home = (target.repo or directory or Path()).resolve()
    held = (home / batch).resolve()
    if not held.is_relative_to(home):
        message = "file must stay inside the repository (including symlink targets)"
        raise UsageRefusedError(message)
    return held


class EarlierError(Exception):
    """An earlier snapshot that cannot be compared: `usage` for a revision the caller named wrongly, else `errors` or `detail`."""

    def __init__(self, detail: str, *, usage: bool = False, errors: tuple[LoadError, ...] = ()) -> None:
        super().__init__(detail)
        self.detail, self.usage, self.errors = detail, usage, errors


def load_earlier(directory: Path, revision: str, repository: Path | None) -> Snapshot:
    """The same base at `revision`, the one way `show --view diff` and `check --since` read it; `EarlierError` when it cannot be read."""
    try:
        earlier = load(directory, revision=revision, repository=repository)
    except SnapshotUsageError as error:
        raise EarlierError(str(error), usage=True) from error
    except (OSError, ValueError, GitError) as error:
        raise EarlierError(str(error)) from error
    if earlier.errors:
        message = "the base has load errors"
        raise EarlierError(message, errors=tuple(earlier.errors))
    return earlier


def execute(
    target: Target,
    directory: Path,
    body: Callable[[Out, Snapshot, StorageBaseline | None], int],
    *,
    baseline: bool = False,
    unbuilt: str = "",
    hint: str = "",
    clash_notice: bool = True,
) -> verbs.Outcome:
    """Read the snapshot the target names, run `body` on it and answer what it wrote with its exit code.

    A snapshot that cannot be read is a refusal (`unbuilt` follows its message); so is a body that ends with 2 to 4.
    """
    out = Out()
    try:
        repository = None
        if target.repo is not None:
            repository = target.repo.resolve(strict=True)
            repository_root(repository)
        revision = target.rev or "."
        read = read_baseline(directory, revision=revision, repository=repository, bootstrap=True) if baseline else None
        snapshot = read.snapshot if read is not None else load(directory, revision=revision, repository=repository)
    except (OSError, ValueError, GitError, SnapshotUsageError) as error:
        usage = isinstance(error, SnapshotUsageError)
        text = f"{error}\n" if usage or isinstance(error, BusyError) else f"repository unavailable: {target.repo}: {error}\n"
        raise refusal(2 if usage else 3, text + unbuilt) from error
    out.write("".join(notice + "\n" for notice in snapshot.recovery_notices))
    if snapshot.errors and all(e.missing_root for e in snapshot.errors):
        raise refusal(3, "".join(f"{e.text}\n" for e in snapshot.errors) + unbuilt)
    if snapshot.errors:
        print_findings(
            (Finding(Rule.LOAD_ERROR, e.subject, e.text, field_path=e.field_path, snapshot=snapshot.context) for e in snapshot.errors),
            out,
            corrupt=True,
        )
        raise refusal(3, out.text() + unbuilt)
    out.write(snapshot.context.header())
    if snapshot.forks and clash_notice:
        out.write(f"{len(snapshot.forks)} {'clash' if len(snapshot.forks) == 1 else 'clashes'}: see check\n")
    return answer(out, body(out, snapshot, read), hint)


def answer(out: Out, code: int, hint: str = "") -> verbs.Outcome:
    """What a verb wrote, as its answer when it ran (exit 0 or 1) and as a refusal from exit 2."""
    if code > FINDINGS:
        raise refusal(code, out.text())
    if code == 0:
        out.write(hint)
    return verbs.Outcome(exit_code=code, output=out.text().removesuffix("\n"))
