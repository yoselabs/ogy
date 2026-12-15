"""Separate gate test-slot waiting from pytest wall and CPU time."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from git_porcelain import git_dir
from git_porcelain.real_env import common_of

if TYPE_CHECKING:
    from collections.abc import Sequence

TIMING = re.compile(r"^ogy-test-time: tests wall ([\d.]+)s, cpu user ([\d.]+)s sys ([\d.]+)s$", re.MULTILINE)


@dataclass(frozen=True)
class Timing:
    step: float
    tests: float
    user: float

    def render(self) -> str:
        wait = max(0, self.step - self.tests)
        return f"test step {self.step:g}s = slot wait {wait:g}s + tests {self.tests:g}s (cpu user {self.user:g}s)"


def newest_summary(repo: Path) -> Path:
    """Prefer this worktree's summary; accept a common summary only if it names this worktree."""
    directory = git_dir(repo)
    if directory is None:
        message = f"not a repository: {repo}"
        raise ValueError(message)
    own = directory / "gate-logs/summary.json"
    if own.is_file():
        return own
    fallback = common_of(directory) / "gate-logs/summary.json"
    if fallback.is_file():
        worktree = json.loads(fallback.read_text(encoding="utf-8")).get("worktree")
        if isinstance(worktree, str) and Path(worktree).resolve() == repo.resolve():
            return fallback
    message = "no gate summary found for this worktree; pass --summary for logs stored elsewhere"
    raise ValueError(message)


def read_timing(summary: Path) -> Timing:
    data = json.loads(summary.read_text(encoding="utf-8"))
    step = data["steps"]["test"]
    if step["status"] not in {"pass", "FAIL"}:
        message = f"test step has no completed timing: {step['status']}"
        raise ValueError(message)
    log = Path(step["log"])
    if not log.is_absolute():
        log = summary.parent / log
    matches = TIMING.findall(log.read_text(encoding="utf-8"))
    if not matches:
        message = f"no ogy-test-time line in {log}"
        raise ValueError(message)
    # A gate may run parallel, serial and slow pytest sessions in one test step.
    return Timing(float(step["seconds"]), sum(float(wall) for wall, _, _ in matches), sum(float(user) for _, user, _ in matches))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--summary", type=Path, help="gate summary.json (default: current worktree's gate summary)")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="repository used to discover the default summary")
    args = parser.parse_args(argv)
    try:
        timing = read_timing(args.summary if args.summary is not None else newest_summary(args.repo))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"gate-times: {error}\n")
    sys.stdout.write(timing.render() + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
