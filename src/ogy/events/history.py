"""Retained event accounts and immutable entry content, without effective projection."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import partial
from types import MappingProxyType
from typing import TYPE_CHECKING, cast

import any_yaml

from ogy.entries.check_scope import per_active_record
from ogy.entries.directed_graph import cyclic_components, reachable
from ogy.entries.field_fills import bind_options
from ogy.entries.fields import Path as FieldPath
from ogy.entries.fields import leaf_fields
from ogy.entries.fingerprints import fingerprint
from ogy.entries.identities import collision_key, validate_identity
from ogy.entries.model import Record, Value, record_data, same_literal, validate_entry
from ogy.entries.qualified_ids import retired_keys
from ogy.entries.values import Unresolved
from ogy.events.base_validation import validate_bases
from ogy.events.history_chain import head, validate_chains
from ogy.events.history_events import content_key, read_event, references, require
from ogy.events.history_keys import HISTORY_GROUPS
from ogy.events.history_merge import mark_lagging, merged_heads, merged_lines, validate_order, with_strays
from ogy.events.history_moves import followed, rewritten_content, withdrawn_with_content
from ogy.events.history_retirements import validate_retirements
from ogy.events.history_writes import Ledger
from ogy.events.receipt_records import reviewed_area_members, validate_receipt
from ogy.events.set_aside import set_aside, validate_resolves

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Mapping
    from pathlib import Path


def live_fingerprint(entry: Record) -> str:
    return fingerprint(record_data(entry))


@dataclass(frozen=True)
class History:
    """The stored event and content files. `events` and `content` are what readers see: the stored ones with moves applied."""

    stored_events: Mapping[str, Record] = field(default_factory=dict)
    stored_content: Mapping[str, Record] = field(default_factory=dict)
    baseline: Mapping[str, Record] = field(default_factory=dict, repr=False, compare=False)
    follow: bool = True
    # Pure functions of the immutable events; a replaced History starts empty.
    memo: dict[object, object] = field(default_factory=dict, init=False, repr=False, compare=False)

    def __getstate__(self) -> dict[str, object]:
        """The memo is derived scratch, not content: copies and serialisations carry the records only."""
        return {name: value for name, value in self.__dict__.items() if name != "memo"}

    def __setstate__(self, state: dict[str, object]) -> None:
        self.__dict__.update(state, memo={})

    def view(self) -> tuple[Mapping[str, Record], Mapping[str, Record]]:
        found = self.memo.get("view")
        if found is None:
            stored = (self.stored_events, self.stored_content)
            found = self.memo["view"] = followed(*stored) if self.follow else stored
        return cast("tuple[Mapping[str, Record], Mapping[str, Record]]", found)

    @property
    def events(self) -> Mapping[str, Record]:
        return self.view()[0]

    @property
    def content(self) -> Mapping[str, Record]:
        return self.view()[1]

    @property
    def set_aside(self) -> frozenset[str]:
        """The events a resolve set aside: kept in the history, counted by no answer and no creation."""
        found = self.memo.get("set_aside")
        if found is None:
            found = self.memo["set_aside"] = set_aside(self.events)
        return cast("frozenset[str]", found)

    def event_references(self, key: str) -> tuple[dict[str, Value], dict[str, Value]]:
        """The validated before and after address-to-fingerprint maps of one event, parsed once per History."""
        found = self.memo.get(("refs", key))
        if found is None:
            event = self.events[key]
            found = self.memo[("refs", key)] = (references(event.value("before")), references(event.value("after")))
        return cast("tuple[dict[str, Value], dict[str, Value]]", found)

    def unretained_references(self) -> tuple[tuple[str, str], ...]:
        """Distinct (address, fingerprint) pairs the events cite that no stored content holds, built once per History."""
        found = self.memo.get("unretained")
        if found is None:
            pairs = {
                (address, ref)
                for key in self.events
                for side in self.event_references(key)
                for address, ref in side.items()
                if isinstance(ref, str) and ref not in self.content
            }
            found = self.memo["unretained"] = tuple(sorted(pairs))
        return cast("tuple[tuple[str, str], ...]", found)

    def __post_init__(self) -> None:
        for name, records in (
            ("stored_events", self.stored_events),
            ("stored_content", self.stored_content),
            ("baseline", self.baseline),
        ):
            object.__setattr__(
                self,
                name,
                MappingProxyType(
                    {key: value if value.frozen else Record(record_data(value), readonly=True) for key, value in records.items()}
                ),
            )

    def __deepcopy__(self, memo: dict[int, object]) -> History:
        """All mappings and their records are immutable; detached snapshots can share them."""
        return self

    def reviewed(self, entries: dict[str, Record]) -> History:
        """Freeze live references for read-only projections without retaining new files."""
        baseline = dict(self.baseline)
        live_refs: dict[str, str] = {}
        for address, ref in self.unretained_references():
            live = entries.get(address)
            if ref in baseline or live is None:
                continue
            if address not in live_refs:
                live_refs[address] = per_active_record(live, ("fingerprint",), partial(live_fingerprint, live))
            if live_refs[address] == ref:
                baseline[ref] = Record(record_data(live), readonly=True)
        if len(baseline) == len(self.baseline):
            return self
        key = ("reviewed", *sorted(baseline.keys() - self.baseline.keys()))
        found = cast("History | None", self.memo.get(key))
        if found is None:
            found = self.memo[key] = replace(self, baseline=baseline)
            if "view" in self.memo:  # moves are applied to the stored records, which widening the baseline leaves alone
                found.memo["view"] = self.memo["view"]
        return found

    def retained(self, address: str, ref: str) -> Record | None:
        """The content `ref` names as this History holds it: the same whatever the live entries are."""
        saved = self.content.get(ref) or self.baseline.get(ref)
        return saved if saved is not None and saved.address == address else None

    @property
    def self_contained(self) -> bool:
        """Every state the events cite is retained, so what is computed from them holds for any live entries."""
        found = self.memo.get("self_contained")
        if found is None:
            found = self.memo["self_contained"] = all(self.retained(*pair) is not None for pair in self.unretained_references())
        return cast("bool", found)

    def resolve(self, address: str, ref: str, entries: Mapping[str, Record]) -> dict[str, Value]:
        saved = self.retained(address, ref)
        if saved is not None:
            return record_data(saved)
        live = entries.get(address)
        if live is not None and fingerprint(record_data(live)) == ref:
            return record_data(live)
        message = f"dangling history reference {address} at {ref}"
        raise ValueError(message)

    def images(self, address: str, entries: Mapping[str, Record]) -> Callable[[str], Value]:
        return partial(self.resolve, address, entries=entries)

    def ancestors(self) -> Mapping[str, frozenset[str]]:
        """Each event with everything it follows: the causal order the merge rules read."""
        found = self.memo.get("ancestors")
        if found is None:
            found = self.memo["ancestors"] = invert(closure_of(index_history(self)))
        return cast("Mapping[str, frozenset[str]]", found)

    def ledger(self, entries: Mapping[str, Record]) -> Ledger:
        return Ledger(
            self.events,
            self.ancestors(),
            lambda address, ref: self.resolve(address, ref, entries),
            lambda key, target, seen=None: self.held(key, target, entries, seen),
        )

    def held(self, key: str, target: str, entries: Mapping[str, Record], seen: Collection[str] | None = None) -> dict[FieldPath, Value]:
        """The fields of `target` the option the answer `key` chose holds there. `seen` is what a settlement had seen."""
        patch = record_data(self.reviewed_option(self.events[key], entries)).get("sets")
        if seen is not None and not (isinstance(patch, dict) and target in patch) and self.withdrawn_unseen(target, seen):
            # A withdrawal the settlement did not see took the rule out of the question; what the answer held then still counts,
            # or what was written then would no longer add up.
            patch = self.offered_then(self.stored_events[key]).get("sets")
        return leaf_fields(patch[target]) if isinstance(patch, dict) and target in patch else {}

    def freed(self) -> frozenset[str]:
        """What a withdrawal that names its question took out; one pass over the events."""
        found = self.memo.get("freed")
        if found is None:
            found = self.memo["freed"] = withdrawn_with_content(self.stored_events)
        return cast("frozenset[str]", found)

    def withdrawn_unseen(self, target: str, seen: Collection[str]) -> bool:
        return target in self.freed() and not any(
            event.text("operation") == "remove" and target in event.child("before").data
            for key, event in self.stored_events.items()
            if key in seen
        )

    def offered_then(self, event: Record) -> dict[str, Value]:
        """The option an answer chose, as its question stood then; nothing where that version is not retained."""
        choice = event.child("choice")
        ref = references(event.value("before")).get(choice.text("decision"))
        question = self.stored_content.get(ref) if isinstance(ref, str) else None
        if question is None or not choice.has("option"):
            return {}
        fills = choice.value("fills")
        options = bind_options(question, fills if isinstance(fills, dict) else {})
        return next((record_data(option) for option in options if option.text("id") == choice.text("option")), {})

    def head(self, target: str, entries: Mapping[str, Record]) -> tuple[tuple[str, ...], Value] | None:
        """The chain head (or the merged heads) of `target`; raises on a fork."""
        ledger = self.ledger(entries)
        return with_strays(ledger, target, head(self.events, target, partial(merged_lines, ledger, target)))

    def data(self) -> Value:
        return {
            "events": {key: record_data(event) for key, event in self.stored_events.items()},
            "content": {key: record_data(entry) for key, entry in self.stored_content.items()},
        }

    def reviewed_option(self, event: Record, entries: Mapping[str, Record]) -> Record:
        """Resolve and bind the selected option from its immutable before-image."""
        found = self.memo.get(("option", id(event)))
        if found is not None:
            return cast("tuple[Record, Record]", found)[1]
        choice = event.child("choice")
        if not choice.has("option"):
            return Record({})  # a postponement that named no option
        decision = choice.text("decision")
        ref = references(event.value("before")).get(decision)
        require(isinstance(ref, str), "answer choice requires its retained decision baseline")
        if not isinstance(ref, str):
            return Record({})
        baseline = Record(self.resolve(decision, ref, entries))
        fills = choice.value("fills")
        supplied: dict[str, Value] = fills if isinstance(fills, dict) else {}
        options = [option for option in bind_options(baseline, supplied) if option.text("id") == choice.text("option")]
        require(len(options) == 1, "dangling answer choice option")
        if self.retained(decision, ref) is not None:
            # The event is kept beside its option so that its id is never reused.
            self.memo[("option", id(event))] = event, options[0]
        return options[0]


def read_content(key: str, value: Value) -> Record:
    entry = validate_entry(value)
    require(content_key(key) and fingerprint(record_data(entry)) == key, f"content filename does not match fingerprint: {key}")
    return Record(record_data(entry), readonly=True)


def decode_history(files: dict[Path, bytes], root: Path) -> History:
    events: dict[str, Record] = {}
    content: dict[str, Record] = {}
    for path, raw in files.items():
        relative = path.relative_to(root)
        require(len(relative.parts) == 3 and relative.parts[1] in HISTORY_GROUPS, f"invalid history path: {relative}")
        value = cast("Value", any_yaml.load_plain(raw.decode("utf-8")))
        key = path.stem
        if relative.parts[1] == "events":
            events[key] = read_event(key, value)
        else:
            content[key] = read_content(key, value)
    return History(events, content)


@dataclass(frozen=True)
class IndexedEvent:
    record: Record
    before: dict[str, Value]
    after: dict[str, Value]
    supersedes: tuple[Record, ...]


@dataclass(frozen=True)
class HistoryIndex:
    events: dict[str, IndexedEvent] = field(default_factory=dict)
    participants: dict[str, set[str]] = field(default_factory=dict)
    producers: dict[tuple[str, str], set[str]] = field(default_factory=dict)
    consumers: dict[tuple[str, str], set[str]] = field(default_factory=dict)


def index_history(history: History) -> HistoryIndex:
    index = HistoryIndex()
    identities: set[str] = set()
    for key, event in history.events.items():
        identity = collision_key(key)
        require(identity not in identities, f"event file identity collision: {key}")
        identities.add(identity)
        data = record_data(event)
        read_event(key, record_data(history.stored_events[key]))  # sealed as written, before moves are applied
        before, after = references(data["before"]), references(data["after"])
        raw = data.get("supersedes", [])
        supersedes = tuple(Record(item) for item in raw if isinstance(item, dict)) if isinstance(raw, list) else ()
        index.events[key] = IndexedEvent(event, before, after, supersedes)
        for target in before:
            index.participants.setdefault(target, set()).add(key)
            a, b = before[target], after[target]
            if a == b:
                continue
            if isinstance(a, str):
                index.consumers.setdefault((target, a), set()).add(key)
            if isinstance(b, str):
                index.producers.setdefault((target, b), set()).add(key)
    return index


def explicit_edges(index: HistoryIndex) -> dict[str, set[str]]:
    edges: dict[str, set[str]] = {key: set() for key in index.events}
    for key in edges:
        for item in index.events[key].record.records("follows"):
            prior, target = item.text("event"), item.text("target")
            require(prior in edges, f"dangling follows reference {prior} for {target}")
            require(target in index.events[prior].before, "followed target is outside the earlier event")
            edges[prior].add(key)
        for item in index.events[key].supersedes:
            prior, target = item.text("event"), item.text("target")
            require(prior in edges, f"dangling supersedes reference {prior} for {target}")
            require(target in index.events[prior].before, "superseded target is outside the earlier event")
            require(target in index.events[key].before, "supersedes target is outside this event")
            edges[prior].add(key)
    return edges


def precedence(index: HistoryIndex) -> dict[str, set[str]]:
    edges = explicit_edges(index)
    require(not cyclic_components(edges), "history precedence cycle")
    explicit = {key: reachable({key}, edges) for key in edges}
    for match in index.producers.keys() & index.consumers.keys():
        producers, consumers = index.producers[match], index.consumers[match]
        # A fingerprint names content, not its occurrence. A repeated baseline cannot order a fork.
        if len(producers) != 1 or len(consumers) != 1:
            continue
        left, right = next(iter(producers)), next(iter(consumers))
        if right in explicit[left] or left in explicit[right]:
            continue
        edges[left].add(right)
    return edges


def closure_of(index: HistoryIndex) -> dict[str, set[str]]:
    """Each event with everything that follows it."""
    edges = precedence(index)
    require(not cyclic_components(edges), "history conflict: ambiguous before/after fork cycle")
    return {key: reachable({key}, edges) for key in edges}


def invert(closure: Mapping[str, set[str]]) -> Mapping[str, frozenset[str]]:
    found: dict[str, set[str]] = {key: set() for key in closure}
    for earlier, later in closure.items():
        for key in later:
            found[key].add(earlier)
    return MappingProxyType({key: frozenset(value) for key, value in found.items()})


def validate_history(history: History, entries: dict[str, Record], *, forks: dict[str, tuple[str, ...]] | None = None) -> None:
    used = set()
    index = index_history(history)
    raw = replace(history, follow=False)  # what the owner saw and sealed is checked as stored
    for event_id, event in index.events.items():
        for side in (event.before, event.after):
            identities: dict[str, str] = {}
            for address, ref in side.items():
                if isinstance(ref, str):
                    identity = Record(history.resolve(address, ref, entries)).text("id")
                    key = collision_key(identity)
                    previous = identities.get(key)
                    validate_identity(identity, () if previous is None else (previous,))
                    identities[key] = identity
                    used.add(ref)
        losses = False
        for address, before in event.before.items():
            if not isinstance(before, str):
                continue
            after = event.after[address]
            old = history.resolve(address, before, entries)
            new = history.resolve(address, after, entries) if isinstance(after, str) else None
            losses |= bool(retired_keys(address, old, new))
        operation = event.record.text("operation")
        require(operation != "remove" or losses, "remove must retain a removed target or part")
        require(operation != "put" or not losses, "put cannot disguise removed identities; use remove, answer or convert")
        if event.record.text("operation") == "answer":
            option = raw.reviewed_option(raw.events[event_id], entries)
            validate_receipt(raw.events[event_id], option, events=raw.events)
            validate_area_members(raw.events[event_id], option, raw, entries)
    for key, entry in history.content.items():
        read_content(key, record_data(entry))
    require(history.content.keys() <= used | set(rewritten_content(history.stored_events).values()), "orphan history content file")
    closure = closure_of(index)
    events = {key: indexed.record for key, indexed in index.events.items()}
    ledger = Ledger(
        events,
        invert(closure),
        lambda address, ref: history.resolve(address, ref, entries),
        lambda key, target, seen=None: history.held(key, target, entries, seen),
    )
    found: dict[str, bool] = {}

    def merged(target: str) -> bool:
        if target not in found:
            live = entries.get(target)
            image = Unresolved.MISSING if live is None else record_data(live)
            found[target] = merged_heads(ledger, target, image)
        return found[target]

    images_now: dict[str, Value] = {target: record_data(entries[target]) for target in index.participants if target in entries}
    validate_order(ledger, index.participants, images_now, forks=forks)
    validate_chains(history.events, closure, merged, forks=forks)
    if forks is not None:
        mark_lagging(ledger, images_now, forks)
    validate_resolves(history.events, ledger.ancestors)
    validate_bases(ledger, entries, history.resolve)
    validate_retirements(history, entries, index.events, closure)


def validate_area_members(event: Record, option: Record, history: History, entries: dict[str, Record]) -> None:
    """Retained membership may outlive a decision; removal keeps its historical identity."""
    if not event.has("area_members"):
        return
    members = event.child("area_members")
    require(
        members.data == reviewed_area_members(event.child("receipt"), event.child("choice").text("decision"), option.text("id")),
        "invalid area grant membership: differs from reviewed display",
    )
    targets = {target for target in option.child("delegates").strings("targets") if target.startswith("area/")}
    require(set(members.data) == targets, "invalid area grant membership: targets differ from reviewed grant")
    known = {
        entry.address
        for entry in (*entries.values(), *history.content.values(), *history.baseline.values())
        if entry.text("kind") == "decision"
    }
    for target in members.data:
        require(set(members.strings(target)) <= known, "invalid area grant membership: unknown decision")


def require_import_mappings(events: object, content: object) -> None:
    require(isinstance(events, dict) and isinstance(content, dict), "history imports require event and content mappings")


def extend_history(history: History, events: dict[str, Value], content: dict[str, Value]) -> History:
    require_import_mappings(events, content)
    require(all(isinstance(key, str) for records in (events, content) for key in records), "history import keys must be text")
    merged_events, merged_content = dict(history.stored_events), dict(history.stored_content)
    for key, value in events.items():
        event = read_event(key, value)
        require(
            key not in merged_events or same_literal(record_data(merged_events[key]), record_data(event)),
            f"immutable event conflict: {key}",
        )
        merged_events[key] = event
    for key, value in content.items():
        entry = read_content(key, value)
        require(
            key not in merged_content or same_literal(record_data(merged_content[key]), record_data(entry)),
            f"immutable content conflict: {key}",
        )
        merged_content[key] = entry
    return History(merged_events, merged_content)
