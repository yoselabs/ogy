"""`ogy migrate`: the entries follow the renames, merges and drops their kinds declare (see `ogy.kindchange`, `ogy.retype`), in
one checked write.

Every old name is rewritten (`kindchange.changes`); an agreement and a built line that were current stay current when only
names changed (`kindchange.Kept`); a dropped field that held a value is printed and its entry's agreement is left, so the
owner sees the entry as changed since agreed. The entries of a fixed folder their kind moved out of (`moved_from`) go to the
`shared` area of its first layer, with the area's own entry when it has none and the folder's removed items, every address
renamed as `ogy move` renames it. Nothing is recorded: Git keeps the old names and places. A removed item no removal writes now
(`removal.unrecorded`: the base never had its entry, as when the base was read from an unpushed land branch) is taken out of its
ledger and printed; Git keeps it."""

from dataclasses import dataclass, field

from atomic_io import atomic_write_text

from ogy import built, builtmigrate, removal, removed, removed_moves
from ogy.base import read_ledgers
from ogy.edit import Editor
from ogy.fieldtypes import AGREED_HASH
from ogy.kindchange import Change, Kept, before, changes, moved_table
from ogy.ledgers import migrated_ledgers, named_now
from ogy.model import Address, Problem, home_address
from ogy.moves import renamer
from ogy.relocate import rename_all
from ogy.restamp import proven
from ogy.retype import Retype, applied, collisions, retype
from ogy.snapshot import Snapshot, build, kb_paths
from ogy.source import WorktreeSource
from ogy.target import removal_base, removal_source
from ogy.writes import WriteRefusedError, commit, files, findings_after
lazy from ogy.target import Target


@dataclass(frozen=True)
class Migrated:
    changes: list[Change]
    agreed: list[Address]  # agreements re-set to the fingerprint after the migration
    built: list[str]  # built lines carried to the new format (`converted`) or kept current across a rename
    files: list[str]
    moved: list[tuple[Address, Address]] = field(default_factory=list)  # out of a fixed folder their kind moved out of
    retyped: list[tuple[str, str]] = field(default_factory=list)  # files under a renamed kind: (old path, new path)
    unbuilt: list[str] = field(default_factory=list)  # built lines deleted: their entry is not tracked
    baselined: list[str] = field(default_factory=list)  # first built lines written without a run (`how: baseline`)
    unconverted: dict[str, str] = field(default_factory=dict)  # old built lines left as they are, with why
    stale: dict[str, str] = field(default_factory=dict)  # old built lines of an entry never proved when written: deleted, with why
    unrecorded: list[str] = field(default_factory=list)  # removed items taken out: the base never had their entry

    def lines(self) -> list[str]:
        parts = (self.changes, self.moved, self.retyped, self.built, self.unbuilt, self.agreed)
        parts += (self.unrecorded, self.baselined, self.unconverted, self.stale)
        if not any(parts):
            return ["nothing to migrate"]
        out = [f"dropped the removed item {text}: the base never had it (Git keeps it)" for text in self.unrecorded]
        out += [
            f"moved {old} to {new} (a kind was renamed)" if old != new else f"renamed the kind names in {new}" for old, new in self.retyped
        ]
        out += [
            f"renamed {c.address} {c.field} to {c.new}"
            if c.new
            else f"dropped {c.address} {c.field} (it held {c.value!r}): the owner sees this entry as changed"
            for c in self.changes
        ]
        out += [f"moved {old} to {new}: `ogy move` it to the area that uses it" for old, new in self.moved]
        out += [f"kept the agreement current: {address}" for address in self.agreed]
        out += [f"deleted the built line of {text}: it is not tracked" for text in self.unbuilt]
        out += [f"first built line of {text}: baseline, never checked against code" for text in self.baselined]
        out += [f"left the old built line of {text}: {why}" for text, why in self.unconverted.items()]
        out += [f"deleted the built line of {text}, so it is unbuilt: {why}" for text, why in self.stale.items()]
        return out + [f"rewrote the built line of {text}" for text in self.built]


def _agreements(snapshot: Snapshot, kept: Kept) -> dict[Address, dict[str, object]]:
    found: dict[Address, dict[str, object]] = {}
    for address, entry in snapshot.entries.items():
        agreed = entry.fields.get(snapshot.ontology.roles.agreed)
        given = agreed.get(AGREED_HASH) if isinstance(agreed, dict) else None
        if isinstance(agreed, dict) and isinstance(given, str) and (now := kept.hash(address, given)) not in (None, given):
            found[address] = {**agreed, AGREED_HASH: now}
    return found


def _rehome(ed: Editor, target: Target, snapshot: Snapshot, table: dict[Address, Address]) -> list[tuple[Address, Address]]:
    """Move every entry of the fixed folders in `table` to its new home, rename every address under them and move their ledgers."""
    moved = []
    for address in sorted(a for a in snapshot.entries if a.parent() is None and Address("", a.area, ()) in table):
        home = table[Address("", address.area, ())]
        new = Address(home.layer, home.area, address.path)
        ed.relocate(address, new.home)
        moved.append((address, new))
    area = snapshot.ontology.area_kind()
    homes = [Address(home.layer, home.area, ((area.kind, snapshot.ontology.shared),)) for home in table.values()] if area else []
    for here in homes:
        if here not in snapshot.entries:
            ed.put(here, snapshot.ontology.shared_fields())
    rename_all(ed, target, snapshot, table)
    root = target.repo / target.kb
    for old, new in table.items():
        removed_moves.rehome(root, str(old), str(new))
        if (root / old.area).is_dir() and not any((root / old.area).iterdir()):
            (root / old.area).rmdir()
    return moved


def _retyped(target: Target, raw: dict[str, str]) -> tuple[dict[str, str | None], tuple[Snapshot, Snapshot] | None, list[tuple[str, str]]]:
    """The files the kind renames change (none collide), the knowledge base as it was under the old kind names, read with
    every declared rename and with the kind renames only (None when no kind was renamed), and each changed file as (old path,
    new path)."""
    ontology = target.kinds()
    changed = retype(ontology, raw, stuck={})
    if not changed:
        return {}, None, []
    work, gone = Retype(ontology), [rel for rel, text in changed.items() if text is None]
    pairs = [(rel, work.path(rel)) for rel in gone] + [(rel, rel) for rel in changed if changed[rel] is not None and rel in raw]
    old = {rel: raw[rel] for rel in kb_paths(raw)}
    return changed, (build(before(ontology), old), build(before(ontology, fields_too=False), old)), sorted(pairs)


def migrate(target: Target) -> Migrated:
    """Write the migration of the worktree (the lock is held); refuses, writing nothing, when two files would become one or
    when it leaves a new error."""
    ontology, work, raw = target.kinds(), Retype(target.kinds()), files(target)
    if stuck := collisions(ontology, raw):
        raise WriteRefusedError(sorted({f"{Problem.NEEDS_MIGRATION}: {why}" for why in stuck.values()}))
    retyped, olds, pairs = _retyped(target, raw)
    was, also = olds or (None, None)
    now = applied(ontology, raw, stuck={})
    snapshot = build(ontology, {rel: now[rel] for rel in kb_paths(now)}) if was else Editor(target.repo, target.kb, ontology).snapshot()
    after, found = changes(snapshot)
    root, homes = target.repo / target.kb, snapshot.ontology.moved_homes()
    table = {
        **moved_table(snapshot),
        **{Address("", old, ()): home_address(new) for old, new in homes.items() if (root / old / removed.FILE).is_file()},
    }
    tidied = [address for address, entry in after.entries.items() if entry is not snapshot.entries[address]]
    stamped: dict[Address, dict[str, object]] = {} if was else proven(target.repo, target.kb, snapshot)
    stale = _unrecorded(target, snapshot)
    if not found and not table and not tidied and not retyped and not stamped and not stale and not builtmigrate.owed(root, after):
        return Migrated([], [], [], [])
    kept = Kept(snapshot, was, (lambda text: next((old for old in work.olds(text) if was.resolve(old)), text)) if was else str, also)
    agreed = {**stamped, **_agreements(snapshot, kept)}
    lines: list[str] = []
    unbuilt: list[str] = []
    moved: list[tuple[Address, Address]] = []
    plan = builtmigrate.Plan()

    def act(ed: Editor) -> None:
        for home, ids in stale.items():
            removed.drop(root, home, ids)
        for rel, text in retyped.items():
            if text is None:
                (root / rel).unlink()
                if not any((root / rel).parent.iterdir()):
                    (root / rel).parent.rmdir()  # an old kind's folder it left empty
            else:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                atomic_write_text(root / rel, text)
        for address, entry in snapshot.entries.items():
            now = {**after.entries[address].fields, **({snapshot.ontology.roles.agreed: agreed[address]} if address in agreed else {})}
            update = {name: now.get(name) for name in {*entry.fields, *now} if now.get(name) != entry.fields.get(name)}
            if update:
                ed.update(address, update, snap=snapshot)
        history = lambda: builtmigrate.History(target.repo, target.kb, after)  # noqa: E731
        made = builtmigrate.rebuilt(root, after, kept, history, WorktreeSource(target.repo, target.kb))
        for source, content in made.files.items():
            built.write(root, source, content)
        lines.extend([*made.converted, *made.refreshed])
        unbuilt.extend(made.deleted)
        plan.baselined, plan.unconverted, plan.stale = made.baselined, made.unconverted, made.stale
        moved.extend(_rehome(ed, target, snapshot, table) if table else [])

    names = renamer(table) if table else work.address
    known = findings_after(target, retyped) if retyped else None
    written = commit(target, act, names, known)
    gone = sorted(text for ids in stale.values() for text in ids)
    return Migrated(
        found,
        sorted(agreed),
        lines,
        written,
        moved,
        pairs,
        unbuilt,
        unrecorded=gone,
        baselined=plan.baselined,
        unconverted=plan.unconverted,
        stale=plan.stale,
    )


def _unrecorded(target: Target, snapshot: Snapshot) -> dict[str, list[str]]:
    """The items of each home's ledger that no removal writes now (`removal.unrecorded`), against the removal base."""
    older = removal_source(target)
    written = read_ledgers(older)[0] if older else {}
    landed = named_now(migrated_ledgers(written, snapshot), snapshot)  # as written, and as `ogy migrate` writes it
    base_ids = [item.id for ledgers in (written, landed) for ledger in ledgers.values() for item in ledger.items]
    base = removal_base(target)
    found = {
        home: removal.unrecorded(ledger.items, base, base_ids, snapshot.ontology)
        for home, ledger in removed.read_all(target.repo / target.kb)[0].items()
    }
    return {home: ids for home, ids in found.items() if ids}
