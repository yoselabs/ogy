"""removed.yml ledgers -> v3 loss events (ogy-h4zr). A removed id stays reserved; what has no v3 identity is listed, never invented."""

from __future__ import annotations

from datetime import UTC, datetime

from content_digest import digest

from ogy.convert.coerce import mapping, value
from ogy.convert.model import LOST, REFUSED, REMOVED, Conversion, IdentityRow, Loss
from ogy.convert.plan import HOSTS
from ogy.convert.restore import adopt, restore, whole_content
from ogy.convert.rows import OLD_NAMES, cut_row
from ogy.convert.tracker import Tracker, show
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history_events import read_event
from ogy.v3.identities import collision_key
from ogy.v3.model import record_data, validate_entry
lazy from ogy.convert.links import Context
lazy from ogy.v3.values import Value

WHOLE = {**HOSTS, "dependency": "actor"}
PARTS = {
    "attribute": ("facts", "term"),
    "state": ("states", "term"),
    "step": ("steps", "flow"),
    "option": ("options", "decision"),
    "case": ("outcomes", "flow"),
    "choice": ("outcomes", "flow"),
}
NOTE = "converted from a v1 removed.yml item; v1 recorded no attribution, so the converter is named as the agent"


def moment(value: Value | datetime) -> str:
    stamp = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    return (stamp if stamp.tzinfo else stamp.replace(tzinfo=UTC)).isoformat()


def instant(value: Value | datetime) -> datetime:
    """The moment as a UTC instant, so two offsets of one clock sort by when they happened."""
    return datetime.fromisoformat(moment(value)).astimezone(UTC)


def event_key(item: dict[str, Value]) -> str:
    return digest(f"{item.get('id')}|{item.get('hash')}|{item.get('at')}", length=32)


def sentence(item: dict[str, Value], snapshot: dict[str, Value]) -> str:
    for text in (snapshot.get("says"), snapshot.get("question"), item.get("said"), item.get("title")):
        if isinstance(text, str) and text.strip():
            return text
    return "no sentence recorded in v1"


def event_of(item: dict[str, Value], before: dict[str, Value], after: dict[str, Value]) -> dict[str, Value]:
    return {
        "operation": "remove",
        "at": moment(item.get("at")),
        "where": "unknown",
        "by": "agent",
        "before": before,
        "after": after,
        "reason": str(item["why"]).strip(),
        "note": NOTE + (f"; v1 replaced_by {item['replaced_by']}" if item.get("replaced_by") else ""),
    }


def carry(item: dict[str, Value], ctx: Context, kind: str) -> None:
    """Account for the ledger envelope: the identity and reason are carried, bookkeeping is named as lost."""
    tr = Tracker(item, str(item.get("id")), kind, ctx.sink)
    for name in ("id", "kind", "parent", "at", "why", "said", "title", "replaced_by", "snapshot"):
        tr.take(name)
    for name in ("last_seen", "hash", "ontology"):
        tr.lose(name, "A ledger bookkeeping field; the v1 revision in Git still holds it.")
    tr.finish()


class Ledger:
    def __init__(self, out: Conversion, ctx: Context) -> None:
        self.out = out
        self.ctx = ctx
        self.live = {collision_key(address.split("/", 1)[1]): address for address in out.entries}
        self.taken: dict[str, str] = {}

    def row(self, item: dict[str, Value], v3: str | None, status: str, note: str = "") -> None:
        self.out.identity_map.append(IdentityRow(str(item.get("id")), v3, status, note, "removed"))

    def refuse(self, item: dict[str, Value], why: str) -> None:
        self.row(item, None, REFUSED, why)
        self.ctx.sink.losses.append(
            Loss(str(item.get("id")), "", "§9 commands, remove: Merged. put withdrawal/removal preview; a removed id stays reserved.", why)
        )

    def cut(self, item: dict[str, Value], kind: str, why: str) -> None:
        self.row(item, None, LOST, why)
        self.ctx.sink.losses.append(Loss(str(item.get("id")), "", cut_row(kind, "", why), show(item.get("said"))))

    def whole(self, item: dict[str, Value], kind: str, host: str) -> None:
        ident = str(item["id"]).rsplit("/", 1)[-1]
        address = f"{host}/{ident}"
        key = collision_key(ident)
        if key in self.live:
            return self.refuse(item, f"the removed id {ident} is reused by the live entry {self.live[key]}")
        if key in self.taken:
            return self.refuse(item, f"the id {ident} was removed twice; first by {self.taken[key]}")
        parts = str(item["id"]).split("/")
        area = parts[1] if parts[0] in {"product", "software"} else parts[0]
        content = whole_content(item, kind, host, area, self.ctx)
        if not content:
            snapshot = item.get("snapshot")
            says = snapshot.get("says") or snapshot.get("question") if isinstance(snapshot, dict) else None
            content = value(
                {"id": ident, "kind": host, "area": area, "says": str(says or item.get("said") or "no sentence recorded in v1")}
            )
        carry(item, self.ctx, kind)
        fp = fingerprint(record_data(validate_entry(content)))
        event = self.event(item, {address: fp}, {address: None})
        self.out.content[fp] = mapping(content)
        self.out.events[event_key(item)] = event
        self.taken[key] = str(item["id"])
        self.row(item, address, REMOVED)
        return None

    def event(self, item: dict[str, Value], before: dict[str, Value], after: dict[str, Value]) -> dict[str, Value]:
        """The remove event of one item, read back through v3 before anything is kept."""
        event = event_of(item, before, after)
        read_event(event_key(item), event)
        return event

    def parts(self, owner: str, items: list[dict[str, Value]]) -> None:
        """Chain the removals of one owner by instant (ledger order breaks ties): each event's after is the next one's before."""
        order = sorted(items, key=instant_of)
        states: list[dict[str, Value]] = [self.out.entries[owner]]
        kept: list[dict[str, Value]] = []
        for item in reversed(order):
            kind = kind_of(item)
            scope = PARTS[kind][0]
            try:
                restored, inner = restore(states[-1], item, self.ctx, scope=scope, key=key_of(item), step=step_of_part(item))
                if restored is not None:
                    validate_entry(restored)
            except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError) as error:
                self.refuse(item, f"the removed part cannot be restated in v3: {error}")
                continue
            if restored is None:
                self.refuse(item, "the removed key is reused by a live part of its owner")
                continue
            adopt(self.ctx, inner, skip=str(item["id"]))
            carry(item, self.ctx, kind)
            states.append(restored)
            kept.append(item)
        kept.reverse()
        states.reverse()
        try:
            prints = [fingerprint(record_data(validate_entry(state))) for state in states]
            pending = [
                (prints[i], states[i], item, self.event(item, {owner: prints[i]}, {owner: prints[i + 1]})) for i, item in enumerate(kept)
            ]
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError) as error:
            for item in kept:
                self.refuse(item, f"the removed part cannot be restated in v3: {error}")
            return
        for print_, state, item, event in pending:
            self.out.content[print_] = state
            self.out.events[event_key(item)] = event
            scope = PARTS[kind_of(item)][0]
            step = step_of_part(item)
            where = f"{owner}#{scope}/{step}/{key_of(item)}" if scope == "outcomes" else f"{owner}#{scope}/{key_of(item)}"
            self.row(item, where, REMOVED, "part key stays reserved")


def instant_of(item: dict[str, Value]) -> datetime:
    return instant(item.get("at"))


def kind_of(item: dict[str, Value]) -> str:
    return OLD_NAMES.get(str(item["kind"]), str(item["kind"]))


def key_of(item: dict[str, Value]) -> str:
    return str(item["id"]).rsplit("/", 1)[-1]


def step_of_part(item: dict[str, Value]) -> str | None:
    """For a removed case or choice: the key of the step it left."""
    if kind_of(item) not in {"case", "choice"}:
        return None
    return str((item.get("parent") or {}).get("address", "")).rsplit("/", 1)[-1]  # type: ignore[union-attr]


def workflow_of(parent: str, kind: str) -> str:
    return parent.split("/step/", maxsplit=1)[0] if kind in {"case", "choice"} else parent


PART_OF = {
    "attribute": ("entity",),
    "state": ("entity",),
    "transition": ("entity",),
    "end": ("workflow",),
    "step": ("workflow",),
    "choice": ("step",),
    "case": ("step",),
    "timeout": ("step",),
    "option": ("decision",),
    "answer": ("decision",),
    "proposal": ("decision",),
    "input": ("interface",),
    "workaround": ("dependency",),
    "effect": ("choice", "case", "timeout"),
}


def chain_problem(parts: list[str], depth: int) -> str | None:
    """Walk an address from its tail: every part sits under an owner of a kind that may hold it, down to a whole entry at `depth`."""
    kind = OLD_NAMES.get(parts[-2], parts[-2])
    if kind not in PART_OF:
        return None if len(parts) == depth else "a whole entry's address has a part's depth, or its owner is no v1 owner"
    if len(parts) < depth + 2:
        return "a part's address has no owner above it"
    owner = OLD_NAMES.get(parts[-4], parts[-4])
    if owner not in PART_OF[kind]:
        return f"a {kind} is not part of a {owner}"
    return chain_problem(parts[:-2], depth)


def address_problem(item: dict[str, Value], home: str) -> str | None:
    """The address lies in the ledger's own home, its kind and owner chain are legal, and a part's parent envelope is whole."""
    ident = item.get("id")
    if not isinstance(ident, str) or not isinstance(item.get("kind"), str):
        return "the item has no id or no kind"
    parts = ident.split("/")
    if not all(parts) or not ident.startswith(home + "/"):
        return "the item's address does not lie in the ledger's own area"
    if OLD_NAMES.get(parts[-2], parts[-2]) != kind_of(item):
        return "the item's kind disagrees with its address"
    problem = chain_problem(parts, len(home.split("/")) + 2)
    parent = item.get("parent")
    if problem or (parent is None) != (kind_of(item) not in PART_OF):
        return problem or "a part names no parent, or a whole entry names one"
    if parent is None:
        return None
    return parent_problem(parent, ident)


def parent_problem(parent: Value, ident: str) -> str | None:
    ok = (
        isinstance(parent, dict)
        and set(parent) == {"address", "key", "position"}
        and isinstance(parent["key"], str)
        and isinstance(parent["position"], int)
        and not isinstance(parent["position"], bool)
        and parent["position"] >= 0
    )
    if not ok:
        return "the parent is not {address, key, position}"
    return None if parent["address"] == ident.rsplit("/", 2)[0] else "the parent address is not the address without its last two segments"  # type: ignore[index]


def stamp_of(raw: Value) -> datetime | None:
    """A removal time with a zone, or None."""
    try:
        stamp = raw if isinstance(raw, datetime) else datetime.fromisoformat(raw) if isinstance(raw, str) else None
    except ValueError:
        return None
    return stamp if stamp is not None and stamp.tzinfo is not None else None


def sound(item: dict[str, Value], home: str) -> str | None:
    """Why a ledger item cannot be read, or None: address, snapshot, reason and a zoned moment must all be there."""
    problem = address_problem(item, home)
    if problem:
        return problem
    if not isinstance(item.get("snapshot"), dict):
        return "the item has no snapshot"
    if not isinstance(item.get("why"), str) or not item["why"].strip():
        return "the item records no reason"
    stamp = stamp_of(item.get("at"))
    if stamp is None:
        return "the item's removal time is no time with a zone"
    try:
        instant(stamp)
    except OverflowError, ValueError:
        return "the item has no readable removal time"
    return None


def owner_of(ctx: Context, address: str, out: Conversion) -> str | None:
    """The v3 entry that holds a removed part: by the v1 address, else the live entry of the same original v1 kind and id."""
    found = ctx.plan.v3(address)
    if found:
        return found
    parts = address.split("/")
    candidate = ctx.plan.by_original(OLD_NAMES.get(parts[-2], parts[-2]), parts[-1]) if len(parts) > 1 else None
    return candidate if candidate in out.entries else None


def convert_ledgers(out: Conversion, ctx: Context, items: list[tuple[str, dict[str, Value]]]) -> None:
    ledger = Ledger(out, ctx)
    owners: dict[str, list[dict[str, Value]]] = {}
    for home, item in items:
        problem = sound(item, home)
        if problem:
            ledger.refuse(item, problem)
            continue
        kind = kind_of(item)
        parent = item.get("parent")
        if isinstance(parent, dict):
            owner = owner_of(ctx, workflow_of(str(parent.get("address")), kind), out)
            if kind in PARTS and owner in out.entries and owner.split("/")[0] == PARTS[kind][1]:
                owners.setdefault(owner, []).append(item)
            else:
                ledger.cut(item, kind, "the removed part has no qualified key in v3, or its owner was not converted")
            continue
        host = WHOLE.get(kind)
        if kind == "dependency" and "pin" in (item.get("snapshot") or {}):  # type: ignore[operator]
            host = None
        if host is None:
            ledger.cut(item, kind, "the v1 kind has no v3 identity to keep reserved")
        else:
            try:
                ledger.whole(item, kind, host)
            except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError) as error:
                ledger.refuse(item, f"the removed entry cannot be restated in v3: {error}")
    for owner, group in owners.items():
        ledger.parts(owner, group)
