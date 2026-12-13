"""Load a v3 snapshot without touching the supplied files."""

from __future__ import annotations

import math
import os
from dataclasses import dataclass, field, replace
lazy from pathlib import Path

import any_yaml
from git_porcelain import GitError, MissingRevision, RealRepo, Tree

from ogy.v3.identities import collision_key
from ogy.v3.model import (
    ApprovalClaim,
    EffectiveAnswer,
    EffectiveView,
    EvidenceClaim,
    Record,
    ShapeError,
    Value,
    text_matches,
    validate_entry,
)
from ogy.v3.protection_records import Authority


class SnapshotUsageError(Exception):
    """The requested revision or target cannot identify a commit snapshot."""


@dataclass(frozen=True)
class TrustedRunner:
    name: str
    path: str
    timeout: float


@dataclass(frozen=True)
class Context:
    format: str = "ogy-v3"
    constitution: str = "area/constitution"
    revision: str | None = "."
    requested_revision: str = "."
    trusted_runners: tuple[TrustedRunner, ...] = ()

    def header(self) -> str:
        return f"# snapshot: {self.revision} | format: {self.format}\n"


@dataclass
class LoadError:
    subject: str
    text: str
    field_path: str = ""


@dataclass
class Snapshot:
    entries: dict[str, Record] = field(default_factory=dict)
    subjects: dict[str, Record] = field(default_factory=dict)
    errors: list[LoadError] = field(default_factory=list)
    context: Context = field(default_factory=Context)
    answers: tuple[EffectiveAnswer, ...] | None = None
    approval_claims: tuple[ApprovalClaim, ...] = ()
    evidence_claims: tuple[EvidenceClaim, ...] = ()
    requested_contracts: tuple[tuple[str, int], ...] = ()
    execution_tree: Tree | None = None
    reserved_ids: frozenset[str] = frozenset()
    authority: Authority = field(default_factory=Authority)
    effective_view: EffectiveView | None = field(default=None, init=False, repr=False, compare=False)
    answer_source: tuple[EffectiveAnswer, ...] | None = field(default=None, init=False, repr=False, compare=False)
    inline_source: tuple[tuple[str, tuple[object, ...]], ...] = field(default=(), init=False, repr=False, compare=False)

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
                duplicates.append(LoadError(subject, f"duplicate qualified subject {subject}"))
            seen.add(subject)
        if duplicates:
            self.errors.extend(duplicates)
            return
        self.entries[address] = entry
        self.subjects.update(subjects)

    def completions(self, address: str) -> set[str]:
        return {
            subject
            for subject, record in self.subjects.items()
            if subject.startswith(f"{address}#outcomes/") and "complete" in record.child("to").data
        }

    def flows(self) -> list[Record]:
        return [entry for entry in self.entries.values() if entry.text("kind") == "flow"]


def yaml_value(value: object) -> Value:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, list):
        return [yaml_value(item) for item in value]
    if isinstance(value, dict) and all(isinstance(key, str) for key in value):
        return {str(key): yaml_value(item) for key, item in value.items()}
    message = "only text-keyed mappings, lists and scalar business values are allowed"
    raise ValueError(message)


def load(root: Path, *, revision: str = ".") -> Snapshot:
    snapshot = Snapshot(context=Context(revision="." if revision == "." else None, requested_revision=revision))
    try:
        root = Path(os.path.normpath(root.absolute()))
        files = snapshot_files(root, revision, snapshot)
    except (OSError, UnicodeError, ValueError, GitError, any_yaml.YAMLError) as error:
        snapshot.errors.append(LoadError(str(root), str(error)))
        return snapshot
    identities: dict[str, Path] = {}
    for path, content in sorted(files.items()):
        try:
            data = yaml_value(any_yaml.load(content.decode("utf-8")))
            entry = read_entry(data, path, root)
            identity = entry.text("id")
            unique_identity(identity, identities)
            identities[identity] = path
            snapshot.add(entry)
        except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
            field_path = error.field_path if isinstance(error, ShapeError) else ""
            subject = path.relative_to(root).with_suffix("").as_posix()
            snapshot.errors.append(LoadError(subject, f"{path}: {error}", field_path))
    return snapshot


def read_context(content: bytes | None, revision: str) -> Context:
    if content is None:
        return Context(revision=revision)
    value = yaml_value(any_yaml.load(content.decode("utf-8")))
    if (
        not isinstance(value, dict)
        or not {"format", "constitution"} <= set(value)
        or set(value) - {"format", "constitution", "trusted_runners"}
    ):
        message = "base.yml requires format and constitution; optional trusted_runners"
        raise ValueError(message)
    if value["format"] != "ogy-v3":
        message = "unsupported format in base.yml; expected ogy-v3"
        raise ValueError(message)
    constitution = value["constitution"]
    if not isinstance(constitution, str) or not constitution.startswith("area/") or not text_matches(constitution[5:], "id"):
        message = "base.yml constitution must name an area/id"
        raise ValueError(message)
    return Context(constitution=constitution, revision=revision, trusted_runners=read_runners(value.get("trusted_runners", {})))


def read_runners(value: Value) -> tuple[TrustedRunner, ...]:
    if not isinstance(value, dict):
        message = "trusted_runners must map names to path and timeout"
        raise ShapeError(message, "trusted_runners")
    runners = []
    for name, config in value.items():
        if not name.strip() or not isinstance(config, dict) or set(config) != {"path", "timeout"}:
            message = "trusted runner requires a name, path and timeout"
            raise ValueError(message)
        path, timeout = config["path"], config["timeout"]
        if not isinstance(path, str) or not path or Path(path).is_absolute() or ".." in Path(path).parts:
            message = "trusted runner path must be inside the revision tree"
            raise ValueError(message)
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
            message = "trusted runner timeout must be finite and positive"
            raise ValueError(message)
        runners.append(TrustedRunner(name, path, float(timeout)))
    return tuple(runners)


def snapshot_files(root: Path, revision: str, snapshot: Snapshot) -> dict[Path, bytes]:
    base = root.parent / "base.yml" if root.name == "entries" else root / "base.yml"
    if revision == ".":
        if not root.is_dir():
            message = "entry directory unavailable"
            raise ValueError(message)
        paths = set(root.rglob("*.yml"))
        if base.exists():
            paths.add(base)
        files = {path: path.read_bytes() for path in paths}
    else:
        files = revision_files(root, base, revision, snapshot)
    snapshot.context = replace(read_context(files.pop(base, None), snapshot.context.revision or revision), requested_revision=revision)
    return files


def inspection_repo(path: Path) -> RealRepo:
    # Replacement refs must never substitute content absent from the named commit.
    return RealRepo(path, ambient=os.environ, env={"GIT_NO_REPLACE_OBJECTS": "1"})


def revision_files(root: Path, base: Path, revision: str, snapshot: Snapshot) -> dict[Path, bytes]:
    cwd = Path.cwd()
    discovery = inspection_repo(cwd)
    repo = Path(discovery.run(cwd, "rev-parse", "--show-toplevel", pin=False).out.strip())
    if not root.is_relative_to(repo) or not base.is_relative_to(repo):
        message = f"snapshot target outside repository: {root}"
        raise SnapshotUsageError(message)
    repository = inspection_repo(repo)
    try:
        commit = repository.commit(revision)
    except MissingRevision as error:
        exists = repository.try_run(repo, "rev-parse", "--verify", "--end-of-options", revision)
        if exists.rc:
            message = f"revision unavailable: {revision}"
            raise ValueError(message) from error
        message = f"revision must name a commit: {revision}"
        raise SnapshotUsageError(message) from error
    snapshot.context = replace(snapshot.context, revision=str(commit))
    tree = repository.tree(str(commit))
    if tree is None:
        message = f"revision unavailable: {revision}"
        raise ValueError(message)
    snapshot.execution_tree = tree
    relative = root.relative_to(repo)
    prefix = "" if relative == Path() else relative.as_posix() + "/"
    base_name = base.relative_to(repo).as_posix()
    paths = [path for path in tree.files if path.startswith(prefix) and path.endswith(".yml")]
    if not paths:
        message = f"entry directory unavailable at revision: {revision}"
        raise ValueError(message)
    if base_name in tree.files:
        paths.append(base_name)
    for path in paths:
        mode, _ = tree.files[path]
        if mode not in {"100644", "100755"}:
            message = f"snapshot file {path} is not a regular blob (mode {mode}) at requested revision {revision} (commit {commit})"
            raise ValueError(message)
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
    if path.relative_to(root).as_posix() != f"{entry.address}.yml":
        message = f"path must match identity {entry.address}.yml"
        raise ValueError(message)
    return entry
