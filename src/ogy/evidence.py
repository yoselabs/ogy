"""Evidence items of `src` in the schemes the ontology declares (`evidence:` in `ontology.yml`), such as `code:<path>#<symbol>`
and `doc:<commit>:<path>#<anchor>`, checked and hashed by the reader each scheme names.

A pinned scheme names a Git revision: the file may be deleted later, its history stays.

Built here: decision product/capture/decision/intake-of-inputs.
Built here: decision software/ontology/decision/value-names-its-place, answered place-in-proof.
"""

import re
from dataclasses import dataclass
from typing import Protocol
lazy from collections.abc import Mapping

from any_markdown import find, github_outline
from content_digest import digest_text

from ogy import astgrep
from ogy.declared import Reader, Scheme
from ogy.model import Problem
from ogy.near import hint


class Read(Protocol):
    """Repository path (and a commit, for a pinned `doc:`) -> text, None when the file does not exist."""

    def __call__(self, path: str, rev: str | None = None) -> str | None: ...


HASH_LENGTH = 12
_COMMIT = re.compile(r"[0-9a-f]{7,40}")


@dataclass(frozen=True)
class EvidenceProblem:
    code: Problem  # bad-src, missing-code, missing-doc
    address: str
    detail: str


@dataclass(frozen=True)
class Link:
    scheme: str  # a scheme of the ontology's `evidence:`
    reads: Reader
    path: str
    fragment: str  # the symbol or the anchor
    rev: str | None = None  # the commit a pinned link names


def form(name: str, scheme: Scheme) -> str:
    """How an item of the scheme is written."""
    fragment = "symbol|pattern" if scheme.reads is Reader.SYMBOL else "anchor"
    return f"{name}:{'<commit>:' if scheme.pinned else ''}<path>#<{fragment}>"


def parse_link(item: str, schemes: Mapping[str, Scheme]) -> Link | EvidenceProblem | None:
    """An evidence item as a Link, a bad-src problem when malformed, None when it names no scheme of `schemes`."""
    name, sep, rest = item.partition(":")
    scheme = schemes.get(name) if sep else None
    if scheme is None:
        return None
    path, hash_sep, fragment = rest.partition("#")
    rev, pinned, tail = path.partition(":")
    if scheme.pinned:
        if not pinned or not _COMMIT.fullmatch(rev):
            return EvidenceProblem(Problem.BAD_SRC, item, f"{name}: pins a Git revision: {name}:<commit>:<repo path>#<anchor>")
        path = tail
    if not path or not hash_sep or not fragment or path.startswith("/") or ".." in path.split("/"):
        what = "symbol" if scheme.reads is Reader.SYMBOL else "anchor"
        return EvidenceProblem(Problem.BAD_SRC, item, f"{name}: needs <repo path>#<{what}>")
    return Link(name, scheme.reads, path, fragment, rev if scheme.pinned else None)


def is_place(item: str, schemes: Mapping[str, Scheme]) -> bool:
    """A proof item that names a place in code, `code:<path>#<symbol>` (the scheme of `src` that reads a symbol), not a test id:
    a value kind is witnessed by the symbol that holds it (decision software/ontology/decision/value-names-its-place)."""
    name, sep, _ = item.partition(":")
    scheme = schemes.get(name) if sep else None
    return scheme is not None and scheme.reads is Reader.SYMBOL and not scheme.pinned


def check_item(item: str, read: Read, schemes: Mapping[str, Scheme]) -> EvidenceProblem | None:
    """The problem with one `src` item, or None."""
    link = parse_link(item, schemes)
    if isinstance(link, EvidenceProblem):
        return link
    if link is None:
        return EvidenceProblem(Problem.BAD_SRC, item, f"src is {' or '.join(form(name, s) for name, s in schemes.items())}")
    files = schemes[link.scheme].files
    if not files:  # the repository names the suffixes, the ontology none (principle technology-agnostic)
        return EvidenceProblem(
            Problem.BAD_SRC, item, f"ogy.yml names no file suffix for {link.scheme}: (evidence: {{{link.scheme}: [<suffix>]}})"
        )
    text = read(link.path, link.rev)
    return _check_doc(item, link, text, files) if link.reads is Reader.SECTION else _check_code(item, link, text, files)


def _check_doc(item: str, link: Link, text: str | None, files: tuple[str, ...]) -> EvidenceProblem | None:
    if text is None or not link.path.endswith(files):
        return EvidenceProblem(Problem.MISSING_DOC, item, f"no Markdown file {link.path} at {link.rev}")
    if section_hash(text, link.fragment) is None:
        near = hint(link.fragment, (anchor for anchor, _, _ in anchors(text)))
        return EvidenceProblem(
            Problem.MISSING_DOC,
            item,
            f"no heading with anchor {link.fragment} in {link.path}{near}" + ("" if near else f"; `ogy anchors {link.path}` lists them"),
        )
    return None


def _check_code(item: str, link: Link, text: str | None, files: tuple[str, ...]) -> EvidenceProblem | None:
    if not link.path.endswith(files):
        return EvidenceProblem(Problem.BAD_SRC, item, f"{link.scheme}: links to {', '.join(files)} files only")
    if text is None:
        return EvidenceProblem(Problem.MISSING_CODE, item, f"no file {link.path}")
    found = lookup(text, link.path, link.fragment)
    return None if found.place is not None else EvidenceProblem(Problem.MISSING_CODE, item, f"{link.path} {found.why}")


def check_items(items: list[str], read: Read, schemes: Mapping[str, Scheme]) -> list[EvidenceProblem]:
    return [problem for item in items if (problem := check_item(item, read, schemes)) is not None]


def receipt(item: str, read: Read, schemes: Mapping[str, Scheme]) -> str | None:
    """The `sourced` hash of an evidence item now, None when it cannot be found."""
    link = parse_link(item, schemes)
    if not isinstance(link, Link):
        return None
    text = read(link.path, link.rev)
    if text is None:
        return None
    return body_hash(lookup(text, link.path, link.fragment).place) if link.reads is Reader.SYMBOL else section_hash(text, link.fragment)


def lookup_of(item: str, read: Read, schemes: Mapping[str, Scheme]) -> Lookup | None:
    """What a code citation names now; None for an item that is no code citation."""
    link = parse_link(item, schemes)
    if not isinstance(link, Link) or link.reads is not Reader.SYMBOL:
        return None
    text = read(link.path, link.rev)
    return Lookup(None, f"no file {link.path}") if text is None else lookup(text, link.path, link.fragment)


@dataclass(frozen=True)
class Lookup:
    """What a fragment names in a file: its one place, or why there is none (no place, several, no reader for the language)."""

    place: astgrep.Place | None
    why: str = ""
    several: int = 0  # how many places the fragment names when it names more than one (an ambiguous citation is not a gone one)


def lookup(source: str, path: str, fragment: str) -> Lookup:
    """The one place a `code:` fragment (a symbol or an ast-grep pattern) names in a file; none or several is no place."""
    language = astgrep.language_of(path)
    if language is None:
        return Lookup(None, f"is in no language ast-grep reads: {', '.join(astgrep.LANGUAGES)}")
    try:
        found = astgrep.find(source, language, fragment)
    except astgrep.PatternError as error:
        return Lookup(None, f"cannot read {fragment}: {error}")
    if not found:
        return Lookup(None, f"does not define {fragment}" if astgrep.is_symbol(fragment) else f"has no place matching {fragment}")
    if len(found) > 1:
        lines = ", ".join(str(place.start + 1) for place in found)
        return Lookup(None, f"has {len(found)} places matching {fragment}, at lines {lines}: make it name one", len(found))
    return Lookup(found[0])


def body_hash(place: astgrep.Place | None) -> str | None:
    """The `sourced` hash of a place: its text."""
    return None if place is None else digest_text(place.text, length=HASH_LENGTH)


def symbol_hash(source: str, symbol: str, language: str = "python") -> str | None:
    """Hash of a module-level definition, assignment or type alias (`Class.member` below); None if absent."""
    try:
        found = astgrep.find(source, language, symbol)
    except astgrep.PatternError:  # a language ogy has no symbol table for: no symbol is named there
        return None
    return body_hash(found[0]) if found else None


def symbol_text(source: str, symbol: str, language: str = "python") -> str | None:
    """The text of a module-level definition, assignment or type alias (`Class.member` below); None if absent."""
    try:
        found = astgrep.find(source, language, symbol)
    except astgrep.PatternError:
        return None
    return found[0].text if found else None


def section_hash(markdown: str, anchor: str) -> str | None:
    """Hash of the section under the heading with this GitHub anchor (to the next heading of the same or higher level)."""
    section = find(markdown, anchor, rows=github_outline(markdown))
    return None if section is None or section.level == 0 else digest_text(markdown[section.start : section.end].strip(), length=HASH_LENGTH)


def anchors(markdown: str) -> list[tuple[str, str, int]]:
    """(GitHub anchor, heading text, level) of every heading of a Markdown file, in order: what `doc:<commit>:<path>#<anchor>` may name."""
    return [(row.id, row.heading, row.level) for row in github_outline(markdown) if row.level > 0]
