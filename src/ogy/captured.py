"""What a code citation keeps in the knowledge base beside the hash of its body (`sourced`): a hash of its context and the commit it
was captured at (the `captured` of a built line, `<context>@<commit>`), so a place that moved is found again by `ogy.moved`.

The context is the W3C TextQuoteSelector of the place read as code: its name, the function or class around it, and the lines just
before and after it. Nothing is written into the code. The commit is one where the cited place's body hash is the stored one (HEAD, when
HEAD holds that body): none for a file not committed or edited since, and a search with no commit looks in every file of the
language, and says so. A later stamp names the commit once HEAD holds the same body.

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


type Holds = Callable[[str, str, str], str]  # (path, fragment, body hash) -> the commit that holds that body there, else empty


def head_of(repo: Path) -> Holds:
    """`holds(path, fragment, body)`: HEAD when HEAD holds the cited place with this very body hash, else empty. A capture names a
    commit only where the place read as it is stored: a file not committed, or edited since, names none (a later stamp fills it in
    once HEAD holds the same body). Empty with no Git or no commit."""
    try:
        git = RealRepo(repo, ambient=os.environ)
        head = str(git.commit("HEAD"))
        tree = git.tree(head)
    except GitError, ValueError:
        return lambda _path, _fragment, _body: ""

    def holds(path: str, fragment: str, body: str) -> str:
        data = tree.read(path) if tree is not None else None
        found = evidence.lookup(data.decode(errors="replace"), path, fragment).place if data is not None else None
        return head[:COMMIT] if found is not None and evidence.body_hash(found) == body else ""

    return holds


def holds_body(capture: Capture, link: str, body: str, read: evidence.Read) -> bool:
    """The commit a capture names holds the cited place with the stored body hash (a capture naming no commit claims nothing)."""
    if not capture.commit:
        return True
    path, _, fragment = link.removeprefix("code:").partition("#")
    text = read(path, capture.commit)
    found = evidence.lookup(text, path, fragment).place if text is not None else None
    return found is not None and evidence.body_hash(found) == body


def of(item: str, read: evidence.Read, schemes: Mapping[str, Scheme], holds: Holds) -> Capture | None:
    """The capture of a citation as it is now, None when it names no place (a document, or code that is gone)."""
    link = evidence.parse_link(item, schemes)
    if not isinstance(link, evidence.Link) or link.reads is not Reader.SYMBOL:
        return None
    text = read(link.path, link.rev)
    found = evidence.lookup(text, link.path, link.fragment).place if text is not None else None
    if found is None or text is None:
        return None
    return Capture(context_hash(text, found), holds(link.path, link.fragment, evidence.body_hash(found) or ""))
