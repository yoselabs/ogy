"""The v1 history the converter asks of Git: when each answer was written, and a file as it was then."""

from __future__ import annotations

import os
lazy from pathlib import Path

import any_yaml
from git_porcelain import MissingRevision, RealRepo


class GitHistory:
    """`V1History` over a repository whose knowledge base lives under `kb` (for ogy, `docs/kb`)."""

    def __init__(self, repo: Path, kb: str) -> None:
        self.repo, self.kb = repo, kb
        self.git = RealRepo(repo, ambient=os.environ)

    def read(self, rev: str, path: str) -> str | None:
        try:
            raw = self.git.read_regular(rev, f"{self.kb}/{path}")
        except MissingRevision as error:
            if rev.endswith("^") and self.is_root(rev.removesuffix("^")):
                return None  # the first commit has no parent: nothing was there before it
            message = f"{rev} is not in this repository (a shallow clone?)"
            raise LookupError(message) from error
        return None if raw is None else raw.decode()

    def is_root(self, rev: str) -> bool:
        """True when `rev` is a commit with no parent; False when it is missing or has one."""
        try:
            return len(self.git.run(self.repo, "rev-list", "--parents", "-n", "1", rev).out.split()) == 1
        except Exception:  # noqa: BLE001 - any failure to ask means the history is not whole
            return False

    def answer_commits(self, path: str) -> list[tuple[str, int]]:
        log = self.git.run(self.repo, "log", "--format=%H", "--reverse", "--", f"{self.kb}/{path}").out.split()
        found: list[tuple[str, int]] = []
        seen = 0
        for rev in log:
            text = self.read(rev, path)
            data = any_yaml.load(text) if text else None
            answers = data.get("answers") if isinstance(data, dict) else None
            count = len(answers) if isinstance(answers, list) else 0
            if count > seen:
                found.append((rev, count - seen))
            seen = count
        return found
