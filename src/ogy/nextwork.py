"""What each entry a write wrote still owes, printed under the write by the rules `ogy work` uses: the agent is told its next
step at the moment it writes, with no call it may forget.

Built here: decision product/inspection/decision/next-on-write.
"""

lazy from collections.abc import Iterable

from ogy import ops
from ogy.workcause import work_class
lazy from ogy.target import Target


def owed(target: Target, written: Iterable[str]) -> list[str]:
    """`next:` lines for the work on each written address or a part of it, in the worktree, each naming its class."""
    wanted = sorted(set(written))
    if not wanted:
        return []
    here = target.at(".")
    loaded = here.read()
    work = ops.run_work(here, loaded=loaded).value
    lines: list[str] = []
    for address in wanted:
        for item in work:
            if item.address == address or item.address.startswith(address + "/"):
                note = f": {item.note}" if item.note else ""
                lines.append(f"  next ({work_class(loaded[1], item)}): {item.status} {item.address}{note}")
    return lines


def addresses_in(lines: Iterable[str]) -> list[str]:
    """The addresses a write printed: every word with a slash (a reply names the decisions and entries it touched)."""
    return [word.rstrip(":,.") for line in lines for word in line.split() if "/" in word and not word.startswith(("`", "("))]
