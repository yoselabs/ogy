"""Where a cited place went: a citation that resolves to nothing is looked for in the files one tree-to-tree diff names.

`git diff -M --name-status <captured>` (the captured commit against the worktree; against the commit read when one is read) lists the
files renamed, added or changed since, in one call whose cost does not grow with the commits between. The search goes cheapest first:
the file git renamed the cited one to, then every place of that name in the touched files of the language, then every place there
whose body hash (or context hash) is the captured one. When the commit is gone (a rebase, a squash) or Git is absent, it searches
every file of the language and says so.

What it finds is ranked, never guessed: one place with the captured body hash is an exact move (`ogy.repoint` re-points it and
prints); one place of the same name or context with another body is a proposal for a person to confirm; several places, or none,
leave the citation for hands.

Built here: decision software/checks/decision/moved-citation-found, answered repoint-exact.
"""

import os
from dataclasses import dataclass
from typing import TYPE_CHECKING

from git_porcelain import GitError, RealRepo

from ogy import astgrep, captured, evidence

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from pathlib import Path

EXACT, PROPOSED, SEVERAL, NONE = "exact", "proposed", "several", "none"
_CHANGED = frozenset("AMTC")  # a file that holds new text since: added, modified, type changed, copied


@dataclass(frozen=True)
class Move:
    """What the search found for one citation: `kind`, the places (`found`, as `code:` links) and the sentence that says where it
    looked and why (`searched`)."""

    link: str
    kind: str
    found: tuple[str, ...]
    searched: str


@dataclass(frozen=True)
class Touched:
    """The files changed since the captured commit: those renamed (old -> new), those with new text, and how it was learned."""

    renamed: dict[str, str]
    changed: tuple[str, ...]
    how: str  # empty when the diff was read; else why every file of the language is searched instead


def _lines(text: str) -> Iterable[list[str]]:
    return (line.split("\t") for line in text.splitlines() if line)


def touched(repo: Path, commit: str, rev: str) -> Touched:
    """The one diff since `commit`: against the worktree (`rev` is `.`) or the commit `rev`; untracked files count as added."""
    if not commit:
        return Touched({}, (), "it has no captured commit")
    try:
        git = RealRepo(repo, ambient=os.environ)
        if git.try_run(repo, "rev-parse", "-q", "--verify", f"{commit}^{{commit}}").rc != 0:
            return Touched({}, (), f"its captured commit {commit} is gone")
        done = git.try_run(repo, "diff", "-M", "--name-status", commit, *(() if rev == "." else (rev,)))
        extra = git.try_run(repo, "ls-files", "--others", "--exclude-standard") if rev == "." else None
    except GitError:
        return Touched({}, (), "there is no Git history")
    if done.rc != 0:
        return Touched({}, (), "git cannot diff from its captured commit")
    renamed: dict[str, str] = {}
    changed: list[str] = []
    for status, *paths in _lines(done.out):
        if status[0] == "R" and len(paths) == len(("old", "new")):
            renamed[paths[0]] = paths[1]
            changed.append(paths[1])
        elif status[0] in _CHANGED:
            changed.append(paths[-1])
    changed += [line for line in (extra.out.splitlines() if extra is not None and extra.rc == 0 else []) if line]
    return Touched(renamed, tuple(dict.fromkeys(changed)), "")


def _link(path: str, fragment: str) -> str:
    return f"code:{path}#{fragment}"


def _places(path: str, text: str, language: str, fragment: str, *, body: str, context: str) -> tuple[list[str], list[str]]:
    """The places of one file that could be the cited one: (links with the captured body hash, links of the same name or context)."""
    exact: list[str] = []
    near: list[str] = []
    if not astgrep.is_symbol(fragment):
        for place in astgrep.find(text, language, fragment):
            (exact if evidence.body_hash(place) == body else near).append(_link(path, fragment))
        return exact, near
    leaf = fragment.rpartition(".")[2]
    for place in astgrep.definitions(text, language):
        if evidence.body_hash(place) == body:
            exact.append(_link(path, place.name))
        elif place.name.rpartition(".")[2] == leaf or (context and captured.context_hash(text, place) == context):
            near.append(_link(path, place.name))
    return exact, near


def search(
    repo: Path,
    link: str,
    body: str,
    capture: captured.Capture | None,
    *,
    read: evidence.Read,
    paths: Callable[[], list[str]],
    rev: str = ".",
    only: Iterable[str] | None = None,
) -> Move:
    """Where the citation `link` (whose body hashed `body`, captured as `capture`) went. `only` limits the files looked in (the hook:
    the files just edited)."""
    path, _, fragment = link.removeprefix("code:").partition("#")
    language = astgrep.language_of(path)
    if language is None:
        return Move(link, NONE, (), f"{path} is in no language ast-grep reads")
    since = touched(repo, capture.commit if capture else "", rev)
    say = f"since commit {capture.commit}" if capture and not since.how else f"in every {language} file, because {since.how}"
    candidates = list(since.changed) if not since.how else [path for path in paths() if astgrep.language_of(path) == language]
    candidates = [path for path in dict.fromkeys(candidates) if astgrep.language_of(path) == language]
    if only is not None:
        wanted = set(only)
        candidates = [path for path in candidates if path in wanted]
    renamed = since.renamed.get(path)
    exact: list[str] = []
    near: list[str] = []
    for where in dict.fromkeys([*([renamed] if renamed else []), *candidates]):
        text = read(where)
        if text is None:
            continue
        hit, close = _places(where, text, language, fragment, body=body, context=capture.context if capture else "")
        exact += hit
        near += close
        if len(exact) == 1 and where == renamed:
            break  # the file git renamed it to holds it: nothing dearer is read
    exact, near = list(dict.fromkeys(exact)), [item for item in dict.fromkeys(near) if item not in exact]
    if len(exact) == 1:
        return Move(link, EXACT, tuple(exact), say)
    found = tuple(exact or near)
    return Move(link, PROPOSED if len(found) == 1 else SEVERAL if found else NONE, found, say)
