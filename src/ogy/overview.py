"""`ogy status`: the standing of the knowledge base in one screen. Computed; nothing is saved."""

from dataclasses import dataclass

lazy from ogy.done import Tally
lazy from ogy.review import Header


@dataclass(frozen=True)
class Overview:
    """Counts per area, and how many findings, pieces of work left and dropped things there are (the area asked for, or all)."""

    areas: list[Header]
    findings: int
    work: int
    dropped: int
    waiting: int = 0  # terms no one has agreed to yet
    coverage: dict[str, tuple[str, ...]] | None = None  # per layer, the kinds with no entry; only for `status --coverage`
    baselined: int = 0  # entries whose built line is a baseline: built without a run, never checked against code
    done: tuple[Tally, ...] = ()  # per rolled-up kind: how many are done over built lines, and how many of those were never checked
