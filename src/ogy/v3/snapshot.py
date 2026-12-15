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

from ogy.v3.git_reader import GitError, RevisionReader, containing_repository, head_event_files, repository_path, repository_root
from ogy.v3.history import History, decode_history, validate_history
from ogy.v3.history_answers import reviewed_answers
from ogy.v3.identities import collision_key
from ogy.v3.model import (
    KINDS,
    ApprovalClaim,
    EffectiveAnswer,
    EffectiveView,
    Record,
    ShapeError,
    Value,
    record_data,
    shape_error,
    text_matches,
    validate_entry,
)
from ogy.v3.path_inspection import inspect_path
from ogy.v3.publication_recovery import recover_publication
from ogy.v3.qualified_ids import part_address, part_keys
from ogy.v3.reservations import removed_identities
from ogy.v3.storage_lock import reading, working_root

if TYPE_CHECKING:
    from collections.abc import Generator, Iterable


@dataclass(frozen=True)
class Context:
    format: str = "ogy-v3"
    constitution: str = "area/constitution"
    revision: str | None = "."
    requested_revision: str = "."

    def header(self) -> str:
        return f"# snapshot: {self.revision} | format: {self.format}\n"


@dataclass
class Trust:
    """Whether the subject index of the snapshots that share this object may be taken as matching their entries."""

    valid: bool = True

    def __deepcopy__(self, memo: dict[int, object]) -> Trust:
        """A deep copy is a snapshot kept apart from the check that vouched for its index: it is never trusted."""
        return Trust(valid=False)


@dataclass
class LoadError:
    subject: str
    text: str
    field_path: str = ""
    subject_collision: bool = False


def subject_items(address: str, entry: Record) -> list[tuple[str, Record]]:
    """The entry and each of its facts, states, steps and outcomes under their qualified subject."""
    subjects = [(address, entry)]
    for group in ("facts", "states"):
        for key, part in entry.mapping(group).items():
            subjects.append((f"{address}#{group}/{key}", part))
    for step in entry.records("steps"):
        identity = step.text("id")
        subjects.append((f"{address}#steps/{identity}", step))
        subjects.extend((f"{address}#outcomes/{identity}/{outcome.text('id')}", outcome) for outcome in step.records("outcomes"))
    return subjects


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
    hypothetical: bool = False
    observed_files: frozenset[Path] = field(default_factory=frozenset, repr=False, compare=False)
    storage_root: Path | None = field(default=None, repr=False, compare=False)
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
        """A detached copy whose subject index is rebuilt from the entries now, which `derive` trusts until the block ends: records
        are mutable, so an index is only known to match its entries while nobody edits them, as during one check. This snapshot is left
        as it was, except for the effective view the check computed on the copy (readers reuse it)."""
        detached = replace(self)
        detached.index_trust = Trust()
        try:
            yield detached
        finally:
            detached.index_trust.valid = False
            self.effective_view = detached.effective_view or self.effective_view
            self.answer_source = detached.answer_source or self.answer_source

    def derive(self, entries: dict[str, Record], touched: Iterable[str], **changes: object) -> Snapshot:
        """This snapshot with `entries` and `changes` in place of its own, as `replace` would build it, but adding only the `touched`
        entries (the only ones that differ from this snapshot's) instead of every entry again (ogy-e9kc). A snapshot outside
        `trusted_index` is rebuilt in full, since its entries may have changed under its index; so is an entry under an empty address,
        which `add` files under its own; so is a patch whose entries share a subject, since which of them `add` keeps depends on the
        order they come in."""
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
            for address, entry in self.entries.items()
            for scope, identity in part_keys(record_data(entry), entry.text("kind"), address, effects=False) & self.reserved_parts
        ]

    def completions(self, address: str) -> set[str]:
        return {
            subject
            for subject, record in self.subjects.items()
            if subject.startswith(f"{address}#outcomes/") and "complete" in record.child("to").data
        }

    def flows(self) -> list[Record]:
        return [entry for entry in self.entries.values() if entry.text("kind") == "flow"]


def base_path(root: Path) -> Path:
    return root.parent / "base.yml" if root.name == "entries" else root / "base.yml"


def entry_path(root: Path, address: str) -> Path:
    return root / f"{address}.yml"


def working_copy_root(root: Path, repository: Path | None = None) -> Path:
    """Validate the requested scope before following links; return the one physical storage identity."""
    requested = repository / root if repository is not None else root
    # This path selects repository scope only; it is never used for storage or locks.
    owner = working_repository(repository_path(requested), repository)
    identity = working_root(requested)
    require_contained(identity, owner)
    return identity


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
    root: Path, *, revision: str = ".", repository: Path | None = None, bootstrap: bool = False, recover: bool = True
) -> Snapshot:
    """Internal reader: caller supplies the canonical working-copy root under its lock, or an isolated staging root."""
    snapshot = Snapshot(
        context=Context(revision="." if revision == "." else None, requested_revision=revision), repository=repository, storage_root=root
    )
    try:
        if revision != ".":
            # A Git tree path must not follow the checkout's symlinks.
            root = repository_path(root, repository)
            snapshot.storage_root = root
        if revision == "." and recover:
            recover_publication(root)
        files = snapshot_files(root, revision, snapshot, bootstrap=bootstrap)
    except (OSError, UnicodeError, ValueError, GitError, any_yaml.YAMLError) as error:
        snapshot.errors.append(LoadError(str(root), str(error)))
        return snapshot
    identities: dict[str, Path] = {}
    history_files = {path: content for path, content in files.items() if path.relative_to(root).parts[0] == "history"}
    for path, content in sorted(files.items()):
        if path in history_files:
            continue
        try:
            relative = path.relative_to(root)
            if ledger_path(relative):
                shape_error("legacy removed.yml requires version-specific conversion to history events")
            # Plain values are a subset of v3 Value; mutable containers are invariant.
            data = cast("Value", any_yaml.load_plain(content.decode("utf-8")))
            entry = read_entry(data, path, root)
            identity = entry.text("id")
            unique_identity(identity, identities)
            identities[identity] = path
            snapshot.add(entry)
        except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
            field_path = error.field_path if isinstance(error, ShapeError) else ""
            subject = path.relative_to(root).with_suffix("").as_posix()
            snapshot.errors.append(LoadError(subject, f"{path}: {error}", field_path))
    try:
        history = decode_history(history_files, root)
        validate_history(history, snapshot.entries)
        history = history.reviewed(snapshot.entries)
        reviewed_answers(history, snapshot.entries)
        reserved, parts = removed_identities(history, snapshot.entries)
        snapshot.history = history
        snapshot.reserved_ids, snapshot.reserved_parts = reserved, parts
    except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
        snapshot.errors.append(LoadError("history", str(error)))
    return snapshot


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
        files = {path: path.read_bytes() for path in paths}
    else:
        files = revision_files(root, base, revision, snapshot)
    snapshot.observed_files = frozenset(files)
    snapshot.context = replace(read_context(files.pop(base, None), snapshot.context.revision or revision), requested_revision=revision)
    if revision == ".":
        for path, content in head_event_files(root, repository).items():
            if files.get(path) != content:
                shape_error(f"immutable history event at HEAD is missing or changed: {path}")
    return files


def discovery_error(error: OSError) -> None:
    message = f"snapshot discovery failed: {error}"
    raise ValueError(message) from error


def classify_root(root: Path, *, bootstrap: bool) -> bool:
    """Inspect once; only a genuinely absent bootstrap root can have no entries."""
    unavailable = "entry directory unavailable"
    inspected = inspect_path(root)
    if inspected is None and bootstrap:
        return False
    if inspected is None or not stat.S_ISDIR(inspected.st_mode):
        raise ValueError(unavailable)
    return True


def discovered_directory(path: Path, root: Path) -> bool:
    inspected = inspect_path(path, follow_symlinks=False)
    if inspected is None:
        message = f"snapshot path disappeared during discovery: {path}"
        raise ValueError(message)
    if path.is_relative_to(root / "history") and stat.S_ISLNK(inspected.st_mode):
        message = f"history path must not be a symlink: {path}"
        raise ValueError(message)
    return stat.S_ISDIR(inspected.st_mode)


def working_paths(root: Path, repository: Path | None, *, bootstrap: bool = False) -> set[Path]:
    paths = set()
    try:
        require_contained(root, repository)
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
    for path in paths:
        if ledger_path(path.relative_to(root)):
            inspected = inspect_path(path, follow_symlinks=False)
            if inspected is None or not stat.S_ISREG(inspected.st_mode):
                message = f"snapshot ledger {path} is not a regular file"
                raise ValueError(message)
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
