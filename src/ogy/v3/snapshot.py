"""Load a v3 snapshot without touching the supplied files."""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass, field, replace
from typing import cast
lazy from pathlib import Path

import any_yaml

from ogy.removed import FILE as REMOVED_FILE
from ogy.removed import Item, find_reuse, is_part
from ogy.removed import parse as parse_removed
from ogy.v3.git_reader import GitError, RevisionReader, repository_root
from ogy.v3.history import History, decode_history, validate_history
from ogy.v3.identities import collision_key
from ogy.v3.model import (
    KINDS,
    ApprovalClaim,
    EffectiveAnswer,
    EffectiveView,
    Record,
    ShapeError,
    Value,
    text_matches,
    validate_entry,
)
from ogy.v3.storage_lock import reading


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


@dataclass
class Snapshot:
    entries: dict[str, Record] = field(default_factory=dict)
    subjects: dict[str, Record] = field(default_factory=dict)
    errors: list[LoadError] = field(default_factory=list)
    context: Context = field(default_factory=Context)
    answers: tuple[EffectiveAnswer, ...] | None = None
    approval_claims: tuple[ApprovalClaim, ...] = ()
    reserved_ids: frozenset[str] = frozenset()
    reserved_parts: tuple[tuple[str, Item], ...] = ()
    allocated_ids: frozenset[tuple[str, str]] = frozenset()
    repository: Path | None = None
    reviewed_answers: tuple[EffectiveAnswer, ...] | None = None
    selection_origins: dict[str, Record | None] = field(default_factory=dict)
    history: History = field(default_factory=History)
    hypothetical: bool = False
    effective_view: EffectiveView | None = field(default=None, init=False, repr=False, compare=False)
    answer_source: tuple[EffectiveAnswer, ...] | None = field(default=None, init=False, repr=False, compare=False)
    inline_source: tuple[tuple[str, tuple[object, ...]], ...] = field(default=(), init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        entries = self.entries
        self.entries = {}
        self.subjects = {}
        self.errors = list(self.errors)
        for address, entry in entries.items():
            self.add(entry, address)

    def add(self, entry: Record, address: str = "") -> None:
        self.effective_view = None
        address = address or entry.address
        subjects = [(address, entry)]
        for group in ("facts", "states"):
            for key, part in entry.mapping(group).items():
                subjects.append((f"{address}#{group}/{key}", part))
        for step in entry.records("steps"):
            identity = step.text("id")
            subjects.append((f"{address}#steps/{identity}", step))
            subjects.extend((f"{address}#outcomes/{identity}/{outcome.text('id')}", outcome) for outcome in step.records("outcomes"))
        seen = set(self.subjects)
        duplicates = []
        for subject, _ in subjects:
            if subject in seen:
                duplicates.append(LoadError(subject, f"duplicate qualified subject {subject}", subject_collision=True))
            seen.add(subject)
        if duplicates:
            self.errors.extend(duplicates)
            return
        self.entries[address] = entry
        self.subjects.update(subjects)

    def reused_parts(self) -> list[LoadError]:
        """Compare live qualified parts with v1 ledgers without flattening their identities."""
        errors = []
        for home, item in self.reserved_parts:
            live = {}
            for owner, entry in self.entries.items():
                if entry.text("area") != home.rsplit("/", 1)[-1]:
                    continue
                parent = f"{home}/{owner}"
                for group, kind in (("facts", "fact"), ("states", "state")):
                    live.update((f"{parent}/{kind}/{key}", f"{owner}#{group}/{key}") for key in entry.mapping(group))
                for group, kind in (("steps", "step"), ("options", "option"), ("entries", "entry")):
                    parts = entry.options() if group == "options" else entry.records(group)
                    for part in parts:
                        identity = part.text("id")
                        address = f"{parent}/{kind}/{identity}"
                        live[address] = f"{owner}#{group}/{identity}"
                        if group == "steps":
                            live.update(
                                (f"{address}/outcome/{outcome.text('id')}", f"{owner}#outcomes/{identity}/{outcome.text('id')}")
                                for outcome in part.records("outcomes")
                            )
            errors.extend(LoadError(live[problem.address], problem.detail) for problem in find_reuse([item], live))
        return errors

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


def load(root: Path, *, revision: str = ".", repository: Path | None = None, bootstrap: bool = False) -> Snapshot:
    if revision != ".":
        return load_locked(root, revision=revision, repository=repository, bootstrap=bootstrap)
    target = (repository / root) if repository is not None else root
    with reading(target):
        return load_locked(root, repository=repository, bootstrap=bootstrap)


def load_locked(root: Path, *, revision: str = ".", repository: Path | None = None, bootstrap: bool = False) -> Snapshot:
    """Internal reader: caller holds the working-copy lock or owns an isolated staging directory."""
    snapshot = Snapshot(context=Context(revision="." if revision == "." else None, requested_revision=revision), repository=repository)
    try:
        if repository is not None:
            root = repository / root
        root = Path(os.path.normpath(root.absolute()))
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
                home = relative.as_posix()
                ledgers, problems = parse_removed({home: content.decode("utf-8")})
                snapshot.errors.extend(LoadError(home, f"{path}: {problem.detail}") for problem in problems)
                # design-v3 event-history reservations await a history adapter; the durable ledger supplies them today.
                for home, ledger in ledgers.items():
                    snapshot.reserved_ids |= frozenset(
                        collision_key(item.id.rsplit("/", 1)[-1]) for item in ledger.items if not is_part(item.id, home)
                    )
                    snapshot.reserved_parts += tuple((home, item) for item in ledger.items if is_part(item.id, home))
                continue
            if relative.name == REMOVED_FILE and not (len(relative.parts) == 2 and relative.parts[0] in KINDS):
                # v1 ignores removed.yml at every depth, even outside its reservation homes.
                continue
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
        snapshot.history = decode_history(history_files, root)
        validate_history(snapshot.history, snapshot.entries)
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
    if revision == ".":
        repository = working_repository(root, snapshot.repository)
        paths = working_paths(root, repository, bootstrap=bootstrap)
        if base.exists():
            paths.add(base)
        for path in paths:
            require_contained(path, repository)
        files = {path: path.read_bytes() for path in paths}
    else:
        files = revision_files(root, base, revision, snapshot)
    snapshot.context = replace(read_context(files.pop(base, None), snapshot.context.revision or revision), requested_revision=revision)
    return files


def discovery_error(error: OSError) -> None:
    message = f"snapshot discovery failed: {error}"
    raise ValueError(message) from error


def classify_root(root: Path, *, bootstrap: bool) -> bool:
    """Inspect once; only a genuinely absent bootstrap root can have no entries."""
    unavailable = "entry directory unavailable"
    try:
        mode = root.stat().st_mode
    except FileNotFoundError as error:
        if bootstrap:
            try:
                root.lstat()
            except FileNotFoundError:
                return False
        raise ValueError(unavailable) from error
    if not stat.S_ISDIR(mode):
        raise ValueError(unavailable)
    return True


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
                    is_directory = entry.is_dir(follow_symlinks=False)
                    if path.is_relative_to(root / "history") and entry.is_symlink():
                        message = f"history path must not be a symlink: {path}"
                        raise ValueError(message)
                    if is_directory:
                        pending.append(path)
                    # Include YAML directories for the reader to refuse; follow no directory links.
                    if entry.name.endswith(".yml"):
                        paths.add(path)
        except OSError as error:
            discovery_error(error)
    for path in paths:
        if ledger_path(path.relative_to(root)) and (path.is_symlink() or not path.is_file()):
            message = f"snapshot ledger {path} is not a regular file"
            raise ValueError(message)
    return paths


def ledger_path(relative: Path) -> bool:
    """Recognize v1's two home depths without stealing kind/removed.yml entries."""
    return relative.name == REMOVED_FILE and len(relative.parts) in (2, 3) and not (len(relative.parts) == 2 and relative.parts[0] in KINDS)


def working_repository(root: Path, selected: Path | None) -> Path | None:
    if selected is not None:
        return repository_root(selected).resolve()
    try:
        repository = repository_root(Path.cwd()).resolve()
    except OSError, ValueError, GitError:
        return None
    # Standalone snapshots outside cwd's repository remain usable without --repo.
    return repository if root.is_relative_to(repository) else None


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
