"""Run an explicitly selected adapter from its trusted immutable revision."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from time import monotonic
from typing import TYPE_CHECKING
from unicodedata import normalize

from child_env import allow
from git_porcelain import GitError, blob_sha
from stream_proc import capture

from ogy.v3.evidence import bindings, selected_contract, usable
from ogy.v3.model import EvidenceClaim, RecordedEvidence, literal_data

if TYPE_CHECKING:
    from git_porcelain import Tree

    from ogy.v3.snapshot import Snapshot


@dataclass(frozen=True)
class ExecutionResult:
    claim: EvidenceClaim
    reason: str


def materialize(tree: Tree, destination: Path) -> None:
    """Copy regular revision files only; refuse links and sensitive paths before reading blobs."""
    destinations: dict[str, tuple[str, bool]] = {}
    for name, (mode, _) in tree.files.items():
        path = PurePosixPath(name)
        sensitive = any(
            part in {".git", ".ssh", ".aws", "tokens", "keychains"}
            or (part.startswith(".env") and part not in {".env.example", ".env.sample"})
            for part in path.parts
        )
        if sensitive or path.is_absolute() or ".." in path.parts or mode not in {"100644", "100755"}:
            message = f"revision cannot be safely copied: {name}"
            raise ValueError(message)
        for index in range(1, len(path.parts) + 1):
            prefix = PurePosixPath(*path.parts[:index]).as_posix()
            # Canonical decomposition after folding covers both NFC and NFD filesystems.
            key = normalize("NFD", normalize("NFD", prefix).casefold())
            directory = index < len(path.parts)
            previous = destinations.get(key)
            if previous is not None and (previous != (prefix, directory) or not directory):
                message = f"revision destination collision: {previous[0]} and {name}"
                raise ValueError(message)
            destinations[key] = (prefix, directory)
    for name, (mode, _) in tree.files.items():
        content = tree.read(name)
        if content is None:
            message = f"revision file unavailable: {name}"
            raise ValueError(message)
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        target.chmod(0o700 if mode == "100755" else 0o600)


def execute(snapshot: Snapshot, host: str, index: int) -> ExecutionResult:
    """Return detached V1a evidence; never persist it or run an untrusted adapter."""
    binding = bindings(snapshot, host, index)

    def result(status: str, reason: str) -> ExecutionResult:
        return ExecutionResult(EvidenceClaim(host, index, RecordedEvidence(binding, status)), reason)

    contract = selected_contract(snapshot, host, index)
    runner = next((runner for runner in snapshot.context.trusted_runners if runner.name == contract.text("runner")), None)
    if runner is None:
        return result("not-run", "runner is not trusted in the evaluated snapshot; ask the owner")
    tree = snapshot.execution_tree
    if tree is None or str(tree.sha) != binding.text("code") or not all(usable(value) for value in binding.data.values()):
        return result("unavailable", "immutable tree and known evidence bindings are required")
    try:
        with TemporaryDirectory(prefix="ogy3-contract-") as directory:
            root = Path(directory)
            work = root / "tree"
            work.mkdir()
            materialize(tree, work)
            executable = work / runner.path
            if tree.files.get(runner.path, (None, None))[0] != "100755" or blob_sha(executable.read_bytes()) != tree.files[runner.path][1]:
                return result("unavailable", "trusted runner is not an executable file matching its revision blob")
            home = root / "home"
            home.mkdir()
            env = allow({}, (), extra={"HOME": str(home), "TMPDIR": str(root), "LANG": "C.UTF-8"})
            payload = json.dumps({"bindings": literal_data(binding.data)}).encode()
            deadline = monotonic() + runner.timeout
            outcome = capture([str(executable)], cwd=work, env=env, timeout=runner.timeout, input=payload, grace=0.1)
            overdue = monotonic() >= deadline
            if overdue or outcome.timed_out or outcome.survivors:
                return result("unavailable", "runner exceeded its timeout or process cleanup failed")
            return result("pass" if outcome.exit == 0 else "fail", f"runner exited {outcome.exit}: {outcome.err_text[:1000]}")
    except (OSError, ValueError, GitError) as error:
        return result("unavailable", str(error))
