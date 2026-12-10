"""`ogy put`: the one way to create and update entries. It takes one or many records; a record for an existing address
changes it, a record for a new one adds it. The whole batch is checked together and written under the lock, or nothing is.

A record is a mapping: `address: <area>/<kind>/<id>[/<part kind>/<key>...]` (or `kind`, `area` and `id`), and the fields of
the entry as the kind declares them, typed as YAML. For an existing entry a field is replaced and `field: null` removes it,
and the record names `seen`, the fingerprint its writer was shown (`ogy show`), which is checked and never stored.

A dry run (`--dry-run`) makes the same write and every check of it on a scratch copy of the repository, never the worktree: it says what the
put would write or refuse and writes nothing.

Built here: decision product/capture/decision/put-dry-run."""

from dataclasses import dataclass
lazy from collections.abc import Mapping

import any_yaml

from ogy import changeslater, kindtrial, near, putneeds, removal, removed
from ogy.decidedstamp import given_lines, refuse_hand_stamps, restamp
from ogy.edit import Editor
from ogy.fieldtypes import fields_problems
from ogy.kinds import NAME, Holds, Kind, Shape
from ogy.model import Address, parse_address
from ogy.optionput import gaps
from ogy.scratch import scratch
from ogy.seen import SEEN, missing, stale
from ogy.settle import decisions, settling_of
from ogy.target import last_seen, removal_base
from ogy.trial import would_fail
from ogy.writes import Clock, Data, WriteRefusedError, commit, utc_now
lazy from ogy.snapshot import Snapshot
lazy from ogy.target import Target

KEYS = ("address", "kind", "layer", "area", "id")


@dataclass(frozen=True)
class Put:
    address: Address
    created: bool

    def __str__(self) -> str:
        return f"{'added' if self.created else 'changed'} {self.address}"


def read_records(texts: list[str]) -> list[Mapping[object, object]]:
    """Each text is a JSON or YAML mapping or array of mappings; every mapping is one record, in order."""
    found: list[Mapping[object, object]] = []
    for number, text in enumerate(texts, 1):
        try:
            data = any_yaml.load(text)
        except any_yaml.YAMLError as error:
            raise WriteRefusedError([f"records {number}: not JSON or YAML ({error})"]) from error
        for item in data if isinstance(data, list) else [data]:
            if not isinstance(item, dict):
                raise WriteRefusedError([f"records {number}: each record is a mapping with an address and fields, not {item!r}"])
            found.append(item)
    if not found:
        raise WriteRefusedError(["no records: give a mapping or an array of mappings (an argument, --file or stdin)"])
    return found


def _address(snapshot: Snapshot, record: Mapping[object, object]) -> Address:
    text, parts = record.get("address"), [record.get(key) for key in KEYS[1:]]
    if isinstance(text, str) and not any(part is not None for part in parts):
        found = parse_address(text, snapshot.ontology)
        if found is None:
            hint = near.hint(text, map(str, snapshot.entries))
            raise WriteRefusedError([f"{text!r} is no address (<layer>/<area>/<kind>/<id>[/<part kind>/<key>...])" + hint])
        return found
    kind, layer, area, ident = parts
    if text is None and all(isinstance(part, str) for part in parts):
        return Address(str(layer), str(area), ((str(kind), str(ident)),))
    raise WriteRefusedError(["a record has an `address`, or `kind`, `layer`, `area` and `id`, as text"])


def _removed_ids(target: Target) -> set[str]:
    return {item.id for ledger in removed.read_all(target.repo / target.kb)[0].values() for item in ledger.items}


def _fields(record: Mapping[object, object]) -> Data:
    if bad := [key for key in record if not isinstance(key, str)]:
        raise WriteRefusedError([f"field names are text, not {bad[0]!r}"])
    return {str(key): value for key, value in record.items() if key not in KEYS and key != SEEN}


def unseen(snapshot: Snapshot, records: list[Mapping[object, object]], found: list[tuple[Address, Data, bool]]) -> list[str]:
    """Each record for an existing address names the fingerprint its writer was shown, and it is current; a new address names
    none (rule software/ontology/rule/claim-names-what-was-shown). All are read against the base before the batch."""
    problems: list[str] = []
    for number, (record, (address, _, new)) in enumerate(zip(records, found, strict=True), 1):
        given = record.get(SEEN)
        if new:
            why = f"{address} is new: it has no fingerprint to name; drop `{SEEN}`" if given is not None else None
        elif not isinstance(given, str):
            why = missing(address)
        else:
            why = stale(snapshot, address, given)
        problems += [f"record {number}: {why}"] if why else []
    return problems


def _new(snapshot: Snapshot, kind: Kind, address: Address, batch: set[Address], gone: set[str]) -> list[str]:
    """Why this address cannot be added now: a bad name, a missing parent, an id that was removed."""
    if str(address) in gone:
        return [f"{address} was removed; an id is never reused"]
    parent = address.parent()
    if parent is None:
        if kind.shape is Shape.INLINE:
            return [f"{address} is a part of {', '.join(kind.part_of)}: give the address of the part, under its parent"]
        names = [address.area, address.key]
        wrong = [] if kind.area in (None, address.area) else [f"{address.kind} lives in {kind.area}"]
        if kind.shape is Shape.SINGLE and address.key != address.area:
            wrong.append(f"the id of an {address.kind} is the name of its area: {address.home}/{address.kind}/{address.area}")
        if address.layer and address.layer not in kind.layers:
            wrong.append(f"{address.kind} may live in the layers {list(kind.layers)}, not {address.layer}")
        return wrong + [f"{name} is not kebab-case" for name in names if not NAME.match(name or "")]
    if parent not in snapshot.entries and parent not in batch:
        return [f"{address} has no parent: add {parent} first (it may be in the same call)"]
    if kind.shape is not Shape.INLINE or kind.holding is Holds.LIST:
        return [f"{address.kind} is not a part that can be added under {parent}"]
    return [] if kind.holding is Holds.ONE or NAME.match(address.key or "") else [f"{address.key} is not kebab-case"]


def _one(
    snapshot: Snapshot, record: Mapping[object, object], batch: set[Address], gone: set[str], seen: set[Address]
) -> tuple[Address, Data, bool]:
    """One record as (address, fields, is new), or a refusal that says why it cannot be written."""
    address, fields = _address(snapshot, record), _fields(record)
    kind = snapshot.ontology.get(address.kind)
    if kind is None:
        raise WriteRefusedError([f"no kind {address.kind} (see `kinds`)"])
    if kind.append_only or kind.holding is Holds.LIST:
        raise WriteRefusedError([f"{address} is written once: {kind.kind} is added through its own command (`answer`)"])
    if (agreed := snapshot.ontology.roles.agreed) in fields:
        raise WriteRefusedError([f"{address}: {agreed} is a person's yes, written only by `reply` to a review round"])
    if held := [part.key for part in snapshot.ontology.parts_of(kind.kind) if part.append_only and part.key in fields]:
        raise WriteRefusedError([f"{address}: {held[0]} are added through their own command (`answer`)"])
    new = address not in snapshot.entries
    if address in seen:
        raise WriteRefusedError([f"{address} is in the call twice"])
    wrong = _new(snapshot, kind, address, batch, gone) if new else []
    known = [part.key for part in snapshot.ontology.parts_of(kind.kind) if part.key]
    given = {name: value for name, value in fields.items() if value is not None or not new}
    typed = {k: v for k, v in given.items() if v is not None}
    wrong += [
        f"{problem}: {detail}"
        for problem, detail in fields_problems(snapshot.ontology, snapshot.ontology.specs(kind), typed, known, partial=not new)
    ]
    if wrong:
        raise WriteRefusedError(wrong)
    return address, given, new


def checked(target: Target, snapshot: Snapshot, records: list[Mapping[object, object]]) -> list[tuple[Address, Data, bool]]:
    """Every record as (address, fields, is new), or a refusal that names each record at fault."""
    found: list[tuple[Address, Data, bool]] = []
    problems: list[str] = []
    gone = _removed_ids(target)
    batch = {a for record in records if (a := _try(snapshot, record)) is not None}
    for number, record in enumerate(records, 1):
        try:
            found.append(_one(snapshot, record, batch, gone, {a for a, _, _ in found}))
        except WriteRefusedError as error:
            problems += [f"record {number}: {reason}" for reason in error.reasons]
    if problems:
        raise WriteRefusedError(problems)
    return found


def _try(snapshot: Snapshot, record: Mapping[object, object]) -> Address | None:
    try:
        return _address(snapshot, record)
    except WriteRefusedError:
        return None


def put(
    target: Target, records: list[Mapping[object, object]], why: str | None = None, *, now: Clock | None = None, dry_run: bool = False
) -> list[Put]:
    """Add or change every record in one atomic, checked write (the lock is held); parents are written before their parts.
    A record that drops parts (`cases: null`, a part left out) needs `why`: each dropped part gets its removed.yml item in the
    same write, so a reshaped step loses nothing silently. `dry_run`: the whole put and its checks run on a scratch
    copy of the repository; the worktree is never written."""
    if dry_run:  # the whole put on a scratch copy: a killed dry run leaves the worktree as it was
        with scratch(target) as copy:
            return put(copy, records, why, now=now)
    editor = Editor(target.repo, target.kb, target.kinds())
    snapshot = editor.snapshot()
    now = now or utc_now
    found = checked(target, snapshot, records)
    if problems := unseen(snapshot, records, found):
        raise WriteRefusedError(problems)
    if hand := refuse_hand_stamps([(address, fields) for address, fields, _ in found], snapshot):
        raise WriteRefusedError(hand)
    ordered = sorted(_stamped(snapshot, found, now), key=lambda item: len(item[0].path))
    done = [Put(address, new) for address, _, new in ordered]

    def act(ed: Editor) -> None:
        for address, fields, new in ordered:
            ed.put(address, fields) if new else ed.update(address, fields)
        restamp(ed, snapshot, given_lines(((address, fields) for address, fields, _ in ordered), snapshot))
        written = [address for address, _, _ in ordered]
        after = ed.snapshot()
        problems = (
            gaps(after, ordered)
            or kindtrial.refused(after, written)
            or putneeds.refused(snapshot, after, written)
            or changeslater.refused(snapshot, after, written)
            or would_fail(target, ed, written, snapshot)
        )
        if problems:
            raise WriteRefusedError(problems)
        _record_dropped(target, snapshot, ed.snapshot(), written, why, now=now)

    commit(target, act)
    return done


def _stamped(snapshot: Snapshot, found: list[tuple[Address, Data, bool]], now: Clock) -> list[tuple[Address, Data, bool]]:
    """A proposal's `at` is ogy's, never a hand's: refused in a record, stamped on every proposal written to an answered
    decision, so the decision is asked again (software/ontology/decision/re-ask-conditions)."""
    names = settling_of(snapshot)
    if names is None:
        return found
    key, settling_kind = snapshot.ontology.get(names.proposal), snapshot.ontology.settling_kind()
    settler = settling_kind.kind if settling_kind else ""
    inline = key.key if key and key.key else names.proposal
    proposals = [(address, fields) for address, fields, _ in found if address.kind == names.proposal]
    proposals += [  # a decision written with its proposal inline
        (address.part(names.proposal), given)
        for address, fields, _ in found
        if address.kind == settler and isinstance(given := fields.get(inline), dict)
    ]
    if hand := [str(address) for address, fields in proposals if names.at in fields]:
        raise WriteRefusedError(
            [f"{address}: {names.at} is stamped by ogy when the decision has an answer, never given" for address in hand]
        )
    answered = {decision.address for decision in decisions(snapshot) if decision.answers}
    stamp = now().isoformat()  # as answers keep theirs: ISO text
    for address, fields in proposals:
        if address.parent() in answered:
            fields[names.at] = stamp  # an inline proposal is the same dict as in its decision's record
    return found


def _record_dropped(target: Target, before: Snapshot, after: Snapshot, roots: list[Address], why: str | None, *, now: Clock) -> None:
    """The parts under the records' addresses that the batch dropped, each recorded in its area's removed.yml when the base had it."""
    dropped = [
        address
        for address in before.entries
        if address not in after.entries
        and address not in roots
        and any(address.home == root.home and address.path[: len(root.path)] == root.path for root in roots)
    ]
    dropped = [
        address
        for address in dropped
        if address.parent() not in dropped  # a dropped part takes its own parts
        and before.kind_of(address).holding is Holds.MAP
    ]  # a single part is a field of its parent: its change shows there
    base = removal_base(target)
    dropped = [address for address in dropped if removal.recorded(base, address, before.ontology)]  # one born since the base: Git keeps it
    if not dropped:
        return
    if not why or not why.strip():
        raise WriteRefusedError([f"the batch drops {', '.join(map(str, dropped))}: give --why (a decision address, or plain words)"])
    at, seen = now(), last_seen(target.repo)
    items = [removal.build_item(before, address, why, None, at=at, last_seen=seen, ontology=target.ontology) for address in dropped]
    problems = removed.check_why(items, removal.known_addresses(before), before.ontology.roles.agreed)
    if problems:
        raise WriteRefusedError([f"{problem.code}: {problem.detail}" for problem in problems])
    for address, item in zip(dropped, items, strict=True):
        try:
            removed.append(target.repo / target.kb, address.home, item, lambda new: removal.snapshot_problems(before, new))
        except removed.RemovedError as error:
            raise WriteRefusedError([str(error)]) from error
