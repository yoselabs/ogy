"""`ogy migrate` for the built record: lines of the old format become lines of the new one, and an entry that is tracked and has no
line gets a first one (the format: change-detection-design 3.2; the baseline: decision first-lines-are-baseline). How a change is cleared
is not here: that is the next slice.

An old line holds one hash of everything, written under a definition of the build hash that has since moved (a kind file declared
what it reads, a list part's links entered the hash). Rewriting it with the hashes of today would clear every change made since the
line was written, so a line is carried by what the entry was in the commit that wrote it: that commit's knowledge base is read under
today's kind files, and the line gets its hashes. What differs from the entry now is then a real change, named by field and input.
A line whose writing commit cannot be found, whose built file in its history cannot be read, or whose entry needed a proof and named
none when it was written (it was stale at birth) is not carried: a line left as it is, or the last, is listed; a stale-at-birth line
is deleted and listed, so the entry is unbuilt as it was (a blank line would turn it into `changed`).

A first line is written for an entry that is tracked and has none (a carried or reason entry, an entity with no transition, a place
kind whose `src` already names its place) as `how: baseline`: it was never checked against code, and it is counted apart.
Plain data in, plain data out; Git is read through `ogy.source` and `git_porcelain`."""

import dataclasses
import os
from dataclasses import dataclass, field
from typing import TYPE_CHECKING
lazy from collections.abc import Callable
lazy from pathlib import Path

from git_porcelain import RealRepo

from ogy import built, evidence
from ogy.kindchange import Kept, migrated
from ogy.kindinput import Track
from ogy.model import link_values
from ogy.snapshot import Snapshot, load
from ogy.source import GitSource
from ogy.stamping import line_of
from ogy.stampsrc import inherit
lazy from ogy.model import Address

if TYPE_CHECKING:
    from ogy.source import Source


@dataclass
class Plan:
    """The built files as `ogy migrate` writes them, and what it did to each line."""

    files: dict[str, dict[str, built.Line]] = field(default_factory=dict)  # only the files that change
    converted: list[str] = field(default_factory=list)  # old lines carried to the new format by what the entry was when written
    refreshed: list[str] = field(default_factory=list)  # new lines kept current across a rename
    deleted: list[str] = field(default_factory=list)  # lines of a live entry that is not tracked
    baselined: list[str] = field(default_factory=list)  # first lines written without a run
    unconverted: dict[str, str] = field(default_factory=dict)  # old lines left as they are, with why
    stale: dict[str, str] = field(default_factory=dict)  # old lines of an entry that was never proved when they were written: deleted

    def empty(self) -> bool:
        return not (self.files or self.unconverted)


def is_place_src(snapshot: Snapshot, address: Address) -> bool:
    """A place kind's entry with no proof item whose `src` already names a place in code: its first line is a baseline."""
    kind, entry = snapshot.kind_of(address), snapshot.entries[address]
    schemes = snapshot.ontology.declared.evidence
    named = link_values(entry.fields.get(snapshot.ontology.roles.proof))
    src = link_values(entry.fields.get(snapshot.ontology.roles.src))
    return kind.tracked is Track.PLACE and not named and any(evidence.is_place(item, schemes) for item in src)


def owes_baseline(snapshot: Snapshot, address: Address) -> bool:
    """A tracked entry that needs no run to be built (carried, reason, an entity with no transition) or a place kind that names its place
    in `src`: its first line is a baseline."""
    return snapshot.tracked(address) and (not snapshot.needs_proof(address) or is_place_src(snapshot, address))


def _blank(snapshot: Snapshot, address: Address, line: built.Line) -> bool:
    """A line with no hashes of an entry that needs a proof and names none: an earlier migration wrote it for a line stale at birth."""
    return not line.legacy and not line.own and snapshot.needs_proof(address) and not snapshot.parts(address).proofs


def owed(root: Path, snapshot: Snapshot) -> bool:
    """Whether `ogy migrate` has built work: an old line, a line of an untracked entry, or a baseline to write. No history is read."""
    record = built.read_all(root)
    for text, line in record.items():
        address = snapshot.resolve(text)
        if line.legacy or line.dropped or (address is not None and (not snapshot.tracked(address) or _blank(snapshot, address, line))):
            return True
    return any(str(a) not in record and owes_baseline(snapshot, a) for a in snapshot.entries)


def _holds(then: built.Line | None, line: built.Line) -> bool:
    return then is not None and then.old == line.old and dict(then.sourced) == dict(line.sourced)


class History:
    """The commits of a repository and the knowledge bases at them, read once each."""

    def __init__(self, repo: Path, kb: str, snapshot: Snapshot) -> None:
        self.repo, self.kb, self.ontology = repo, kb, snapshot.ontology
        self.git = RealRepo(repo, ambient=os.environ)
        self._files: dict[tuple[str, str], dict[str, built.Line]] = {}
        self._then: dict[str, tuple[Source, Snapshot]] = {}

    def _lines(self, sha: str, source: str) -> dict[str, built.Line]:
        """The lines of a built file at a commit. A file that does not parse raises `built.BuiltError`: the caller lists it."""
        if (sha, source) not in self._files:
            text = GitSource(self.repo, sha, self.kb).read([f"{built.BUILT}/{source}"]).get(f"{built.BUILT}/{source}")
            self._files[sha, source] = built.parse(text, source) if text is not None else {}
        return self._files[sha, source]

    def writer(self, source: str, address: str, line: built.Line) -> str | None:
        """The commit that wrote this very line: the oldest commit in the history of its built file that holds the line and whose
        parents do not. The history of the file is read with its merges (`--full-history`), so a line written on a branch is found at
        the branch commit and not at a later commit that only carried it. None when no commit holds the line (it is not committed)."""
        path = f"{self.kb}/{built.BUILT}/{source}" if self.kb not in ("", ".") else f"{built.BUILT}/{source}"
        log = self.git.run(self.repo, "log", "--full-history", "--format=%H %P", "--", path).out.splitlines()
        found = None
        for row in log:
            sha, *parents = row.split()
            if _holds(self._lines(sha, source).get(address), line) and not any(
                _holds(self._lines(parent, source).get(address), line) for parent in parents
            ):
                found = sha
        return found

    def knowledge(self, sha: str) -> tuple[Source, Snapshot]:
        """The knowledge base at the commit, under today's kind files, its names carried to today's (`ogy.kindchange.migrated`)."""
        if sha not in self._then:
            source = GitSource(self.repo, sha, self.kb)
            self._then[sha] = (source, migrated(load(source, self.ontology, retyped=True)))
        return self._then[sha]


def carried(history: History, source: str, address: Address, line: built.Line) -> tuple[built.Line | None, str]:
    """The old `line` of `address` in the new format as it was when written, or None and why it cannot be. A line of an entry that
    needed a proof and named none when it was written proved nothing: it comes back with no hashes, and why, for the caller to delete."""
    try:
        sha = history.writer(source, str(address), line)
    except built.BuiltError as error:
        return None, f"a built file in its history cannot be read: {error}"
    if sha is None:
        return None, "the commit that wrote it is not in the history of HEAD, or the line is not committed"
    then, snapshot = history.knowledge(sha)
    if address not in snapshot.entries:
        return None, f"{address} is not in the knowledge base of {sha[:12]}"
    if snapshot.needs_proof(address) and not snapshot.parts(address).proofs:  # nothing proved it: no hash of it is known
        return built.Line(
            sourced=line.sourced, how=built.MIGRATED
        ), f"it had no proof item in {sha[:12]}, where it was written: stale at birth"
    made = line_of(snapshot, then.repo_file, address, built.MIGRATED)
    return dataclasses.replace(made, sourced=line.sourced), ""


def _carry(plan: Plan, lines: dict[str, built.Line], text: str, result: tuple[built.Line | None, str]) -> bool:
    """Put what `carried` made in place of the old line: the new line, nothing when it proved nothing (stale at birth), or the old line
    kept and listed. True when the file changes."""
    done, why = result
    if done is None:
        plan.unconverted[text] = why
        return False
    if why:  # stale at birth: it proved nothing, so the entry is unbuilt, as it was
        del lines[text]
        plan.stale[text] = why
    else:
        lines[text] = done
        plan.converted.append(text)
    return True


def rebuilt(root: Path, snapshot: Snapshot, kept: Kept, history: Callable[[], History], now: Source) -> Plan:
    """The built files after the migration: old lines carried, lines kept current across a rename, lines of untracked entries deleted,
    first lines written. `history` is called only when an old line needs it."""
    plan = Plan()
    record = built.read_all(root)
    for source in sorted({snapshot.entries[a].path for a in snapshot.entries} | _sources(root)):
        lines, changed = built.read(root, source), False
        tombs = built.read_tombstones(root, source)
        for text, line in list(lines.items()):
            address = snapshot.resolve(text)
            if address is None:
                continue
            if not snapshot.tracked(address):
                del lines[text]
                plan.deleted.append(text)
                changed = True
            elif _blank(snapshot, address, line):
                del lines[text]
                plan.stale[text] = "it has no hashes and no proof item: it proved nothing"
                changed = True
            elif line.legacy:
                changed |= _carry(plan, lines, text, carried(history(), source, address, line))
            elif (now_parts := snapshot.parts(address)) and (
                (kept.hash(address, line.digest(proved=now_parts.proved), build=True) is not None and built.moved(line, now_parts))
                or line.dropped
            ):
                lines[text] = dataclasses.replace(line, own=now_parts.own, inputs=now_parts.inputs, dropped=())
                plan.refreshed.append(text)
                changed = True
        for address in sorted(a for a in snapshot.entries if snapshot.entries[a].path == source):
            if str(address) not in record and owes_baseline(snapshot, address):
                made = line_of(snapshot, now.repo_file, address, built.BASELINE)
                lines[str(address)], changed = inherit(tombs.get(str(address)), made), True  # a red run's receipts come back
                plan.baselined.append(str(address))
        if changed:
            plan.files[source] = lines
    return plan


def _sources(root: Path) -> set[str]:
    folder = root / built.BUILT
    return {file.relative_to(folder).as_posix() for file in folder.rglob("*.yml")} if folder.is_dir() else set()
