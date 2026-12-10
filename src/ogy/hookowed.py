"""What the `start` and `stop` agent hooks say (`ogy.agenthooks` installs them), condensed for an agent reader: one line per
item, short labels (software/cli/rule/output-is-condensed-for-agents).

`start` runs at session start and after compaction: the count of cards waiting on the owner (`ogy review`), the findings
the agent may fix, the work left, then the do-now lines `ogy work` ends with. `stop` refuses to end, once per stop, while
`ogy check` has a finding the agent may fix: every finding but one that waits on the owner's yes (`writes.PENDING`). A
repository ogy cannot read says nothing and refuses nothing: a hook never breaks a session.

Built here: decision product/capture/decision/agent-hooks.
"""

import json

from ogy import ops
from ogy.built import read_source
from ogy.check import check
from ogy.config import NoLandError
from ogy.held import held
from ogy.nextwork import now
from ogy.render import render_do_now
from ogy.review import review
from ogy.verdict import RefusalError
from ogy.writes import PENDING
lazy from ogy.model import Finding
lazy from ogy.target import Target

SHOWN = 5  # findings named in a stop's reason; the rest are counted
UNREADABLE = (RefusalError, OSError, ValueError)  # no ogy.yml, a broken base: the hook stays silent


def fixable(target: Target, loaded: ops.Loaded) -> list[Finding]:
    """The findings of `ogy check` the agent may fix: all but those that wait on the owner's yes."""
    try:
        found = ops.run_check(target, loaded=loaded).value
    except NoLandError:  # no land branch named: the same checks with no base to compare with, as `ogy work` does
        found = check(loaded[1], loaded[0], None, product=target.repo.resolve().name)
    return [item for item in found if item.problem not in PENDING]


def start_lines(target: Target) -> list[str]:
    """What waits on the owner and what the agent owes, as the session (re)starts."""
    try:
        loaded = target.read()
        cards = review(loaded[1], everything=True, held=frozenset(held(loaded[1], read_source(loaded[0])[0]))).cards
        work = ops.run_work(target, None, loaded).value
        findings = fixable(target, loaded)
        doing = now(target, None, loaded, work)
    except UNREADABLE:
        return []
    return [
        "ogy: what is owed",
        f"waiting on the owner: {len(cards)} card(s) (ogy review)",
        f"agent: {len(findings)} finding(s) to fix (ogy check); {len(work)} work item(s) (ogy work)",
        *render_do_now(doing),
    ]


def _active(payload: str) -> bool:
    try:
        data = json.loads(payload) if payload.strip() else None
    except json.JSONDecodeError:
        return False
    return isinstance(data, dict) and data.get("stop_hook_active") is True


def stop_lines(target: Target, payload: str) -> list[str]:
    """The agents' block (`{"decision": "block", "reason": ...}`) while a finding the agent may fix is left; nothing otherwise,
    and nothing on a stop the block itself caused (`stop_hook_active`), so a finding the agent cannot fix never loops."""
    if _active(payload):
        return []
    try:
        findings = fixable(target, target.read())
    except UNREADABLE:
        return []
    if not findings:
        return []
    named = "; ".join(str(item) for item in findings[:SHOWN])
    more = f" and {len(findings) - SHOWN} more" if len(findings) > SHOWN else ""
    reason = f"ogy check has {len(findings)} finding(s) you may fix: {named}{more}. Fix them (ogy check), then stop."
    return [json.dumps({"decision": "block", "reason": reason})]
