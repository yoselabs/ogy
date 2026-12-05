"""What a code citation keeps in the knowledge base beside the hash of its body (`sourced`): a hash of its context and the commit it
was captured at (the `captured` of a built line, `<context>@<commit>`), so a place that moved is found again by `ogy.moved`.

The context is the W3C TextQuoteSelector of the place read as code: its name, the function or class around it, and the lines just
before and after it. Nothing is written into the code. The commit is HEAD when the cited file is as HEAD holds it, else empty
(a worktree edit is no commit): a search with no commit looks in every file of the language, and says so.

Built here: decision software/checks/decision/moved-citation-found, answered repoint-exact.
"""

import os
from dataclasses import dataclass
from typing import TYPE_CHECKING

from content_digest import digest
from git_porcelain import GitError, RealRepo

from ogy import astgrep, evidence
from ogy.declared import Reader

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

    from ogy.declared import Scheme

COMMIT = 12  # characters of the commit kept: unique in any repository a person works in, short in a flow line


@dataclass(frozen=True)
class Capture:
    """The context hash of a place and the commit it was captured at (empty: unknown)."""

    context: str
    commit: str = ""

    @property
    def text(self) -> str:
        return f"{self.context}@{self.commit}" if self.commit else self.context


def parse(text: str) -> Capture:
    context, _, commit = text.partition("@")
    return Capture(context, commit)


def context_hash(source: str, place: astgrep.Place) -> str:
    """The hash of a place's name, what encloses it and the lines just before and after it."""
    before, after = astgrep.near(source, place)
    name = place.name.rpartition(".")[2]
    return digest({"name": name, "in": place.enclosing, "before": before, "after": after}, length=evidence.HASH_LENGTH)


def head_of(repo: Path) -> Callable[[str, str], str]:
    """`commit(path, text)`: HEAD when `text` is what HEAD holds at `path`, else empty; empty with no Git or no commit."""
    try:
        git = RealRepo(repo, ambient=os.environ)
        head = str(git.commit("HEAD"))
        tree = git.tree(head)
    except GitError, ValueError:
        return lambda _path, _text: ""

    def commit(path: str, text: str) -> str:
        data = tree.read(path) if tree is not None else None
        return head[:COMMIT] if data is not None and data.decode(errors="replace") == text else ""

    return commit


def of(item: str, read: evidence.Read, schemes: Mapping[str, Scheme], commit: Callable[[str, str], str]) -> Capture | None:
    """The capture of a citation as it is now, None when it names no place (a document, or code that is gone)."""
    link = evidence.parse_link(item, schemes)
    if not isinstance(link, evidence.Link) or link.reads is not Reader.SYMBOL:
        return None
    text = read(link.path, link.rev)
    found = evidence.lookup(text, link.path, link.fragment).place if text is not None else None
    return None if found is None or text is None else Capture(context_hash(text, found), commit(link.path, text))
