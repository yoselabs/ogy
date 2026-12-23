"""Separate gate test-slot waiting from pytest wall and CPU time."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import datetime
from math import isfinite
from pathlib import Path
from typing import TYPE_CHECKING

from git_porcelain import git_dir
from git_porcelain.real_env import common_of

if TYPE_CHECKING:
    from collections.abc import Sequence


@dataclass(frozen=True)
class Timing:
    step: float
    tests: float | None = None
    user: float | None = None

    def render(self) -> str:
        if self.tests is None or self.user is None:
            return f"test step {self.step:g}s = tests time unknown"
        wait = max(0, self.step - self.tests)
        return f"test step {self.step:g}s = slot wait {wait:g}s + tests {self.tests:g}s (cpu user {self.user:g}s)"


def newest_summary(repo: Path) -> Path:
    """Prefer this worktree's summary; accept a common summary only if it names this worktree."""
    directory = git_dir(repo)
    if directory is None:
        message = f"not a repository: {repo}"
        raise ValueError(message)
    own = directory / "gate-logs/summary.json"
    fallback = common_of(directory) / "gate-logs/summary.json"
    for candidate in dict.fromkeys((own, fallback)):
        if candidate.is_file():
            worktree = json.loads(candidate.read_text(encoding="utf-8")).get("worktree")
            if isinstance(worktree, str) and Path(worktree).resolve() == repo.resolve():
                return candidate
    message = "no gate summary found for this worktree; pass --summary for logs stored elsewhere"
    raise ValueError(message)


def read_timing(summary: Path) -> Timing:
    data = json.loads(summary.read_text(encoding="utf-8"))
    step = data["steps"]["test"]
    unknown = Timing(float(step["seconds"]))
    run = data.get("run")
    if not isinstance(run, str) or not run:
        return unknown
    # A failed step may have completed an earlier stage before a later one died.
    # Without an expected-stage manifest, only a passing step proves coverage.
    if step["status"] != "pass" or not {"started", "finished"} <= step.keys():
        return unknown
    try:
        start, finish = epoch(step["started"]), epoch(step["finished"])
    except ValueError, TypeError:
        return unknown
    if not (isfinite(start) and isfinite(finish)) or finish < start or not isinstance(data.get("worktree"), str):
        return unknown
    records = []
    for path in (Path(data["worktree"]) / ".cache/pytest-timing").glob("*.json"):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            began = record["started_ns"] / 10**9
            ended = record["finished_ns"] / 10**9
            if record.get("gate_run") != run:
                continue
            if record["run"] == path.stem and start <= began <= ended <= finish:
                wall, user = float(record["wall"]), float(record["user"])
                if isfinite(wall) and isfinite(user) and wall >= 0 and user >= 0:
                    records.append((wall, user))
        except OSError, ValueError, KeyError, TypeError:
            continue  # An incomplete record cannot establish a session's timing.
    if not records:
        return unknown
    return Timing(unknown.step, sum(wall for wall, _ in records), sum(user for _, user in records))


def epoch(value: str | float) -> float:
    return datetime.fromisoformat(value).timestamp() if isinstance(value, str) else float(value)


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
