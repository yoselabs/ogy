"""Where a cited place went: a citation that resolves to nothing is looked for in the files one tree-to-tree diff names.

`git diff -M --name-status <captured>` (the captured commit against the worktree; against the commit read when one is read) lists the
files renamed, added or changed since, in one call whose cost does not grow with the commits between. The search goes cheapest first:
the file git renamed the cited one to, then every place of that name in the touched files of the language, then every place there
whose body hash (or context hash) is the captured one. When the commit is gone (a rebase, a squash) or Git is absent, it searches
every file of the language and says so.

What it finds is ranked, never guessed. A move is exact only when the cited place is gone (a citation that names several places is
ambiguous, not gone: `ogy.receipts`), exactly one place in all the files looked in has the captured body hash, and that place is new:
it did not exist with that body at the captured commit (else another copy of the same code was there all along, not the cited one).
Anything less is a proposal for a person to confirm (one place of the same name, context or body), or a row for hands (several places,
or none).

One `Finder` is made for a run (a work listing, a hook, a stamp) and answers every citation of it from the same cache: the diff since
a commit, a file read and a file's places are each paid once, and the same citation has the same answer wherever it is asked.

Built here: decision software/checks/decision/moved-citation-found, answered repoint-exact.
"""

import os
from dataclasses import dataclass, field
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
    """What the search found for one citation: `kind`, the places (`found`, as `code:` links), the sentence that says where it
    looked and why (`searched`) and, for a proposal, why it is no more than that (`why`)."""

    link: str
    kind: str
    found: tuple[str, ...]
    searched: str
    why: str = ""


@dataclass(frozen=True)
class Touched:
    """The files changed since the captured commit: those renamed (old -> new), those with new text, and how it was learned."""

    renamed: dict[str, str]
    changed: tuple[str, ...]
    how: str  # empty when the diff was read; else why every file of the language is searched instead
    untracked: frozenset[str] = frozenset()  # files Git does not track: copies and scratch files are no proof of a move


def _lines(text: str) -> Iterable[list[str]]:
    return (line.split("\t") for line in text.splitlines() if line)


def _link(path: str, fragment: str) -> str:
    return f"code:{path}#{fragment}"


def _split(link: str) -> tuple[str, str]:
    path, _, fragment = link.removeprefix("code:").partition("#")
    return path, fragment


def _places(path: str, text: str, language: str, fragment: str, *, body: str, context: str) -> tuple[list[str], list[str], list[str]]:
    """The places of one file that could be the cited one: (links with the captured body hash, links of the same name or context,
    links of the captured body whose name also names an earlier place: a link to one reads that earlier place, so it is never offered
    as a link). A pattern that matches several places of the file names none of them (the link would be ambiguous)."""
    exact: list[str] = []
    near: list[str] = []
    odd: list[str] = []
    if not astgrep.is_symbol(fragment):
        try:
            found = astgrep.find(text, language, fragment)
        except astgrep.PatternError:
            return exact, near, odd
        if len(found) == 1 and evidence.body_hash(found[0]) == body:
            exact.append(_link(path, fragment))
        elif found:
            near.append(_link(path, fragment))
        return exact, near, odd
    leaf = fragment.rpartition(".")[2]
    for place in astgrep.definitions(text, language):
        if evidence.body_hash(place) == body:
            if evidence.body_hash(evidence.lookup(text, path, place.name).place) == body:  # the link must read this place
                exact.append(_link(path, place.name))
            else:
                odd.append(_link(path, place.name))
        elif place.name.rpartition(".")[2] == leaf or (context and captured.context_hash(text, place) == context):
            near.append(_link(path, place.name))
    return exact, near, odd


@dataclass
class Finder:
    """The search of the gone citations of one run: the repository, how files are read, and what has been learned already."""

    repo: Path
    read: evidence.Read
    paths: Callable[[], list[str]]
    rev: str = "."  # `.`: the worktree; else the commit read
    _since: dict[str, Touched] = field(default_factory=dict)
    _texts: dict[tuple[str, str | None], str | None] = field(default_factory=dict)
    _every: list[str] | None = None

    def text(self, path: str, rev: str | None = None) -> str | None:
        if (path, rev) not in self._texts:
            self._texts[path, rev] = self.read(path, rev)
        return self._texts[path, rev]

    def touched(self, commit: str) -> Touched:
        """The one diff since `commit`, read once: against the worktree (`rev` is `.`) or the commit `rev`; untracked files are added."""
        if commit not in self._since:
            self._since[commit] = self._diff(commit)
        return self._since[commit]

    def _diff(self, commit: str) -> Touched:
        if not commit:
            return Touched({}, (), "it has no captured commit")
        try:
            git = RealRepo(self.repo, ambient=os.environ)
            if git.try_run(self.repo, "rev-parse", "-q", "--verify", f"{commit}^{{commit}}").rc != 0:
                return Touched({}, (), f"its captured commit {commit} is gone")
            done = git.try_run(self.repo, "diff", "-M", "--name-status", commit, *(() if self.rev == "." else (self.rev,)))
            extra = git.try_run(self.repo, "ls-files", "--others", "--exclude-standard") if self.rev == "." else None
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
        loose = [line for line in (extra.out.splitlines() if extra is not None and extra.rc == 0 else []) if line]
        return Touched(renamed, tuple(dict.fromkeys([*changed, *loose])), "", frozenset(loose))

    def _language_files(self, language: str) -> list[str]:
        if self._every is None:
            self._every = self.paths()
        return [path for path in self._every if astgrep.language_of(path) == language]

    def _new(self, link: str, language: str, *, body: str, commit: str) -> bool:
        """The place did not exist with that body at the captured commit: its file is not there, or holds no such place."""
        path, fragment = _split(link)
        old = self.text(path, commit)
        if old is None:
            return True
        return link not in _places(path, old, language, fragment, body=body, context="")[0]

    def _valid(self, link: str, body: str, capture: captured.Capture | None) -> captured.Capture | None:
        """The capture, if the commit it names holds the cited place with the stored body; else None (it proves nothing)."""
        return capture if capture is not None and captured.holds_body(capture, link, body, self.text) else None

    def search(self, link: str, body: str, capture: captured.Capture | None) -> Move:
        """Where the citation `link` (a gone one: whose body hashed `body`, captured as `capture`) went. An exact move needs a commit
        that held the stored body, one tracked new place of that body and no other place of it anywhere looked in."""
        path, fragment = _split(link)
        language = astgrep.language_of(path)
        if language is None:
            return Move(link, NONE, (), f"{path} is in no language ast-grep reads")
        kept, capture = capture, self._valid(link, body, capture)
        commit = capture.commit if capture else ""
        since = self.touched(commit)
        if kept is not None and capture is None and kept.commit:  # it names a commit that does not hold the code: no proof of where
            since = Touched({}, (), f"its captured commit {kept.commit} does not hold the cited code")
        say = f"since commit {commit}" if capture and not since.how else f"in every {language} file, because {since.how}"
        candidates = list(since.changed) if not since.how else self._language_files(language)
        renamed = since.renamed.get(path)
        exact: list[str] = []
        loose: list[str] = []
        near: list[str] = []
        ambiguous: list[str] = []
        for where in dict.fromkeys([*([renamed] if renamed else []), *candidates]):
            text = self.text(where) if astgrep.language_of(where) == language else None
            if text is None:
                continue
            hit, close, odd = _places(where, text, language, fragment, body=body, context=capture.context if capture else "")
            exact += hit
            loose += hit if where in since.untracked else []
            near += close
            ambiguous += odd
        exact, near = list(dict.fromkeys(exact)), [item for item in dict.fromkeys(near) if item not in exact]
        if len(exact) == 1:
            if since.how:
                why = f"it cannot be shown that the code is new: {since.how}"
            elif exact[0] in loose:
                why = "it is in a file Git does not track"
            elif not self._new(exact[0], language, body=body, commit=commit):
                why = f"the same code was already there at commit {commit}"
            else:
                return Move(link, EXACT, tuple(exact), say)
            return Move(link, PROPOSED, tuple(exact), say, why)
        found = tuple(exact or near)
        if ambiguous and set(found) <= set(
            ambiguous
        ):  # listed, with why it is no link: a link to it would read the earlier place of that name
            ambiguous = list(dict.fromkeys(ambiguous))
            why = (
                f"{', '.join(ambiguous)} holds the same body, but its name also names an earlier place in the file, so a link to it would "
                "read that one: name the place with an ast-grep pattern (`ogy put`)"
            )
            return Move(link, NONE, (), say, why)
        return Move(link, PROPOSED if len(found) == 1 else SEVERAL if found else NONE, found, say)


def search(
    repo: Path,
    link: str,
    body: str,
    capture: captured.Capture | None,
    *,
    read: evidence.Read,
    paths: Callable[[], list[str]],
    rev: str = ".",
) -> Move:
    """Where one gone citation went, from a search made for it alone (a caller with many citations makes one `Finder` for them all)."""
    return Finder(repo, read, paths, rev).search(link, body, capture)
