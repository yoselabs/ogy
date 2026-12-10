"""The one thing to do now: `ogy work` and every write end with one line, the first class of owed work in a fixed order,
derived from what ogy already computes (the findings, the work left, the decisions), so nothing is stored.

The order: a finding; the build of an unbuilt rule that an answered decision set to hold decisions or review rounds
(decision product/capture/decision/prevention-built-first); nothing heard; uncaptured code; an owner wait on the why; this layer's
knowledge-base work; an owner wait on a design decision whose build must wait; hand over to the next layer; build. Other unanswered
decisions never stop the agent: they are counted on a side line, with the relayed reasons owed (`because: [unknown]`).

Built here: decision product/inspection/decision/do-now.
Built here: decision product/inspection/decision/why-stops.
Built here: decision product/inspection/decision/design-waits-in-do-now.
Built here: decision product/inspection/decision/stop-exceptions-computed.
Built here: decision product/inspection/decision/capture-before-why.
Built here: decision product/inspection/decision/plain-task-do-now.
Built here: decision product/inspection/decision/do-now-layer.
Built here: decision product/inspection/decision/relayed-reason-wait.
"""

from dataclasses import dataclass
lazy from collections.abc import Iterable, Sequence

from ogy.held import holding
from ogy.links import UNKNOWN
from ogy.model import Address, Finding, home_of, in_scope, link_values, parse_address
from ogy.settle import Decision, answered, decisions, settles
from ogy.status import row_harms
from ogy.workcause import work_class
lazy from ogy.receipts import Work
lazy from ogy.snapshot import Snapshot

# The kinds that say why: the person's pain and the goal that answers it (decision why-stops). The ontology's `why` group
# also holds the capability, which is what the product can do, not the reason, so the two are named here.
WHY = ("pain", "goal")
KB = "knowledge base"
# How the line names each stop exception (decision stop-exceptions-computed); an ontology's other harm tags read as themselves.
HARMS = {"tells-outside": "tells an outside party", "irreversible": "ends irreversibly", "authorization": "needs a permission"}
# Money has no harm tag (moves-money was dropped from the harm names); the one computable marker is an enum member `money`
# that an entry or one of its parts holds (an attribute of `type: money`), read here and nowhere else.
MONEY = "money"


@dataclass(frozen=True)
class DoNow:
    """The one action: who does it (`agent` or `owner`), what, and how many other owner waits do not stop the agent: unanswered
    decisions (`side`) and relayed reasons owed (`relayed`)."""

    who: str
    text: str
    side: int = 0
    relayed: int = 0


@dataclass(frozen=True)
class _Scope:
    """What the line is about: the command's scope (None: everything) and the layer the agent works in (None: any)."""

    scope: str | None
    layer: str | None


def layer_of(snapshot: Snapshot, scope: str | None, written: Iterable[str] = ()) -> str | None:
    """The agent's layer: the scope's, or the one layer every written address lives in; None when there is none."""
    layers = snapshot.ontology.layers
    if scope is not None:
        head = scope.split("/")[0]
        return head if head in layers else None
    found = {text.split("/")[0] for text in written}
    return next(iter(found)) if len(found) == 1 and found <= set(layers) else None


def _owing(snapshot: Snapshot, item: Work) -> str:
    """The layer that owes the work: the later layer a requirement names, else the entry's own."""
    return item.owed_by or home_of(item.address, snapshot.ontology).split("/")[0]


def _unanswered(found: list[Decision]) -> list[Decision]:
    """The questions `ogy review` asks the owner: no answer yet. One asked again keeps its answer in force, so it only waits."""
    return [decision for decision in found if not decision.answers]


def _sets_why(snapshot: Snapshot, decision: Decision) -> bool:
    """An option sets a pain or a goal: the kind read from the address, since the entry may not be written yet."""
    kinds = {name for name in WHY if snapshot.ontology.get(name) is not None}
    return any((at := parse_address(text, snapshot.ontology)) is not None and at.kind in kinds for text in settles(decision)[0])


def _money(snapshot: Snapshot, address: Address) -> bool:
    entry = snapshot.entries[address]
    kind = snapshot.kind_of(address)
    held = [entry.fields.get(name) for name, spec in kind.fields.items() if spec.of]
    for part in snapshot.ontology.parts_of(kind.kind):
        items = entry.fields.get(part.key or "")
        rows: list[object] = items if isinstance(items, list) else []
        held += [row.get(name) for row in rows if isinstance(row, dict) for name, spec in part.fields.items() if spec.of]
    return MONEY in held


def _stop(snapshot: Snapshot, decision: Decision) -> tuple[str, str] | None:
    """The first entry the decision sets (it or one of its parts) whose build must wait, and why (decision
    stop-exceptions-computed): a harm tag its rows carry (a field or an enum member, never its kind's own harm, or nearly
    every capability would stop), or a money marker."""
    for text in sorted(settles(decision)[0]):
        top = snapshot.resolve(text)
        if top is None or top not in snapshot.entries:
            continue
        within = [at for at in sorted(snapshot.entries) if at == top or str(at).startswith(f"{top}/")]
        tags = sorted((tag for at in within for tag in row_harms(snapshot, at)), key=snapshot.ontology.declared.rank)
        if tags:
            return text, HARMS.get(tags[0], f"carries harm {tags[0]}")
        if any(_money(snapshot, at) for at in within):
            return text, "moves money"
    return None


def relayed(snapshot: Snapshot, scope: str | None) -> int:
    """Entries whose reason is owed by someone the owner relays (`because: [unknown]`): they wait on the side line and never
    stop work, until the reason replaces the marker (decision product/inspection/decision/relayed-reason-wait). A starter card
    that carries it waits only until answered (rule software/ontology/rule/starter-card-reason)."""
    because, done = snapshot.ontology.roles.because, answered(decisions(snapshot))[0]
    owed = (at for at, entry in snapshot.entries.items() if UNKNOWN in link_values(entry.fields.get(because)) and at not in done)
    return sum(1 for at in owed if in_scope(at.home, scope))


def _uncaptured(snapshot: Snapshot, captures: Sequence[Work]) -> DoNow | None:
    """Code exists and the touched area cites none: capture it before the why wait (decision
    product/inspection/decision/capture-before-why); `ogy.capture` computes the areas."""
    if not captures:
        return None
    first = captures[0]
    home = home_of(first.address, snapshot.ontology)
    return DoNow("agent", f"capture from code what {home} holds ({len(captures)} area(s)): {first.note}")


def _heard(snapshot: Snapshot) -> bool:
    """The first layer holds a pain, a goal or a decision: the person's sentence was written down."""
    settling = snapshot.ontology.settling_kind()
    kinds = {*WHY, *([settling.kind] if settling else [])}
    first = snapshot.ontology.layers[0]
    return any(at.layer == first and at.kind in kinds for at in snapshot.entries)


STARTER = "write a starter card: one decision that heard the person's sentence, whose options are its readings (ogy kinds decision)"


@dataclass(frozen=True)
class _Waits:
    """The owner waits: one on the why (it stops everything), one on a design decision whose build waits, and how many other
    unanswered decisions wait without stopping the agent."""

    why: DoNow | None
    design: DoNow | None
    side: int
    relayed: int


def _waits(snapshot: Snapshot, here: _Scope) -> _Waits:
    every = decisions(snapshot)
    open_ = _unanswered(every)
    again = [d for d in every if d.asked_again and in_scope(d.address.home, here.scope)]
    why = [d for d in open_ if _sets_why(snapshot, d)]  # the why stops everything, whatever the scope
    rest = [d for d in open_ if d not in why and in_scope(d.address.home, here.scope)]
    stops = [(d, found) for d in rest if (found := _stop(snapshot, d)) is not None]
    side = len(rest) - len(stops) + len(again)
    first = (
        DoNow("owner", f"answer {why[0].address} in ogy review ({len(why)} question(s) wait on the why); the agent stops here")
        if why
        else None
    )
    design = None
    if stops:
        decision, (entry, what) = stops[0]
        design = DoNow("owner", f"answer {decision.address} in ogy review: it sets {entry}, which {what}; build of it waits")
    return _Waits(first, design, side, relayed(snapshot, here.scope))


def _later(snapshot: Snapshot, work: list[Work], layer: str | None) -> DoNow | None:
    """At the layer boundary: hand over to the next layer that owes work, naming how much (decision do-now-layer)."""
    layers = snapshot.ontology.layers
    if layer is None or layer not in layers:
        return None
    owing = [_owing(snapshot, item) for item in work]
    after = next((name for name in layers[layers.index(layer) + 1 :] if name in owing), None)
    return None if after is None else DoNow("agent", f"hand over: run ogy work {after} ({owing.count(after)} item(s) it owes)")


def _line(item: Work, text: str) -> str:
    return f"{text} {item.address}" + (f": {item.note}" if item.note else "")


def _classes(
    snapshot: Snapshot,
    work: list[Work],
    scoped: list[Work],
    findings: list[Finding],
    *,
    here: _Scope,
    waits: _Waits,
    captures: Sequence[Work],
) -> Iterable[DoNow | None]:
    """Each class in the order, computed only when the one before it is empty."""
    if findings:
        first = findings[0]
        yield DoNow("agent", f"fix {first.problem} on {first.address or first.path}: {first.detail}")
    rules = holding(snapshot, {item.address for item in work})
    why = "an answered decision set it to hold decisions or review rounds"
    yield DoNow("agent", f"build {rules[0]}: {why} ({len(rules)} such rule(s) unbuilt)") if rules else None
    yield None if _heard(snapshot) else DoNow("agent", STARTER)
    yield _uncaptured(snapshot, captures)
    yield waits.why
    mine = [item for item in scoped if here.layer is None or _owing(snapshot, item) == here.layer]
    knowledge = [item for item in mine if work_class(snapshot, item) == KB]
    yield DoNow("agent", _line(knowledge[0], str(knowledge[0].status))) if knowledge else None
    yield waits.design
    yield _later(snapshot, work, here.layer)
    build = [item for item in mine if work_class(snapshot, item) != KB]
    yield DoNow("agent", f"build {build[0].address}: {build[0].status}") if build else None
    yield DoNow("agent", "nothing owed; a plain task is done outside ogy")


def do_now(
    snapshot: Snapshot, work: list[Work], scoped: list[Work], findings: list[Finding], here: _Scope, *, captures: Sequence[Work] = ()
) -> DoNow:
    """The first non-empty class in the order; `work` is the whole work left, `scoped` the part in the command's scope,
    `captures` the touched areas whose code no entry cites (`ogy.capture`). The side count (owner waits that do not stop the
    agent) rides on every line."""
    waits = _waits(snapshot, here)
    classes = _classes(snapshot, work, scoped, findings, here=here, waits=waits, captures=captures)
    found = next(item for item in classes if item is not None)
    return DoNow(found.who, found.text, waits.side, waits.relayed)


def scope_of(snapshot: Snapshot, scope: str | None, written: Iterable[str] = ()) -> _Scope:
    return _Scope(scope, layer_of(snapshot, scope, written))
