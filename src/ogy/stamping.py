"""`ogy stamp --report <file>`: a test report writes the built lines (decisions software/ontology/decision/built-line-writer, answered
pairs-or-statement, and stamping-across-languages, answered junit-report; the rows of change-detection-design 3.4).

The report is JUnit XML (`ogy.junit`), so a pytest, vitest or cargo run proves an entry alike and nothing here knows a test runner.
Each entry that needs a proof is judged on its own row, then the entries that only moved in what they read:

- no line, every proof green (a place: it resolves): the line is written;
- a proof failed: the line is deleted (a red test never leaves its entry built); a proof skipped, missing or unresolved: nothing changes;
- `own` moved: the line is written only when the entry and its own witness moved together, one of its proof receipts differs under the
  same id or a proof item was added and none dropped; else it stays `changed` and waits for a statement (`ogy.statement`);
- a receipt of `src` that moved alone is never written; it is written with the entry's own change;
- only inputs, the set of proof ids or a test's receipt moved (a recheck): written once the entries it reads are not themselves waiting.

A carried or reason entry has no test: it is rewritten only when it moved in its inputs alone, after the same wait."""

import dataclasses
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from ogy import built, captured, evidence, junit, movedwork, proofreceipt
from ogy.marks import waits_for
from ogy.model import link_values
from ogy.verdict import RefusalError, Verdict
from ogy.writes import files, locked, restore

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping

    from ogy.model import Address
    from ogy.snapshot import Snapshot
    from ogy.target import Target

__all__ = ["Plan", "Stamped", "judge", "line_of", "stamp_passed"]


@dataclass
class Plan:
    """What a run does, by address: lines to write, lines to delete, and what it leaves with the reason."""

    write: dict[str, built.Line] = field(default_factory=dict)
    delete: list[str] = field(default_factory=list)
    changed: dict[str, list[str]] = field(default_factory=dict)  # `own` moved with no witness: waits for a statement; the names moved
    waiting: dict[str, str] = field(default_factory=dict)  # a recheck held back: the entry it reads that is itself waiting
    left: list[str] = field(default_factory=list)  # a proof skipped, missing or unresolved: the line stays as it is
    legacy: list[str] = field(default_factory=list)  # a line of the old format: `ogy migrate` first
    rechecks: dict[str, list[str]] = field(default_factory=dict)  # held for the second pass: the names moved
    red: bool = False  # a proof failed in this run (whether or not its entry had a line)
    repaired: list[str] = field(default_factory=list)  # a capture whose commit did not hold its body, and what it was given


type Commit = captured.Holds  # (path, fragment, body hash) -> HEAD when HEAD holds that body, else empty (`captured.head_of`)


def line_of(snapshot: Snapshot, read: evidence.Read, address: Address, how: str = built.RUN, commit: Commit | None = None) -> built.Line:
    """The built line of an entry as it is now: its parts, a receipt for each proof item and each `src` item `read` can find, and
    with `commit` the capture (context hash and commit) of each code citation among them."""
    schemes, entry = snapshot.ontology.declared.evidence, snapshot.entries[address]
    parts = snapshot.parts(address)
    receipts = {link: evidence.receipt(link, read, schemes) for link in link_values(entry.fields.get(snapshot.ontology.roles.src))}
    proofs = {item: proofreceipt.receipt(item, read, schemes) for item in parts.proofs}
    found = {link: hash_ for link, hash_ in receipts.items() if hash_ is not None}
    kept = {link: got.text for link in found if commit is not None and (got := captured.of(link, read, schemes, commit)) is not None}
    return built.Line(parts.own, parts.inputs, proofs, found, how, captured=kept)


type Proved = tuple[junit.Outcome, list[str], int]


def _proved(snapshot: Snapshot, read: evidence.Read, report: junit.Report, items: tuple[str, ...]) -> Proved:
    """The outcome of an entry's proof items together (red beats skipped beats missing beats green), the reasonless skips found, and the
    cases of the report its test items named. A place is green when it resolves and missing when it does not (it is not in a report)."""
    schemes, named = snapshot.ontology.declared.evidence, 0
    outcomes: set[junit.Outcome] = set()
    reasonless: list[str] = []
    for item in items:
        if evidence.is_place(item, schemes):
            outcomes.add(junit.Outcome.GREEN if proofreceipt.receipt(item, read, schemes) != proofreceipt.UNREAD else junit.Outcome.MISSING)
            continue
        found, cases = junit.outcome(item, report)
        outcomes.add(found)
        named += len(cases)
        reasonless += [item for case in cases if case.reasonless]
    for rank in (junit.Outcome.RED, junit.Outcome.SKIPPED, junit.Outcome.MISSING):
        if rank in outcomes:
            return rank, reasonless, named
    return junit.Outcome.GREEN, reasonless, named


def _places(snapshot: Snapshot, address: Address) -> frozenset[str]:
    """The proof items of an entry that are places in code, not tests."""
    schemes = snapshot.ontology.declared.evidence
    return frozenset(item for item in snapshot.parts(address).proofs if evidence.is_place(item, schemes))


def _paired(old: built.Line, new: built.Line) -> bool:
    """The entry's own witness moved with it: a proof receipt differs under the same id, or a proof item was added and none dropped."""
    moved = any(old.proofs[item] != new.proofs[item] for item in old.proofs.keys() & new.proofs.keys())
    return moved or (bool(new.proofs.keys() - old.proofs.keys()) and not old.proofs.keys() - new.proofs.keys())


def _refreshed(
    old: built.Line,
    new: built.Line,
    places: Collection[str] = (),
    *,
    how: str | None = None,
) -> built.Line:
    """The line after a run that only refreshes it: what moved is `new`'s, the `src` receipts and the receipts of the places among the
    proof items (`places`) are the old ones (a receipt of code that moved alone is never written: it is `code changed`, for hands), and a
    statement stays the basis of the line until the entry and its witness move together."""
    proofs = {item: old.proofs[item] if item in places and item in old.proofs else receipt for item, receipt in new.proofs.items()}
    sourced, kept = _sources(old, new)
    if old.how == built.STATED:
        return built.Line(new.own, new.inputs, proofs, sourced, built.STATED, old.stated, kept)
    return built.Line(new.own, new.inputs, proofs, sourced, how or built.RUN, captured=kept)


def _sources(old: built.Line, new: built.Line) -> tuple[dict[str, str], dict[str, str]]:
    """The `sourced` and `captured` of a refreshed line. A run never writes a receipt of code that moved alone: every citation the
    line holds keeps its receipt, whatever the entry names now (respelling a citation, naming another place, dropping it and naming it
    again change nothing), and one the line does not hold stays unrecorded. Only `ogy stamp --confirm` (`ogy.confirm`) replaces a
    receipt, and a write of the entry's own change with its witness (a new line, or `_paired`) takes the receipts it reads now. A
    capture is kept, and a citation without one (or one that names no commit) gets it now when its body is the stored one."""
    kept = {link: text for link, text in old.captured.items() if link in old.sourced}
    for link, text in new.captured.items():
        if old.sourced.get(link) == new.sourced.get(link) and (
            link not in kept or (not captured.parse(kept[link]).commit and captured.parse(text).commit)
        ):
            kept[link] = text
    return dict(old.sourced), kept


def _row(
    plan: Plan,
    address: str,
    old: built.Line | None,
    new: built.Line,
    names: list[str],
    *,
    places: Collection[str] = (),
) -> None:
    """One entry that needs a proof and whose proofs are all green, by its row of change-detection-design 3.4."""
    if old is None:
        plan.write[address] = new
    elif old.legacy:
        plan.legacy.append(address)
    elif built.owns(names):
        if _paired(old, new):
            plan.write[address] = new  # the entry and its witness moved together: `src` receipts that moved with it are written too
        else:
            plan.changed[address] = names
    elif any(name.startswith("input.") for name in names):
        plan.rechecks[address] = names
    else:
        # the set of proof ids or a test's receipt moved, or nothing: a green run. A `src` receipt that moved alone is not written.
        kept = _refreshed(old, new, places)
        if kept != old:
            plan.write[address] = kept


def _named(snapshot: Snapshot, address: Address) -> frozenset[str]:
    """The citations the entry's `src` names now."""
    return frozenset(link_values(snapshot.entries[address].fields.get(snapshot.ontology.roles.src)))


def _first_pass(
    snapshot: Snapshot,
    record: Mapping[str, built.Line],
    read: evidence.Read,
    report: junit.Report,
    commit: Commit | None,
) -> tuple[Plan, int]:
    plan, named = Plan(), 0
    problems: list[str] = []
    for address in sorted(snapshot.entries):
        items = snapshot.parts(address).proofs if snapshot.needs_proof(address) else ()
        if not items:
            continue
        text, old = str(address), record.get(str(address))
        outcome, reasonless, count = _proved(snapshot, read, report, items)
        named += count
        problems += reasonless
        if outcome is junit.Outcome.RED:
            plan.red = True
            plan.delete += [text] if old is not None else []
        elif outcome is not junit.Outcome.GREEN:
            plan.left.append(text)
        else:
            names = [] if old is None or old.legacy else built.moved(old, snapshot.parts(address))
            made = line_of(snapshot, read, address, commit=commit)
            _row(
                plan,
                text,
                old,
                made,
                names,
                places=_places(snapshot, address),
            )
    if problems:
        raise RefusalError(
            [f"{item} is skipped with no reason: give the skip a reason (nothing was written)" for item in sorted(set(problems))]
        )
    return plan, named


def _second_pass(
    plan: Plan,
    snapshot: Snapshot,
    record: Mapping[str, built.Line],
    read: evidence.Read,
    commit: Commit | None,
    *,
    red: bool,
) -> None:
    """The entries that moved only in what they read: written once their origins are not waiting (the rows of 3.3 and 3.4, `recheck`).
    A carried or reason entry has no test: it is rewritten in a run with no red proof, keeping how it came to be."""
    state = {**record, **plan.write}
    for address in plan.delete:
        state.pop(address, None)
    carried = {
        str(a): built.moved(record[str(a)], snapshot.parts(a))
        for a in sorted(snapshot.entries)
        if not red and snapshot.tracked(a) and not snapshot.needs_proof(a) and str(a) in record and not record[str(a)].legacy
    }
    for text, names in {**plan.rechecks, **{t: n for t, n in carried.items() if n and not built.owns(n)}}.items():
        address = snapshot.resolve(text)
        if address is None or (waits := waits_for(snapshot, state, address, names)):
            plan.waiting[text] = waits or ""
            continue
        old, new = record[text], line_of(snapshot, read, address, commit=commit)
        kept = _refreshed(
            old,
            new,
            _places(snapshot, address),
            how=old.how if text in carried else None,
        )
        plan.write[text] = kept


def _captures(old: built.Line, made: built.Line, read: evidence.Read) -> tuple[dict[str, str], list[str]]:
    """The captures of a line with those it lacks added, those that name no commit given one once HEAD holds the stored body, and
    those whose commit does not hold the stored body repaired (the capture of the body read now when that is the stored one, else the
    context alone); the lines that say each repair. A capture is never written for a body that is not the stored one."""
    kept, said = dict(old.captured), list[str]()
    for link, hash_ in old.sourced.items():
        fresh = made.captured.get(link) if made.sourced.get(link) == hash_ else None
        have = captured.parse(kept[link]) if link in kept else None
        if have is None:
            kept |= {link: fresh} if fresh else {}
        elif not captured.holds_body(have, link, hash_, read):
            kept[link] = fresh or captured.Capture(have.context).text
            said.append(f"{link}: its commit {have.commit} does not hold the body it was stored with")
        elif not have.commit and fresh and captured.parse(fresh).commit:
            kept[link] = fresh
            said.append(f"{link}: it names commit {captured.parse(fresh).commit} now that HEAD holds its code")
    return kept, said


def _third_pass(plan: Plan, snapshot: Snapshot, record: Mapping[str, built.Line], read: evidence.Read, commit: Commit) -> None:
    """A line of an entry nothing else rewrites gets the captures it lacks (the lines written before a citation kept a context hash
    and a commit), a commit once HEAD holds its body, and a repair of a commit that does not hold it: only `captured` of the line
    changes. No receipt is written here, so no `code changed` is cleared and nothing is adopted for a proof that did not run."""
    texts: dict[tuple[str, str | None], str | None] = {}

    def cached(path: str, rev: str | None = None) -> str | None:
        if (path, rev) not in texts:
            texts[path, rev] = read(path, rev)
        return texts[path, rev]

    for address in sorted(snapshot.entries):
        text, old = str(address), plan.write.get(str(address)) or record.get(str(address))
        if old is None or old.legacy or text in plan.delete or not snapshot.tracked(address):
            continue
        kept, said = _captures(old, line_of(snapshot, cached, address, commit=commit), cached)
        if kept != dict(old.captured):
            plan.write[text] = dataclasses.replace(old, captured=kept)
            plan.repaired += [f"{text}: {line}" for line in said]


def judge(
    snapshot: Snapshot,
    record: Mapping[str, built.Line],
    read: evidence.Read,
    report: junit.Report,
    commit: Commit | None = None,
) -> Plan:
    """What a report does to the built record. Raises RefusalError for a report that names no test any proof item names, or a skip
    with no reason. `commit`: where a capture's commit comes from; none, and no capture is written."""
    plan, named = _first_pass(snapshot, record, read, report, commit)
    if named == 0:
        tests = sorted({item for a in snapshot.entries if snapshot.needs_proof(a) for item in snapshot.parts(a).proofs})[:3]
        found = f"{len(report)} cases; a proof is `<path>::<name>`, e.g. {', '.join(tests)}"
        raise RefusalError([f"the report names no test that a proof item names ({found})"])
    _second_pass(plan, snapshot, record, read, commit, red=plan.red)
    if commit is not None:
        _third_pass(plan, snapshot, record, read, commit)
    return plan


@dataclass(frozen=True)
class Stamped:
    written: tuple[str, ...]
    deleted: tuple[str, ...]
    changed: Mapping[str, str]  # an entry whose own fields moved with no witness: its build hash, for `--seen`
    waiting: Mapping[str, str]
    left: tuple[str, ...]
    legacy: tuple[str, ...]
    repointed: tuple[str, ...] = ()  # each citation that moved with its body and was re-pointed, as the line that says it
    repaired: tuple[str, ...] = ()  # each capture whose commit did not hold its body

    @property
    def verdict(self) -> Verdict:
        return Verdict.FINDINGS if self.deleted else Verdict.OK

    def lines(self) -> list[str]:
        out = [*self.repointed, f"wrote {len(self.written)} built line(s), deleted {len(self.deleted)} of entries whose proof failed"]
        out += [f"wrote: {address}" for address in self.written]
        out += [f"red: {address} lost its line" for address in self.deleted]
        out += [
            f"changed, no test moved with it: {a} (needs a statement: `ogy stamp {a} --seen {h} --nothing ...`)"
            for a, h in self.changed.items()
        ]
        out += [f"recheck waits for {origin or 'its origin'}: {address}" for address, origin in self.waiting.items()]
        out += [f"left as it was (a proof skipped, not in the report or not found): {address}" for address in self.left]
        out += [f"old format, run `ogy migrate` first: {address}" for address in self.legacy]
        out += [f"capture repaired: {line}" for line in self.repaired]
        return out


def stamp_passed(target: Target, report_text: str) -> Stamped:
    """Read the report, judge every entry that needs a proof against the knowledge base as it is now, and write what the rows clear.
    One hold of the write lock covers the whole run: the citations that moved with the same body are re-pointed first (`ogy.movedwork`),
    each said in the result (this is the write that applies them: `ogy work` and the hooks only say them), then the lines are written;
    a write that fails puts every file back, so a re-point is never left without its lines. A report that is refused writes nothing."""
    report = junit.parse(report_text)
    commit, before = captured.head_of(target.repo), files(target)
    with locked(target, "stamp"):
        try:
            source, snapshot = target.read()
            record, _ = built.read_source(source)
            plan = judge(snapshot, record, source.repo_file, report, commit)
            said = movedwork.repoint_all(target, (source, snapshot))
            if said:
                source, snapshot = target.read()
                record, _ = built.read_source(source)
                plan = judge(snapshot, record, source.repo_file, report, commit)
            root, found = target.repo / target.kb, {str(address): address for address in snapshot.entries}
            for text, line in plan.write.items():
                built.stamp(root, snapshot.entries[found[text]].path, text, line)
            for text in plan.delete:
                built.unstamp(root, snapshot.entries[found[text]].path, text)
        except Exception:
            restore(target, before)
            raise
    hashes = {text: snapshot.build_hash(found[text]) for text in plan.changed}
    return Stamped(
        tuple(plan.write), tuple(plan.delete), hashes, plan.waiting, tuple(plan.left), tuple(plan.legacy), tuple(said), tuple(plan.repaired)
    )
