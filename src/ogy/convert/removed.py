"""removed.yml ledgers -> v3 loss events (ogy-h4zr). A removed id stays reserved; what has no v3 identity is listed, never invented."""

from __future__ import annotations

from datetime import UTC, datetime

from content_digest import digest

from ogy.convert.coerce import mapping, value
from ogy.convert.model import LOST, REFUSED, REMOVED, Conversion, IdentityRow, Loss
from ogy.convert.plan import HOSTS, v3_area
from ogy.convert.restore import RENAMED, adopt, restore, whole_content
from ogy.convert.rows import OLD_NAMES, cut_row
from ogy.convert.sentinels import sentinel_losses, strip
from ogy.convert.sweep import sweep_value
from ogy.convert.track import plain
from ogy.convert.tracker import WHOLE_LIMIT, Tracker, show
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


def strings(found: Value) -> set[str]:
    """Every text a kept value holds, at any depth."""
    if isinstance(found, str):
        return {found}
    if isinstance(found, dict):
        return set().union(*(strings(item) for item in found.values()), set())
    return set().union(*(strings(item) for item in found), set()) if isinstance(found, list) else set()


def carry(item: dict[str, Value], ctx: Context, kind: str, kept: Value, index: int | None = None) -> None:
    """Account for the ledger envelope: the identity is carried; a `title` or `said` is kept only when the content kept holds that
    text, else it is listed; so is the slot a part held when it was not restored at that index, and the bookkeeping."""
    ident = str(item.get("id"))
    tr = Tracker(item, ident, kind, ctx.sink)
    for name in ("id", "kind", "at", "replaced_by", "snapshot"):
        tr.take(name)
    reason = tr.take("why")
    if isinstance(reason, str) and reason != reason.strip():
        tr.lose("why", "Surrounding whitespace was removed from the reason.")
    parent = tr.take("parent")
    if isinstance(parent, dict):
        parent.get("address")
        parent.get("key")
        slot = parent.get("position")
        if index is not None and slot != index:
            why = f"v3 restores the part at index {index}; v1 recorded position {slot}."
            ctx.sink.losses.append(Loss(ident, "parent.position", cut_row(kind, "", why), f"position {slot}"))
    held = strings(kept)
    for name in ("said", "title"):
        text = tr.take(name)
        if text is not None and text not in held:
            tr.lose(name, "The removal's own words are not in the content kept for it.")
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
        carry(item, self.ctx, kind, None)
        self.row(item, None, LOST, why)
        self.ctx.sink.losses.append(Loss(str(item.get("id")), "", cut_row(kind, "", why), show(item.get("said"))))

    def listed(self, item: dict[str, Value], kind: str) -> None:
        """A snapshot that fails v1's field check goes through no mapper: one loss carries it whole, and the entry itself is cut."""
        snapshot = item.get("snapshot")
        self.ctx.sink.losses.append(
            Loss(
                str(item["id"]),
                "snapshot",
                cut_row(kind, "", "The snapshot does not pass v1's field check; listed whole."),
                show(snapshot, WHOLE_LIMIT),
            )
        )
        self.cut(item, kind, "the snapshot does not pass v1's field check, so it is listed whole")

    def whole(self, item: dict[str, Value], kind: str, host: str, *, conforms: bool = True) -> None:
        ident = str(item["id"]).rsplit("/", 1)[-1]
        address = f"{host}/{ident}"
        key = collision_key(ident)
        if key in self.live:
            return self.refuse(item, f"the removed id {ident} is reused by the live entry {self.live[key]}")
        if key in self.taken:
            return self.refuse(item, f"the id {ident} was removed twice; first by {self.taken[key]}")
        parts = str(item["id"]).split("/")
        area = v3_area(parts[1] if parts[0] in {"product", "software"} else parts[0])
        content = whole_content(item, kind, host, area, self.ctx, conforms=conforms)
        if not content:
            snapshot = item.get("snapshot")
            says = snapshot.get("says") or snapshot.get("question") if isinstance(snapshot, dict) else None
            content = value(
                {"id": ident, "kind": host, "area": area, "says": str(says or item.get("said") or "no sentence recorded in v1")}
            )
        carry(item, self.ctx, kind, content)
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
                restored, inner, body, index = restore(states[-1], item, self.ctx, scope=scope, key=key_of(item), step=step_of_part(item))
                if restored is not None:
                    validate_entry(strip(restored))
                    self.ctx.sink.losses.extend(sentinel_losses(str(item["id"]), kind, restored, within=body))
            except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError) as error:
                self.refuse(item, f"the removed part cannot be restated in v3: {error}")
                continue
            if restored is None:
                self.refuse(item, "the removed key is reused by a live part of its owner")
                continue
            adopt(self.ctx, inner, skip=str(item["id"]))
            carry(item, self.ctx, kind, body, index)
            states.append(restored)
            kept.append(item)
        kept.reverse()
        states.reverse()
        try:
            states = [mapping(strip(state)) for state in states]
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


def stamp_of(raw: Value) -> datetime | None:
    """A removal time with a zone, or None."""
    try:
        stamp = raw if isinstance(raw, datetime) else datetime.fromisoformat(raw) if isinstance(raw, str) else None
    except ValueError:
        return None
    return stamp if stamp is not None and stamp.tzinfo is not None else None


def sound(item: dict[str, Value], home: str) -> str | None:
    """Why a ledger item cannot be read at all, or None. v1's own check has vouched for the envelope; this only keeps a run without
    that gate from crashing on an item that is no removal."""
    ident = item.get("id")
    if not isinstance(ident, str) or not isinstance(item.get("kind"), str) or not ident.startswith(home + "/"):
        return "the item has no id and kind in its ledger's own area"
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


def route_part(ledger: Ledger, item: dict[str, Value], kind: str, owners: dict[str, list[dict[str, Value]]]) -> None:
    parent = mapping(item.get("parent"))
    owner = owner_of(ledger.ctx, workflow_of(str(parent.get("address")), kind), ledger.out)
    if kind in PARTS and owner in ledger.out.entries and owner.split("/")[0] == PARTS[kind][1]:
        owners.setdefault(owner, []).append(item)
    else:
        ledger.cut(item, kind, "the removed part has no qualified key in v3, or its owner was not converted")


def route(ledger: Ledger, item: dict[str, Value], owners: dict[str, list[dict[str, Value]]]) -> None:
    """Send one sound ledger item where it belongs: cut, listed whole, a part of its owner, or a whole removed entry."""
    ctx, kind = ledger.ctx, kind_of(item)
    if not ctx.gate.origin_ok(str(item["id"]), str(item["kind"]), plain(item.get("parent"))):
        return ledger.cut(
            item, kind, "the removed address does not belong to v1's ontology (its layer, folder, owner chain or the key it sat under)"
        )
    conforms = ctx.gate.snapshot_ok(str(item["kind"]), plain(item.get("snapshot")))
    if isinstance(item.get("parent"), dict):
        return ledger.listed(item, kind) if not conforms else route_part(ledger, item, kind, owners)
    host = None if kind == "dependency" and "pin" in mapping(item.get("snapshot")) else WHOLE.get(kind)
    if host is None:
        return ledger.cut(item, kind, "the v1 kind has no v3 identity to keep reserved")
    try:
        return ledger.whole(item, kind, host, conforms=conforms)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError) as error:
        return ledger.refuse(item, f"the removed entry cannot be restated in v3: {error}")


def convert_ledgers(out: Conversion, ctx: Context, items: list[tuple[str, dict[str, Value]]]) -> None:
    ledger = Ledger(out, ctx)
    owners: dict[str, list[dict[str, Value]]] = {}
    for home, item in items:
        problem = sound(item, home)
        if problem:
            ledger.refuse(item, problem)
        else:
            route(ledger, item, owners)
    for owner, group in owners.items():
        ledger.parts(owner, group)
    for _, item in items:
        sweep_value(str(item.get("id")), item, item.census, ctx.sink, top_fields=False, prefix="snapshot.", renamed=RENAMED)  # type: ignore[attr-defined]
