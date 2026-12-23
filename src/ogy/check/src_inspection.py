"""A claim names its proof: every `src` location of a live entry resolves (C1c), and an answered behaviour claim names a proof (C7c).

History entries are never read here: only the live entries of the snapshot are inspected. Python symbols are read with `ast`,
Markdown anchors from headings; any other file type is only checked for existence and noted as not inspectable.
"""

from __future__ import annotations

import ast
import re
import stat
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from ogy.check.guards import EXCLUDED
from ogy.effective.assignments import effective_answers
from ogy.effective.links import Finding
from ogy.entries.rules import Rule
from ogy.storage.git_reader import RevisionReader, Tree
from ogy.storage.path_inspection import inspect_path

if TYPE_CHECKING:
    from pathlib import Path

    from ogy.entries.model import Record
    from ogy.storage.snapshot import Snapshot

BEHAVIOUR = re.compile(r"\b(refus\w*|comput\w*|print\w*|check\w*)\b", re.IGNORECASE)
PROOF_PLACE = re.compile(r"`((?:src|tests|tools)/[\w./-]+(?:#[^`\s]+)?)`")
HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
NOT_INSPECTABLE = "not inspectable"
RESOLVES = {"", NOT_INSPECTABLE}
SLUG_DROP = re.compile(r"[^\w\- ]", re.UNICODE)


def python_symbols(source: str) -> set[str] | None:
    """Every def, class and assigned name, bare and dotted by its enclosing classes and functions; None when unparsable."""
    try:
        tree = ast.parse(source)
    except SyntaxError, ValueError:
        return None
    names: set[str] = set()

    def targets(node: ast.AST) -> list[str]:
        if isinstance(node, ast.Name):
            return [node.id]
        if isinstance(node, ast.Tuple | ast.List):
            return [name for item in node.elts for name in targets(item)]
        return []

    def walk(body: list[ast.stmt], prefix: str) -> None:
        for node in body:
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                found = [node.name]
            elif isinstance(node, ast.Assign):
                found = [name for target in node.targets for name in targets(target)]
            elif isinstance(node, ast.AnnAssign | ast.AugAssign):
                found = targets(node.target)
            elif isinstance(node, ast.TypeAlias):
                found = targets(node.name)
            else:
                found: list[str] = []
            for name in found:
                names.update({name, prefix + name})
            inner = [item for item in ast.iter_child_nodes(node) if isinstance(item, ast.stmt)]
            scope = isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)
            walk(inner, f"{prefix}{found[0]}." if found and scope else prefix)

    walk(tree.body, "")
    return names


def markdown_anchors(source: str) -> set[str]:
    """The GitHub anchor of each heading outside a code fence, repeated ones suffixed `-1`, `-2`."""
    anchors: set[str] = set()
    seen: dict[str, int] = {}
    fence = ""
    for line in source.splitlines():
        marker = FENCE.match(line)
        if marker:
            fence = "" if fence and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) else (fence or marker[1])
            continue
        heading = HEADING.match(line) if not fence else None
        if heading:
            slug = SLUG_DROP.sub("", heading[1].strip().lower()).replace(" ", "-")
            count = seen.get(slug, 0)
            seen[slug] = count + 1
            anchors.add(slug if not count else f"{slug}-{count}")
    return anchors


@dataclass
class Sources:
    """The files of the snapshot's revision, read once each, whether from the work tree or from a commit."""

    snapshot: Snapshot
    repository: Path
    _tree: Tree | None = field(default=None, init=False)
    _cache: dict[str, tuple[bool, set[str] | None]] = field(default_factory=dict, init=False)

    def read(self, path: str) -> tuple[bool, str]:
        repository = self.repository
        if self.snapshot.context.revision == ".":
            target = repository / path
            metadata = inspect_path(target)
            if metadata is None or not stat.S_ISREG(metadata.st_mode) or not target.resolve().is_relative_to(repository.resolve()):
                return False, ""
            return True, target.read_text(encoding="utf-8", errors="replace")
        if self._tree is None:
            self._tree = RevisionReader.open(self.snapshot.context.revision or ".", start=repository).tree()
        tree = self._tree
        if path not in tree.files:
            return False, ""
        content = tree.read(path)
        return content is not None, (content or b"").decode("utf-8", errors="replace")

    def symbols(self, path: str) -> tuple[bool, set[str] | None]:
        """(file exists, its symbols or anchors; None when this kind of file is not inspectable)."""
        if path not in self._cache:
            exists, text = self.read(path)
            suffix = PurePosixPath(path).suffix
            found = python_symbols(text) if exists and suffix == ".py" else markdown_anchors(text) if exists and suffix == ".md" else None
            self._cache[path] = (exists, found)
        return self._cache[path]

    def resolve(self, location: str) -> str:
        """ "" when the place resolves; NOT_INSPECTABLE when only the file is checked; else why it does not."""
        path, _, symbol = location.partition("#")
        clean = PurePosixPath(path)
        if not path or clean.is_absolute() or ".." in clean.parts:
            return "the path is empty or leaves the repository"
        exists, found = self.symbols(path)
        if not exists:
            return f"no file {path} at this revision"
        if not symbol:
            return ""
        if found is None:
            return NOT_INSPECTABLE
        return "" if symbol in found else f"{path} has no symbol or anchor {symbol}"


def work_tree(start: Path | None) -> Path | None:
    """The nearest folder above `start` that holds a `.git`, found without running Git (a check must not add Git calls)."""
    if start is None:
        return None
    here = start.resolve()
    return next((folder for folder in (here, *here.parents) if inspect_path(folder / ".git") is not None), None)


def entry_sources(entry: Record) -> list[str]:
    return [item.text("location") for item in entry.records("src")]


def check_sources(snapshot: Snapshot) -> list[Finding]:
    """C1.source-location for each dead `src`; a hint for a symbol in a file type nobody reads; C7c for an unproven behaviour claim."""
    repository = snapshot.repository or work_tree(snapshot.storage_root)
    if repository is None:
        return []
    sources = Sources(snapshot, repository)
    findings = []
    for address, entry in snapshot.entries.items():
        for index, location in enumerate(entry_sources(entry)):
            reason = sources.resolve(location)
            place = f"src[{index}].location"
            if reason == NOT_INSPECTABLE:
                text = f"{location}: symbols of this file type are not read; only the file is checked"
                findings.append(Finding(Rule.SOURCE_NOT_INSPECTABLE, address, text, field_path=place, snapshot=snapshot.context))
            elif reason:
                findings.append(
                    Finding(Rule.SOURCE_LOCATION, address, f"{location}: {reason}", field_path=place, snapshot=snapshot.context)
                )
    findings.extend(check_proofs(snapshot, sources))
    return findings


def names_proof(sources: Sources, decision: Record, label: str) -> bool:
    """A resolving place is named in the option's label or cited as `src` by the decision, or the decision has a `verify` contract."""
    places = [*entry_sources(decision), *PROOF_PLACE.findall(label)]
    return bool(decision.records("verify")) or any(sources.resolve(place) in RESOLVES for place in places)


def check_proofs(snapshot: Snapshot, sources: Sources) -> list[Finding]:
    findings = []
    for answer in effective_answers(snapshot):
        decision = snapshot.entries.get(answer.decision)
        label = answer.option.text("label")
        if decision is None or answer.option.text("id") in EXCLUDED or not BEHAVIOUR.search(label):
            continue
        if not names_proof(sources, decision, label):
            findings.append(
                Finding(
                    Rule.UNPROVEN_CLAIM,
                    answer.decision,
                    f"option {answer.option.text('id')} claims behaviour and names no proof that resolves: unbuilt",
                    field_path="proof",
                    snapshot=snapshot.context,
                )
            )
    return findings
