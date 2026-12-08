"""What each entry a write wrote still owes, printed under the write by the rules `ogy work` uses: the agent is told its next
step at the moment it writes, with no call it may forget; then the one thing to do now (`ogy.donow`).

Built here: decision product/inspection/decision/next-on-write.
Built here: decision product/inspection/decision/do-now.
"""

lazy from collections.abc import Iterable

from ogy import ops
from ogy.capture import code_files, uncaptured
from ogy.check import check
from ogy.config import NoLandError
from ogy.donow import DoNow, do_now, scope_of
from ogy.model import Finding, in_scope
from ogy.removalcost import lines as removal_lines
from ogy.render import render_do_now
from ogy.workcause import work_class
from ogy.writenext import lines as write_lines
lazy from ogy.receipts import Work
lazy from ogy.target import Target


def _findings(target: Target, scope: str | None, loaded: ops.Loaded) -> list[Finding]:
    """`ogy check` of the scope; in a repository whose `ogy.yml` names no land branch, the same checks with no base to compare
    with, rather than a refusal `ogy work` never made."""
    try:
        return ops.run_check(target, area=scope, loaded=loaded).value
    except NoLandError:
        source, snapshot = loaded
        found = check(snapshot, source, None, product=target.repo.resolve().name)
        return [item for item in found if item.address is None or in_scope(item.address.home, scope)]


def now(target: Target, scope: str | None, loaded: ops.Loaded, work: list[Work], written: Iterable[str] = ()) -> DoNow:
    """The do-now of `ogy work [scope]` (`work`: the whole work left) or of a write (`written`: the addresses it wrote)."""
    source, snapshot = loaded
    scoped = work if scope is None else [item for item in work if ops.owes(item, scope, snapshot.ontology)]
    captures = uncaptured(snapshot, code_files(source, snapshot.ontology), scope, written)
    return do_now(snapshot, work, scoped, _findings(target, scope, loaded), scope_of(snapshot, scope, written), captures=captures)


def owed(target: Target, written: Iterable[str]) -> list[str]:
    """`next:` lines for the work on each written address or a part of it, in the worktree, each naming its class, knowledge-base
    work before build work; then the do-now lines."""
    wanted = sorted(set(written))
    here = target.at(".")
    loaded = here.read()
    work = ops.run_work(here, loaded=loaded).value
    lines: list[tuple[bool, str]] = []
    mine: list[Work] = []
    for address in wanted:
        for item in work:
            if item.address == address or item.address.startswith(address + "/"):
                mine.append(item)
                note = f": {item.note}" if item.note else ""
                kind = work_class(loaded[1], item)
                lines.append((kind != "knowledge base", f"  next ({kind}): {item.status} {item.address}{note}"))
    ordered = [line for _, line in sorted(lines, key=lambda pair: pair[0])]  # stable: the address order within each class
    owes = write_lines(loaded[1].ontology, mine)
    return [*ordered, *owes, *removal_lines(loaded[1], wanted), *render_do_now(now(here, None, loaded, work, wanted))]


def addresses_in(lines: Iterable[str]) -> list[str]:
    """The addresses a write printed: every word with a slash (a reply names the decisions and entries it touched)."""
    return [word.rstrip(":,.") for line in lines for word in line.split() if "/" in word and not word.startswith(("`", "("))]
