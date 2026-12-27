"""Load a v3 snapshot, recovering interrupted working-copy publication under its lock."""

from __future__ import annotations

import os
import stat
from contextlib import contextmanager
from copy import copy
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, cast
lazy from pathlib import Path

import any_yaml

from ogy.entries.check_scope import Trust, active_trust
from ogy.entries.identities import collision_key
from ogy.entries.model import (
    KINDS,
    ApprovalClaim,
    EffectiveAnswer,
    EffectiveView,
    Record,
    ShapeError,
    Value,
    shape_error,
    text_matches,
    validate_entry,
)
from ogy.entries.qualified_ids import part_address, reused_part_keys, subject_items
from ogy.events.history import History, decode_history, validate_history
from ogy.events.history_answers import reviewed_answers
from ogy.events.history_keys import HISTORY_DIRECTORY
from ogy.events.history_moves import followed_entries
from ogy.events.returns import removed_identities
from ogy.storage.git_reader import GitError, RevisionReader, containing_repository, head_event_files, repository_path, repository_root
from ogy.storage.leftovers import leftovers
from ogy.storage.path_inspection import (
    MissingRootError,
    base_path,
    classify_root,
    discovery_error,
    document_root,
    entry_path,
    inspect_path,
    mcp_problem,
    read_document,
    refuse_legacy,
    stray_files,
)
from ogy.storage.publication_recovery import recover_publication
from ogy.storage.reuse import remember, reuse
from ogy.storage.storage_lock import reading, working_root
from ogy.storage.unmerged import from_history, same_content, unmerged_causes, unmerged_in, unreadable_line

if TYPE_CHECKING:
    from collections.abc import Generator, Iterable

    from ogy.storage.reuse import Parsed


@dataclass(frozen=True)
class Context:
    format: str = "ogy-v3"
    constitution: str = "area/constitution"
    revision: str | None = "."
    requested_revision: str = "."

    def header(self) -> str:
        return f"# snapshot: {self.revision} | format: {self.format}\n"


@dataclass
class LoadError:
    subject: str
    text: str
    field_path: str = ""
    subject_collision: bool = False
    missing_root: bool = False


@dataclass
class Snapshot:
    entries: dict[str, Record] = field(default_factory=dict)
    subjects: dict[str, Record] = field(default_factory=dict)
    errors: list[LoadError] = field(default_factory=list)
    context: Context = field(default_factory=Context)
    answers: tuple[EffectiveAnswer, ...] | None = None
    approval_claims: tuple[ApprovalClaim, ...] = ()
    reserved_ids: frozenset[str] = frozenset()
    reserved_parts: frozenset[tuple[str, str]] = frozenset()
    allocated_ids: frozenset[tuple[str, str]] = frozenset()
    repository: Path | None = None
    selection_origins: dict[str, Record | None] = field(default_factory=dict)
    history: History = field(default_factory=History)
    forks: dict[str, tuple[str, ...]] = field(default_factory=dict)
    unmerged: frozenset[str] = frozenset()  # read from history, their files still hold conflict markers
    two_ways: tuple[Path, ...] = ()  # content files Git left with markers around two spellings of one content
    hypothetical: bool = False
    recovery_notices: tuple[str, ...] = field(default=(), repr=False, compare=False)
    observed_files: frozenset[Path] = field(default_factory=frozenset, repr=False, compare=False)
    storage_root: Path | None = field(default=None, repr=False, compare=False)
    stray_files: tuple[str, ...] = field(default=(), repr=False, compare=False)
    parsed: Parsed | None = field(default=None, repr=False, compare=False)
    mcp_problem: str = field(default="", repr=False, compare=False)
    index_trust: Trust | None = field(default=None, init=False, repr=False, compare=False)
    effective_view: EffectiveView | None = field(default=None, init=False, repr=False, compare=False)
    answer_source: tuple[tuple[EffectiveAnswer, ...] | None, History] | None = field(default=None, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        entries = self.entries
        self.entries = {}
        self.subjects = {}
        self.errors = list(self.errors)
        for address, entry in entries.items():
            self.add(entry, address)

    @contextmanager
    def trusted_index(self) -> Generator[Snapshot]:
        """Trust a detached index and pure record work until the block ends, even on failure; records must remain unchanged.
        Only the computed effective view is retained by this snapshot."""
        detached = replace(self)
        detached.index_trust = Trust()
        token = active_trust.set(detached.index_trust)
        try:
            yield detached
        finally:
            active_trust.reset(token)
            detached.index_trust.valid = False
            detached.index_trust.memo.clear()
            self.effective_view = detached.effective_view or self.effective_view
            self.answer_source = detached.answer_source or self.answer_source

    def derive(self, entries: dict[str, Record], touched: Iterable[str], **changes: object) -> Snapshot:
        """Index only touched entries during a check (ogy-e9kc). Rebuild outside `trusted_index`, for empty addresses, or subjects whose
        survivor depends on insertion order."""
        touched = list(touched)
        if self.index_trust is None or not self.index_trust.valid or not all(touched):
            return replace(self, entries=entries, subjects={}, **changes)
        derived = copy(self)
        derived.entries, derived.subjects = entries, dict(self.subjects)
        derived.effective_view = derived.answer_source = None
        for name, value in changes.items():
            setattr(derived, name, value)
        derived.errors = list(derived.errors)
        for address in touched:
            if (old := self.entries.get(address)) is not None:
                for subject, _ in subject_items(address, old):
                    derived.subjects.pop(subject, None)
        for address in touched:
            if (new := entries.get(address)) is not None and not derived.add(new, address):
                return replace(self, entries=entries, subjects={}, **changes)
        return derived

    def add(self, entry: Record, address: str = "") -> bool:
        """Index the entry under its qualified subjects; False (and an error) when one of them is already taken."""
        self.effective_view = None
        address = address or entry.address
        subjects = subject_items(address, entry)
        seen = set(self.subjects)
        duplicates = []
        for subject, _ in subjects:
            if subject in seen:
                duplicates.append(LoadError(subject, f"duplicate qualified subject {subject}", subject_collision=True))
            seen.add(subject)
        if duplicates:
            self.errors.extend(duplicates)
            return False
        self.entries[address] = entry
        self.subjects.update(subjects)
        return True

    def reused_parts(self) -> list[LoadError]:
        """A qualified identity remains reserved across placement changes."""
        return [
            LoadError(part_address(scope, identity), "removed qualified identity cannot be reused")
            for scope, identity in reused_part_keys(self)
            # While an entry is open its file is whichever side Git kept: the choice, not the file, says whether the part is back.
            if part_address(scope, identity).partition("#")[0] not in self.forks
        ]

    def completions(self, address: str) -> set[str]:
        return {
            subject
            for subject, record in self.subjects.items()
            if subject.startswith(f"{address}#outcomes/") and "complete" in record.child("to").data
        }

    def flows(self) -> list[Record]:
        return [entry for entry in self.entries.values() if entry.text("kind") == "flow"]


def working_copy_root(root: Path, repository: Path | None = None) -> Path:
    """Validate the requested scope before following links; return the one physical storage identity."""
    requested = (repository / root if repository is not None else root).absolute()
    owner = working_repository(repository_path(requested), repository)
    require_contained(requested, owner)
    return working_root(requested, owner)


def load(root: Path, *, revision: str = ".", repository: Path | None = None, bootstrap: bool = False) -> Snapshot:
    if revision != ".":
        return load_locked(root, revision=revision, repository=repository, bootstrap=bootstrap)
    try:
        target = working_copy_root(root, repository)
    except (OSError, ValueError, GitError) as error:
        return Snapshot(errors=[LoadError(str(root), str(error))], repository=repository, storage_root=root)
    with reading(target):
        return load_locked(target, repository=repository, bootstrap=bootstrap)


def load_locked(
    root: Path,
    *,
    revision: str = ".",
    repository: Path | None = None,
    bootstrap: bool = False,
    recover: bool = True,
    known: Snapshot | None = None,
) -> Snapshot:
    """Internal reader: caller supplies the canonical working-copy root under its lock, or an isolated staging root.

    `known` is an earlier load in this command: files that are byte for byte what it read are not parsed again."""
    snapshot = Snapshot(
        context=Context(revision="." if revision == "." else None, requested_revision=revision), repository=repository, storage_root=root
    )
    try:
        if revision != ".":
            # A Git tree path must not follow the checkout's symlinks.
            root = document_root(repository_path(root, repository))
            snapshot.storage_root = root
        if revision == "." and recover:
            snapshot.recovery_notices = recover_publication(root)
        files = snapshot_files(root, revision, snapshot, bootstrap=bootstrap)
    except MissingRootError as error:
        snapshot.errors.append(LoadError(str(root), str(error), missing_root=True))
        return snapshot
    except (OSError, UnicodeError, ValueError, GitError, any_yaml.YAMLError) as error:
        snapshot.errors.append(LoadError(str(root), str(error)))
        # Only a file that does not read is put to Git: a base of another format is what it says it is.
        if revision == "." and isinstance(error, (ShapeError, any_yaml.YAMLError)) and (causes := unmerged_causes(root)):
            snapshot.errors = [LoadError(str(root), line) for line in causes]
        return snapshot
    if reuse(snapshot, known, files, root):
        return snapshot
    identities: dict[str, Path] = {}
    history_files = {path: content for path, content in files.items() if path.relative_to(root).parts[0] == HISTORY_DIRECTORY}
    unread: dict[Path, LoadError] = {}
    for path, content in sorted(files.items()):
        if path in history_files:
            continue
        try:
            relative = path.relative_to(root)
            if ledger_path(relative):
                shape_error("legacy removed.yml requires version-specific conversion to history events")
            # Plain values are a subset of v3 Value; mutable containers are invariant.
            data = cast("Value", any_yaml.load_plain(content.decode("utf-8")))
            add_entry(snapshot, read_entry(data, path, root), path, identities)
        except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
            field_path = error.field_path if isinstance(error, ShapeError) else ""
            subject = path.relative_to(root).with_suffix("").as_posix()
            unread[path] = LoadError(subject, f"{path}: {error}", field_path)
    read_history(snapshot, root, history_files, {path: (files[path], error) for path, error in unread.items()}, identities)
    remember(snapshot, files, root)
    return snapshot


def read_history(
    snapshot: Snapshot,
    root: Path,
    history_files: dict[Path, bytes],
    unread: dict[Path, tuple[bytes, LoadError]],
    identities: dict[str, Path],
) -> None:
    """Read and validate the history, first adding from it the entries Git left unmerged."""
    working = snapshot.context.revision == "."  # a commit read is left as it is
    try:
        read = {path: same_content(path, content) for path, content in history_files.items()}
        snapshot.two_ways = tuple(sorted(path for path in read if read[path] != history_files[path]))
        history = decode_history(read, root)
        conflicts = {path: content for path, (content, _) in unread.items()} if working else {}
        opened = stand_in(snapshot, root, conflicts, history, identities)
        snapshot.errors.extend(error for _, error in unread.values() if error.subject not in opened)
        snapshot.entries.update(followed_entries(snapshot.entries, history.stored_events))
        validate_history(history, snapshot.entries, forks=snapshot.forks)
        for address, tips in opened.items():
            snapshot.forks.setdefault(address, tips)
        snapshot.unmerged = frozenset(opened)
        history = history.reviewed(snapshot.entries)
        reviewed_answers(history, snapshot.entries)
        reserved, parts = removed_identities(history, snapshot.entries)
        snapshot.history = history
        snapshot.reserved_ids, snapshot.reserved_parts = reserved, parts
    except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
        snapshot.forks.clear()  # forks name events of a history that was not kept
        snapshot.errors.extend(found for _, found in unread.values() if found not in snapshot.errors)
        snapshot.errors.append(LoadError("history", str(error)))
        if working and (causes := unmerged_causes(root)):
            snapshot.errors = [LoadError("history", line) for line in causes]
        elif working and (left := leftovers(root, history_files, snapshot.entries)):
            line = f"these files are left from a cancelled merge and can be deleted: {', '.join(map(str, left))}"
            snapshot.errors.insert(0, LoadError("history", line))


def add_entry(snapshot: Snapshot, entry: Record, path: Path, identities: dict[str, Path]) -> None:
    identity = entry.text("id")
    unique_identity(identity, identities)
    identities[identity] = path
    snapshot.add(entry)


def stand_in(
    snapshot: Snapshot, root: Path, unread: dict[Path, bytes], history: History, identities: dict[str, Path]
) -> dict[str, tuple[str, ...]]:
    """Add the entries Git left unmerged from their history; each with the events its settlement follows."""
    marked = {path for path, content in unread.items() if b"<<<<<<< " in content}
    conflicted = unmerged_in(root) if marked else frozenset()
    opened: dict[str, tuple[str, ...]] = {}
    for path in sorted(conflicted & marked):
        address = path.relative_to(root).with_suffix("").as_posix()
        try:
            entry, tips = from_history(root, path, unread[path], history, snapshot.entries)
            add_entry(snapshot, entry, path, identities)
        except (UnicodeError, ValueError, any_yaml.YAMLError) as error:
            snapshot.errors.append(LoadError(address, unreadable_line(root, path, error, history, snapshot.entries)))
            continue
        opened[address] = tips
    return opened


def read_context(content: bytes | None, revision: str) -> Context:
    if content is None:
        return Context(revision=revision)
    value = cast("Value", any_yaml.load_plain(content.decode("utf-8")))
    return validate_context(value, revision)


def validate_context(value: Value, revision: str = ".") -> Context:
    """Validate the base envelope shared by the reader and API candidate checks."""
    if not isinstance(value, dict) or not {"format", "constitution"} <= set(value) or set(value) - {"format", "constitution"}:
        message = "base.yml requires exactly format and constitution"
        raise ValueError(message)
    if value["format"] != "ogy-v3":
        message = "unsupported format in base.yml; expected ogy-v3"
        raise ValueError(message)
    constitution = value["constitution"]
    if not isinstance(constitution, str) or not constitution.startswith("area/") or not text_matches(constitution[5:], "id"):
        message = "base.yml constitution must name an area/id"
        raise ValueError(message)
    return Context(constitution=constitution, revision=revision)


def snapshot_files(root: Path, revision: str, snapshot: Snapshot, *, bootstrap: bool = False) -> dict[Path, bytes]:
    base = base_path(root)
    repository = None
    if revision == ".":
        repository = working_repository(root, snapshot.repository)
        paths = working_paths(root, repository, bootstrap=bootstrap)
        if inspect_path(base) is not None:
            paths.add(base)
        for path in paths:
            require_contained(path, repository)
        files = {path: read_document(path) for path in paths}
        if repository is not None and not bootstrap:
            snapshot.stray_files = stray_files(root, repository)
            snapshot.mcp_problem = mcp_problem(repository)
    else:
        files = revision_files(root, base, revision, snapshot)
    snapshot.observed_files = frozenset(files)
    snapshot.context = replace(read_context(files.pop(base, None), snapshot.context.revision or revision), requested_revision=revision)
    if revision == ".":
        for path, content in head_event_files(root, repository).items():
            if files.get(path) != content:
                shape_error(f"immutable history event at HEAD is missing or changed: {path}")
    return files


def discovered_directory(path: Path, root: Path) -> bool:
    inspected = inspect_path(path, follow_symlinks=False)
    if inspected is None:
        message = f"snapshot path disappeared during discovery: {path}"
        raise ValueError(message)
    if path.is_relative_to(root / HISTORY_DIRECTORY) and stat.S_ISLNK(inspected.st_mode):
        message = f"history path must not be a symlink: {path}"
        raise ValueError(message)
    return stat.S_ISDIR(inspected.st_mode)


def working_paths(root: Path, repository: Path | None, *, bootstrap: bool = False) -> set[Path]:
    paths = set()
    try:
        require_contained(root, repository)
        refuse_legacy(root, lambda path: inspect_path(path, follow_symlinks=False) is not None)
        if not classify_root(root, bootstrap=bootstrap):
            return paths
    except OSError as error:
        discovery_error(error)
    pending = [root]
    while pending:
        directory = pending.pop()
        try:
            require_contained(directory, repository)
            with os.scandir(directory) as entries:
                for entry in entries:
                    path = directory / entry.name
                    if discovered_directory(path, root):
                        pending.append(path)
                    # Include YAML directories for the reader to refuse; follow no directory links.
                    if entry.name.endswith(".yml"):
                        paths.add(path)
        except OSError as error:
            discovery_error(error)
    return paths


def ledger_path(relative: Path) -> bool:
    """Recognize legacy evidence without stealing a normal kind/removed.yml entry."""
    return relative.name == "removed.yml" and not (len(relative.parts) == 2 and relative.parts[0] in KINDS)


def working_repository(root: Path, selected: Path | None) -> Path | None:
    if selected is not None:
        return repository_root(selected).resolve()
    repository = containing_repository(Path.cwd())
    # Standalone snapshots outside cwd's repository remain usable without --repo.
    return repository if repository is not None and root.is_relative_to(repository) else None


def require_contained(path: Path, repository: Path | None) -> None:
    if repository is not None and not path.resolve().is_relative_to(repository):
        message = f"snapshot target outside repository: {path}"
        raise ValueError(message)


def revision_files(root: Path, base: Path, revision: str, snapshot: Snapshot) -> dict[Path, bytes]:
    reader = RevisionReader.open(revision, targets=(root, base), start=snapshot.repository)
    repo = reader.root
    snapshot.context = replace(snapshot.context, revision=reader.commit)
    tree = reader.tree()
    relative = root.relative_to(repo)
    reader.require_directory(tree, relative)
    present = {parent.as_posix() for name in tree.files for parent in (Path(name), *Path(name).parents)}
    refuse_legacy(root, lambda path: path.relative_to(repo).as_posix() in present)
    prefix = "" if relative == Path() else relative.as_posix() + "/"
    base_name = base.relative_to(repo).as_posix()
    paths = [path for path in tree.files if path.startswith(prefix) and path.endswith(".yml")]
    for path in tree.files:
        if not path.startswith(prefix):
            continue
        for parent in Path(path).parents:
            if parent.as_posix().startswith(prefix) and ledger_path(parent.relative_to(relative)):
                message = f"snapshot ledger {parent} is a directory at requested revision {revision} (commit {reader.commit})"
                raise ValueError(message)
    if not paths:
        message = f"entry directory unavailable at revision: {revision}"
        raise ValueError(message)
    if base_name in tree.files:
        paths.append(base_name)
    files: dict[Path, bytes] = {}
    for path, content in tree.read_many(paths).items():
        if content is None:
            message = f"snapshot file unavailable: {path}"
            raise ValueError(message)
        files[base if path == base_name else root / Path(path).relative_to(relative)] = content
    return files


def unique_identity(identity: str, identities: dict[str, Path]) -> None:
    previous = next((name for name in identities if collision_key(name) == collision_key(identity)), None)
    if previous is not None:
        message = f"identity {identity} already used by {identities[previous]}"
        raise ValueError(message)


def read_entry(data: Value, path: Path, root: Path) -> Record:
    entry = validate_entry(data)
    # Built here: decision software/storage/decision/v3-entry-envelope
    if path != entry_path(root, entry.address):
        message = f"path must match identity {entry.address}.yml"
        raise ValueError(message)
    return entry
