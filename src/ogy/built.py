"""The built record: what each entry was when its proof last passed (loader-changes section 5).

One file per source file, `<kb>/built/<source path>` (`built/library/values.yml` for `library/values.yml`), a YAML mapping
with one flow-style line per address, sorted by address. Only this module writes it. Everything here takes plain data
(addresses, hash strings, dicts and the knowledge base root); finding an address's source file is the caller's.

A line holds one hash per field of the entry (`own`), one per input that reads something (`inputs`), one receipt per proof item
(`proofs`), the receipts of its `src` (`sourced`) and how it came to be (`how`): so a change names the field or the input that moved
(the format of change-detection-design 3.2; what clears a change is not in this module). A line may hold `captured` beside
`sourced`: for each code citation the hash of its context and the commit it was captured at (`ogy.captured`), what finds the place
again when it moves (decision software/checks/decision/moved-citation-found, answered repoint-exact); a line without it still reads.
`covers` is gone: every run wrote it empty. A line of the old format (`own` one hash, `covers`) still reads, as `needs-migration`."""

import dataclasses
from typing import TYPE_CHECKING
lazy from pathlib import Path

import any_yaml
from atomic_io import atomic_write_text
from content_digest import digest

from ogy.model import Finding, Problem
lazy from ogy.source import Source

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

BUILT = "built"
# how a line came to be: a green run, written without one, carried from the old format, or a statement (`ogy stamp --seen`)
RUN, BASELINE, MIGRATED, STATED = "run", "baseline", "migrated", "stated"
# a tombstone: what a red run leaves of a line. No reader sees it (the entry is unbuilt); it keeps the receipts of the code the entry
# cited, so the next green run copies them forward and a `code changed` is never cleared by a failing test in between.
RED = "red"
HOWS = (RUN, BASELINE, MIGRATED, STATED, RED)
STATEMENT_KEYS = ("flag", "said", "where", "at")  # a statement: `did` or `nothing`, a paraphrase, who said it, when (and `via`, optional)
_KEYS = {"own", "inputs", "proofs", "sourced", "how"}
_OLD = {"own", "covers", "sourced"}  # the keys of a line of the old format: `own` is one hash of everything
_DROPPED = {"deps"}  # keys an old line may still hold: the file is `needs-migration` until `ogy migrate` writes it without them
_OPTIONAL = {"stated", "captured", "confirmed"}  # keys a line may or may not hold
_KNOWN = _KEYS | _OLD | _DROPPED | _OPTIONAL

__all__ = [
    "BASELINE",
    "BUILT",
    "HOWS",
    "MIGRATED",
    "RED",
    "RUN",
    "STATED",
    "STATEMENT_KEYS",
    "BuiltError",
    "Line",
    "Parts",
    "entomb",
    "moved",
    "owns",
    "read",
    "read_all",
    "read_source",
    "removal_work",
    "sourced_changes",
    "stamp",
    "tombstones",
    "unstamp",
    "work_left",
    "write",
]


class BuiltError(ValueError):
    """A built file whose shape is wrong or that writes an address twice (B5), or whose line holds a key of its own (S4)."""

    def __init__(self, message: str, problem: Problem = Problem.BAD_BUILT) -> None:
        super().__init__(message)
        self.problem = problem


@dataclasses.dataclass(frozen=True)
class Parts:
    """What an entry is built from, as a snapshot reads it now: one hash per field set (`own`), one per input that reads something
    (`inputs`), and its proof items. `proved`: the kind puts the set of proof items into the build hash (`fingerprint: {proofs: true}`)."""

    own: Mapping[str, str]
    inputs: Mapping[str, str]
    proofs: tuple[str, ...] = ()
    proved: bool = False

    def digest(self) -> str:
        """One hash of all of it: the build hash. A line and the entry hash to the same text exactly when `moved` finds nothing."""
        return digest(
            {
                "own": dict(sorted(self.own.items())),
                "inputs": dict(sorted(self.inputs.items())),
                "proofs": sorted(self.proofs) if self.proved else [],
            },
            length=12,
        )


@dataclasses.dataclass(frozen=True)
class Line:
    own: Mapping[str, str] = dataclasses.field(default_factory=dict)
    inputs: Mapping[str, str] = dataclasses.field(default_factory=dict)
    proofs: Mapping[str, str] = dataclasses.field(default_factory=dict)  # proof item -> the receipt of its test or place
    sourced: Mapping[str, str] = dataclasses.field(default_factory=dict)
    how: str = RUN
    stated: Mapping[str, str] = dataclasses.field(default_factory=dict)  # the statement of a line `how: stated` (`STATEMENT_KEYS`, `via`)
    captured: Mapping[str, str] = dataclasses.field(default_factory=dict)  # code citation -> `<context hash>@<commit>` (`ogy.captured`)
    confirmed: Mapping[str, str] = dataclasses.field(
        default_factory=dict
    )  # code citation -> who confirmed its receipt (`ogy stamp --confirm`)
    old: str = dataclasses.field(default="", compare=False)  # a line of the old format: its one hash (`ogy migrate` rewrites it)
    kept_covers: tuple[str, ...] = dataclasses.field(default=(), compare=False)  # `covers` of an old line, written back as it was
    dropped: tuple[str, ...] = dataclasses.field(default=(), compare=False)  # old keys the line still holds (`ogy migrate`)

    @property
    def legacy(self) -> bool:
        return bool(self.old)

    def digest(self, *, proved: bool = False) -> str:
        """The build hash this line records: what `Parts.digest` of the entry says when nothing moved."""
        return self.old or Parts(self.own, self.inputs, tuple(self.proofs), proved).digest()


def path_of(kb: Path, source: str) -> Path:
    return kb / BUILT / source


def _strings(value: object, where: str) -> dict[str, str]:
    if not isinstance(value, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in value.items()):
        msg = f"{where}: expected a mapping of strings"
        raise BuiltError(msg)
    return dict(value)


def _old(address: str, raw: dict[str, object], where: str) -> Line:
    covers = raw["covers"]
    if not isinstance(raw["own"], str) or not isinstance(covers, list) or not all(isinstance(c, str) for c in covers):
        msg = f"{where}: {address} has a wrong own or covers"
        raise BuiltError(msg)
    dropped = tuple(sorted({"covers"} | (set(raw) & _DROPPED)))
    return Line(sourced=_strings(raw["sourced"], where), how=MIGRATED, old=raw["own"], kept_covers=tuple(covers), dropped=dropped)


def _line(address: str, raw: object, where: str) -> Line:
    if isinstance(raw, dict) and set(raw) - _KNOWN:
        msg = f"{where}: {address} has keys of its own: {sorted(set(raw) - _KNOWN)}"
        raise BuiltError(msg, Problem.STORED_STATE)
    if isinstance(raw, dict) and set(raw) - _DROPPED == _OLD:
        return _old(address, raw, where)
    if not isinstance(raw, dict) or not _KEYS <= (set(raw) - _DROPPED) <= _KEYS | _OPTIONAL:
        msg = f"{where}: {address} needs exactly {sorted(_KEYS)}, and `stated` when its how is {STATED}"
        raise BuiltError(msg)
    how = raw["how"]
    if how not in HOWS:
        msg = f"{where}: {address} has how {how!r}, one of {', '.join(HOWS)}"
        raise BuiltError(msg)
    stated: dict[str, str] = _strings(raw["stated"], where) if "stated" in raw else {}
    if (how == STATED) != bool(stated) or (stated and not set(STATEMENT_KEYS) <= set(stated)):
        msg = f"{where}: {address} holds a statement ({', '.join(STATEMENT_KEYS)}) exactly when its how is {STATED}"
        raise BuiltError(msg)
    line = Line(
        _strings(raw["own"], where),
        _strings(raw["inputs"], where),
        _strings(raw["proofs"], where),
        _strings(raw["sourced"], where),
        how,
        stated,
        _strings(raw["captured"], where) if "captured" in raw else {},
        _strings(raw["confirmed"], where) if "confirmed" in raw else {},
    )
    return dataclasses.replace(line, dropped=tuple(sorted(set(raw) & _DROPPED)))


def parse(text: str, where: str) -> dict[str, Line]:
    """The lines of one built file's text, tombstones left out. Raises BuiltError for a bad line or a repeated address."""
    return {address: line for address, line in _parse_all(text, where).items() if line.how != RED}


def _parse_all(text: str, where: str) -> dict[str, Line]:
    try:
        data = any_yaml.load(text)
    except any_yaml.YAMLError as error:  # a repeated key is a YAML error
        msg = f"{where}: {error}"
        raise BuiltError(msg) from error
    if data is None:
        return {}
    if not isinstance(data, dict):
        msg = f"{where}: expected a mapping of address to line"
        raise BuiltError(msg)
    return {str(address): _line(str(address), raw, where) for address, raw in data.items()}


def read(kb: Path, source: str) -> dict[str, Line]:
    """The lines of one built file; no file is no lines. Raises BuiltError for a bad line or a repeated address."""
    path = path_of(kb, source)
    return parse(path.read_text(encoding="utf-8"), f"{BUILT}/{source}") if path.is_file() else {}


def read_source(source: Source) -> tuple[dict[str, Line], list[Finding]]:
    """Every line of every built file of a commit or the worktree, and a finding for each file that does not read."""
    record: dict[str, Line] = {}
    found: list[Finding] = []
    prefix = BUILT + "/"
    paths = sorted(path for path in source.listing() if path.startswith(prefix) and path.endswith(".yml"))
    for path, text in source.read(paths).items():
        try:
            lines = parse(text, path)
        except BuiltError as error:
            found.append(Finding(error.problem, path, str(error)))
            continue
        found += [Finding(Problem.BAD_BUILT, path, f"{address} is written twice") for address in lines if address in record]
        if old := sorted({key for line in lines.values() for key in line.dropped}):
            found.append(
                Finding(
                    Problem.NEEDS_MIGRATION, path, f"its lines hold {', '.join(old)}, which built lines no longer have: run `ogy migrate`"
                )
            )
        record.update(lines)
    return record, found


def read_all(kb: Path) -> dict[str, Line]:
    """Every line of every built file, by address; an address in two files is an error."""
    record: dict[str, Line] = {}
    root = kb / BUILT
    for file in sorted(root.rglob("*")) if root.is_dir() else ():
        if not file.is_file():
            continue
        for address, line in read(kb, file.relative_to(root).as_posix()).items():
            if address in record:
                msg = f"{BUILT}: {address} is written twice"
                raise BuiltError(msg)
            record[address] = line
    return record


def _tombs(path: Path) -> dict[str, Line]:
    """The tombstones a built file holds now (none for a file that is not there or does not read: a write then replaces it)."""
    if not path.is_file():
        return {}
    try:
        return {a: line for a, line in _parse_all(path.read_text(encoding="utf-8"), str(path)).items() if line.how == RED}
    except BuiltError:
        return {}


def read_tombstones(kb: Path, source: str) -> dict[str, Line]:
    """The tombstones of one built file (the writers' view beside `read`, which hides them): none for a file that is not there."""
    return _tombs(path_of(kb, source))


def tombstones(source: Source) -> dict[str, tuple[str, Line]]:
    """Every tombstone of every built file of a commit or the worktree: address -> (the source file it is under, the line)."""
    found: dict[str, tuple[str, Line]] = {}
    prefix = BUILT + "/"
    paths = sorted(path for path in source.listing() if path.startswith(prefix) and path.endswith(".yml"))
    for path, text in source.read(paths).items():
        try:
            lines = _parse_all(text, path)
        except BuiltError:
            continue
        found |= {address: (path.removeprefix(prefix), line) for address, line in lines.items() if line.how == RED}
    return found


def _record(line: Line) -> dict[str, object]:
    sourced = dict(sorted(line.sourced.items()))
    if line.legacy:  # an old line written back as it was, until `ogy migrate` rewrites the file
        return {"own": line.old, "covers": list(line.kept_covers), "sourced": sourced}
    record: dict[str, object] = {
        "own": dict(sorted(line.own.items())),
        "inputs": dict(sorted(line.inputs.items())),
        "proofs": dict(sorted(line.proofs.items())),
        "sourced": sourced,
        "how": line.how,
    }
    record = {**record, "captured": dict(sorted(line.captured.items()))} if line.captured else record
    record = {**record, "confirmed": dict(sorted(line.confirmed.items()))} if line.confirmed else record
    return {**record, "stated": dict(sorted(line.stated.items()))} if line.stated else record


def write(kb: Path, source: str, lines: Mapping[str, Line], *, red: Mapping[str, Line] | None = None, forget: Iterable[str] = ()) -> None:
    """Write the lines of one built file (none: delete it). The tombstones the file holds stay (`red` adds some, `forget` drops
    some): a writer of lines never loses the receipts a red run kept."""
    path = path_of(kb, source)
    gone = set(forget)
    kept = {a: line for a, line in _tombs(path).items() if a not in lines and a not in gone} | dict(red or {})
    merged = {**lines, **kept}
    if not merged:
        path.unlink(missing_ok=True)
        return
    atomic_write_text(path, any_yaml.flow_lines({a: _record(merged[a]) for a in merged}))


def stamp(kb: Path, source: str, address: str, line: Line) -> None:
    """The proof of `address` passed: write its line into the built file of its source file."""
    lines = read(kb, source)
    lines[address] = line
    write(kb, source, lines)


def unstamp(kb: Path, source: str, address: str) -> None:
    """The removal of `address` was delivered: delete its line (and the file when it was the last one)."""
    lines = read(kb, source)
    had = lines.pop(address, None) is not None
    if had or address in _tombs(path_of(kb, source)):
        write(kb, source, lines, forget=(address,))


def entomb(kb: Path, source: str, address: str, line: Line) -> None:
    """The proof of `address` failed: its line becomes a tombstone (no proofs, no statement) that keeps the receipts of its code."""
    lines = read(kb, source)
    lines.pop(address, None)
    dead = dataclasses.replace(line, proofs={}, stated={}, how=RED)
    write(kb, source, lines, red={address: dead})


def moved(line: Line, now: Parts) -> list[str]:
    """What moved between a line and the entry now, each by name: `own.<field>` (a field set, changed or gone), `input.<key>`
    (an input that reads something, changed, new or gone) and `proofs` (the set of proof items, for a kind that hashes it). A line of
    the old format holds one hash: it names `everything` when that differs."""
    if line.legacy:
        return [] if line.old == now.digest() else ["everything"]
    found = [f"own.{name}" for name in sorted(line.own.keys() | now.own.keys()) if line.own.get(name) != now.own.get(name)]
    found += [f"input.{key}" for key in sorted(line.inputs.keys() | now.inputs.keys()) if line.inputs.get(key) != now.inputs.get(key)]
    return found + (["proofs"] if now.proved and set(line.proofs) != set(now.proofs) else [])


def owns(names: Iterable[str]) -> bool:
    """Whether what moved (`moved`) is the entry's own: a field set, changed or gone, or a line of the old format. Then it is a change
    (a hand item); when only an input or the set of proofs moved it is a recheck (a green run clears it)."""
    return any(name.startswith("own.") or name == "everything" for name in names)


def work_left(record: Mapping[str, Line], current: Mapping[str, Parts]) -> dict[str, str]:
    """B1. `current` maps each tracked address to what it is built from now (its meaning, inputs and proofs).
    Returns {address: "unbuilt" | "changed" | "recheck"} for the entries that are work: no line; a field of its own moved; only an
    input or the set of proofs moved."""
    work: dict[str, str] = {}
    for address, now in sorted(current.items()):
        line = record.get(address)
        if line is None:
            work[address] = "unbuilt"
        elif names := moved(line, now):
            work[address] = "changed" if owns(names) else "recheck"
    return work


def removal_work(record: Mapping[str, Line], entries: Iterable[str]) -> list[str]:
    """B2. Addresses with a line and no entry (`entries`: every address of the snapshot); unstamp deletes the line."""
    alive = set(entries)
    return sorted(address for address in record if address not in alive)


def sourced_changes(record: Mapping[str, Line], now: Mapping[str, Mapping[str, str]]) -> dict[str, list[str]]:
    """B3. `now` maps an address to {link: hash now}. Returns {address: [link, ...]} for the stamped links whose hash
    differs; a link starting `doc:` is a document change, any other a code change (the caller labels the text)."""
    changed: dict[str, list[str]] = {}
    for address, line in sorted(record.items()):
        links = [link for link, hash_ in line.sourced.items() if address in now and now[address].get(link) != hash_]
        if links:
            changed[address] = sorted(links)
    return changed
