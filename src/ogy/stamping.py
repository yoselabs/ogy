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

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from ogy import built, evidence, junit, proofreceipt
from ogy.model import link_values
from ogy.verdict import RefusalError, Verdict
from ogy.writes import locked

if TYPE_CHECKING:
    from collections.abc import Mapping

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


def line_of(snapshot: Snapshot, read: evidence.Read, address: Address, how: str = built.RUN) -> built.Line:
    """The built line of an entry as it is now: its parts, a receipt for each proof item and each `src` item `read` can find."""
    schemes, entry = snapshot.ontology.declared.evidence, snapshot.entries[address]
    parts = snapshot.parts(address)
    receipts = {link: evidence.receipt(link, read, schemes) for link in link_values(entry.fields.get(snapshot.ontology.roles.src))}
    proofs = {item: proofreceipt.receipt(item, read, schemes) for item in parts.proofs}
    return built.Line(parts.own, parts.inputs, proofs, {link: hash_ for link, hash_ in receipts.items() if hash_ is not None}, how)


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


def _paired(old: built.Line, new: built.Line) -> bool:
    """The entry's own witness moved with it: a proof receipt differs under the same id, or a proof item was added and none dropped."""
    moved = any(old.proofs[item] != new.proofs[item] for item in old.proofs.keys() & new.proofs.keys())
    return moved or (bool(new.proofs.keys() - old.proofs.keys()) and not old.proofs.keys() - new.proofs.keys())


def _refreshed(old: built.Line, new: built.Line, *, how: str | None = None) -> built.Line:
    """The line after a run that only refreshes it: what moved is `new`'s, the `src` receipts are the old ones (a receipt that moved
    alone is never written), and a statement stays the basis of the line until the entry and its witness move together."""
    if old.how == built.STATED:
        return built.Line(new.own, new.inputs, new.proofs, old.sourced, built.STATED, old.stated)
    return built.Line(new.own, new.inputs, new.proofs, old.sourced, how or built.RUN)


def _row(plan: Plan, address: str, old: built.Line | None, new: built.Line, names: list[str]) -> None:
    """One entry that needs a proof and whose proofs are all green, by its row of change-detection-design 3.4."""
    if old is None:
        plan.write[address] = new
    elif old.legacy:
        plan.legacy.append(address)
    elif any(name.startswith("own.") for name in names):
        if _paired(old, new):
            plan.write[address] = new  # the entry and its witness moved together: `src` receipts that moved with it are written too
        else:
            plan.changed[address] = names
    elif any(name.startswith("input.") for name in names):
        plan.rechecks[address] = names
    else:
        # the set of proof ids or a test's receipt moved, or nothing: a green run. A `src` receipt that moved alone is not written.
        kept = _refreshed(old, new)
        if kept != old:
            plan.write[address] = kept


def _first_pass(snapshot: Snapshot, record: Mapping[str, built.Line], read: evidence.Read, report: junit.Report) -> tuple[Plan, int]:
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
            _row(plan, text, old, line_of(snapshot, read, address), names)
    if problems:
        raise RefusalError(
            [f"{item} is skipped with no reason: give the skip a reason (nothing was written)" for item in sorted(set(problems))]
        )
    return plan, named


def _origin_waits(snapshot: Snapshot, state: Mapping[str, built.Line], names: list[str], seen: set[str] | None = None) -> str | None:
    """The first entry this one reads, through a key that moved, that is itself `changed` and cleared by nothing so far, or that reads
    one that is, however far back: a recheck waits for its origin (the key names it last: `<path> <address>`). An origin with no line
    holds nobody back. The answer names the entry that is waited on at the end of the chain."""
    seen = set() if seen is None else seen
    for name in names:
        origin = snapshot.resolve(name.rsplit(" ", 1)[-1]) if name.startswith("input.") else None
        line = state.get(str(origin)) if origin is not None else None
        if origin is None or line is None or line.legacy or str(origin) in seen:
            continue
        seen.add(str(origin))
        moved = built.moved(line, snapshot.parts(origin))
        if any(n.startswith("own.") for n in moved):
            return str(origin)
        if deeper := _origin_waits(snapshot, state, moved, seen):
            return deeper
    return None


def _second_pass(plan: Plan, snapshot: Snapshot, record: Mapping[str, built.Line], read: evidence.Read, *, red: bool) -> None:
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
    for text, names in {**plan.rechecks, **{t: n for t, n in carried.items() if n and not any(x.startswith("own.") for x in n)}}.items():
        address = snapshot.resolve(text)
        if address is None or (waits := _origin_waits(snapshot, state, names)):
            plan.waiting[text] = waits or ""
            continue
        old, new = record[text], line_of(snapshot, read, address)
        plan.write[text] = _refreshed(old, new, how=old.how if text in carried else None)


def judge(snapshot: Snapshot, record: Mapping[str, built.Line], read: evidence.Read, report: junit.Report) -> Plan:
    """What a report does to the built record. Raises RefusalError for a report that names no test any proof item names, or a skip
    with no reason."""
    plan, named = _first_pass(snapshot, record, read, report)
    if named == 0:
        tests = sorted({item for a in snapshot.entries if snapshot.needs_proof(a) for item in snapshot.parts(a).proofs})[:3]
        found = f"{len(report)} cases; a proof is `<path>::<name>`, e.g. {', '.join(tests)}"
        raise RefusalError([f"the report names no test that a proof item names ({found})"])
    _second_pass(plan, snapshot, record, read, red=plan.red)
    return plan


@dataclass(frozen=True)
class Stamped:
    written: tuple[str, ...]
    deleted: tuple[str, ...]
    changed: Mapping[str, str]  # an entry whose own fields moved with no witness: its build hash, for `--seen`
    waiting: Mapping[str, str]
    left: tuple[str, ...]
    legacy: tuple[str, ...]

    @property
    def verdict(self) -> Verdict:
        return Verdict.FINDINGS if self.deleted else Verdict.OK

    def lines(self) -> list[str]:
        out = [f"wrote {len(self.written)} built line(s), deleted {len(self.deleted)} of entries whose proof failed"]
        out += [f"wrote: {address}" for address in self.written]
        out += [f"red: {address} lost its line" for address in self.deleted]
        out += [
            f"changed, no test moved with it: {a} (needs a statement: `ogy stamp {a} --seen {h} --nothing ...`)"
            for a, h in self.changed.items()
        ]
        out += [f"recheck waits for {origin or 'its origin'}: {address}" for address, origin in self.waiting.items()]
        out += [f"left as it was (a proof skipped, not in the report or not found): {address}" for address in self.left]
        out += [f"old format, run `ogy migrate` first: {address}" for address in self.legacy]
        return out


def stamp_passed(target: Target, report_text: str) -> Stamped:
    """Read the report, judge every entry that needs a proof against the knowledge base as it is now, and write what the rows clear,
    under the write lock. Nothing is written when the report is refused."""
    report = junit.parse(report_text)
    source, snapshot = target.read()
    record, _ = built.read_source(source)
    plan = judge(snapshot, record, source.repo_file, report)
    root, found = target.repo / target.kb, {str(address): address for address in snapshot.entries}
    with locked(target, "stamp"):
        for text, line in plan.write.items():
            built.stamp(root, snapshot.entries[found[text]].path, text, line)
        for text in plan.delete:
            built.unstamp(root, snapshot.entries[found[text]].path, text)
    hashes = {text: snapshot.build_hash(found[text]) for text in plan.changed}
    return Stamped(tuple(plan.write), tuple(plan.delete), hashes, plan.waiting, tuple(plan.left), tuple(plan.legacy))
