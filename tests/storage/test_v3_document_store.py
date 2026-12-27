"""The files of a base read through the document store (bead ogy-a8g9t.1): with the cache off, on, hurt or shared, the same base."""

import asyncio
import json
import random
import sqlite3
from multiprocessing import get_context
from pathlib import Path
from shutil import copytree, rmtree

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError
from sqlite_sidecar import integrity_ok
from tests.conftest import commit, init_repo
from tests.v3_records import write_answer

from ogy.adapters.cli import run
from ogy.adapters.mcp_server import build_v3
from ogy.check.checks import check
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Value, record_data
from ogy.entries.rules import Rule
from ogy.storage import sqlite_memo
from ogy.storage.document_store import DocumentStore, NoMemo
from ogy.storage.snapshot import load
from ogy.storage.sources import WorktreeSource
from ogy.storage.storage import read_baseline
from ogy.storage.yaml_format import YAML
from ogy.write.writer import save_batch

POND = Path(__file__).parents[2] / "tests/fixtures/v3/pet-shop/entries"
POLICY = "decision/hold-policy"
CACHE_FILE = "documents-v1.sqlite"


def pond(tmp_path: Path) -> Path:
    return copytree(POND, tmp_path / "shop" / "entries")


def state(snapshot):
    """Everything a load makes of the files."""
    return (
        {address: record_data(entry) for address, entry in snapshot.entries.items()},
        sorted((error.subject, error.text, error.field_path) for error in snapshot.errors),
        snapshot.history.data(),
        snapshot.forks,
        snapshot.unmerged,
        snapshot.reserved_ids,
        snapshot.reserved_parts,
        snapshot.context,
    )


def loaded(monkeypatch, mode: str, home: Path, root: Path, **where):
    monkeypatch.setenv("OGY_CACHE", mode)
    monkeypatch.setenv("OGY_CACHE_HOME", str(home))
    return state(load(root, **where))


def change(root: Path, address: str, operation: str, fields) -> bool:
    baseline = read_baseline(root)
    member: dict[str, Value] = {"address": address, operation: fields}
    old = baseline.snapshot.entries.get(address)
    inspection: Value = (
        {"targets": [{"address": address, "seen": fingerprint(record_data(old))}]} if old is not None else {"absent": [address]}
    )
    try:
        return save_batch(root, baseline, {"members": [member], "inspection": inspection}).can_save
    except ValueError:  # the step before left the base in a state ogy writes nothing to
        return False


def contents(root: Path) -> dict[Path, bytes]:
    return {path: path.read_bytes() for path in root.rglob("*.yml")}


def restore(root: Path, files: dict[Path, bytes]) -> None:
    for path in set(contents(root)) - set(files):
        path.unlink()
    for path, data in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


class History:
    """A seeded sequence of the things that happen to a base; `step` does one and names it."""

    def __init__(self, root: Path, seed: int, monkeypatch):
        self.root, self.monkeypatch = root, monkeypatch
        self.random = random.Random(seed)  # noqa: S311 - reproducible test data
        self.earlier = [contents(root)]
        self.count = 0
        self.saved: set[str] = set()

    def write(self, address: str, operation: str, fields) -> None:
        if change(self.root, address, operation, fields):
            self.saved.add(operation)

    def step(self, kind: str) -> None:
        self.count += 1
        getattr(self, kind)()
        self.earlier.append(contents(self.root))

    def term(self) -> str | None:
        """A term made here, when the base still reads and holds one."""
        found = sorted(load(self.root).entries.keys() & {f"term/{path.stem}" for path in self.root.glob("term/made-*.yml")})
        return self.random.choice(found) if found else None

    def create(self):
        self.write(f"term/made-{self.count}", "create", {"area": "shop", "says": f"Meaning {self.count}.", "avoid": ["x"]})

    def patch(self):
        if term := self.term():
            self.write(term, "patch", {"says": f"Changed at {self.count}."})
        else:
            self.create()

    def withdraw(self):
        if term := self.term():
            self.write(term, "withdraw", {"reason": "Made for a test."})
        else:
            self.create()

    def answer(self):
        if not load(self.root).errors:
            write_answer(self.root, POLICY, self.random.choice(["short", "long"]), identity=f"answered-{self.count}")

    def hand_edit(self):
        path = self.root / "pain/abandoned-reservations.yml"
        path.write_text(path.read_text() + f"# note {self.count}\n" if self.count % 2 else path.read_text().replace("\n", " \n", 1))

    def broken(self):
        (self.root / "term/broken.yml").write_text(f"says: [{self.count}\n")

    def not_plain(self):
        (self.root / "term/dated.yml").write_text("id: dated\nkind: term\nsays: 2026-12-27\n")

    def markers(self):
        path = self.root / "parameter/hold.yml"
        path.write_text(f"<<<<<<< ours\n{path.read_text()}=======\nid: hold\n>>>>>>> theirs\n")

    def delete(self):
        (self.root / "actor/clerk.yml").unlink(missing_ok=True)

    def back(self):
        restore(self.root, self.random.choice(self.earlier))

    def stamp(self):
        self.monkeypatch.setitem(YAML.__dict__, "stamp", f"test-{self.count}")


KINDS_OF_STEP = ("create", "patch", "withdraw", "answer", "hand_edit", "broken", "not_plain", "markers", "delete", "back", "stamp")


@pytest.mark.parametrize("seed", [1, 2])
def test_cached_and_uncached_loads_agree_after_every_step(seed, tmp_path, monkeypatch):
    """Given a random history, after every step no cache, a new one and one kept throughout and shared by two folders load the same."""
    root, kept = pond(tmp_path), tmp_path / "kept"
    history = History(root, seed, monkeypatch)
    damage = [*KINDS_OF_STEP, *history.random.choices(KINDS_OF_STEP, k=2)]
    history.random.shuffle(damage)
    # ogy's own writes come first, while the base still reads.
    steps = ["create", "patch", "create", "withdraw", "answer", *damage]
    previous = contents(root)
    other = copytree(root, tmp_path / "other" / "entries")
    for number, kind in enumerate(steps):
        monkeypatch.setenv("OGY_CACHE", "off")
        history.step(kind)
        fresh = tmp_path / f"fresh-{number}"
        expected = loaded(monkeypatch, "off", kept, root)
        assert loaded(monkeypatch, "on", fresh, root) == expected, (kind, "first load of a new cache")
        assert loaded(monkeypatch, "verify", fresh, root) == expected, (kind, "recalled from the new cache")
        assert loaded(monkeypatch, "on", kept, root) == expected, (kind, "kept cache")
        restore(other, {other / path.relative_to(root): data for path, data in previous.items()})
        assert loaded(monkeypatch, "on", kept, other) == loaded(monkeypatch, "off", kept, other), (kind, "second folder")
        previous = contents(root)
        rmtree(fresh)
    assert history.saved == {"create", "patch", "withdraw"}


def test_every_commit_reads_the_same_with_and_without_the_cache(tmp_path, monkeypatch):
    """Given the steps committed one by one, `--rev` of each commit loads the same with the cache off, filling and filled."""
    init_repo(tmp_path)
    root, cache = copytree(POND, tmp_path / "entries"), tmp_path.parent / f"{tmp_path.name}-cache"
    history = History(root, 3, monkeypatch)
    commits = [commit(tmp_path, "start")]
    for kind in ("create", "answer", "patch", "broken", "back", "withdraw"):
        history.step(kind)
        commits.append(commit(tmp_path, f"{kind} {history.count}"))
    for revision in commits:
        where = {"revision": revision, "repository": tmp_path}
        expected = loaded(monkeypatch, "off", cache, root, **where)
        for mode in ("on", "verify"):
            assert loaded(monkeypatch, mode, cache, root, **where) == expected, (revision, mode)
    rmtree(cache)


def test_the_store_reads_now_or_at_a_commit_and_says_what_it_read(tmp_path):
    init_repo(tmp_path)
    root = copytree(POND, tmp_path / "shop" / "entries")
    first = commit(tmp_path, "start")
    store = DocumentStore(WorktreeSource(root, tmp_path), YAML, NoMemo())
    then = store.read(first)
    assert store.read() == then
    assert "entries/parameter/hold.yml" in then.documents
    (root / "parameter/hold.yml").write_text("id: hold\n")
    assert store.read().id != then.id
    assert store.read(first).id == then.id
    with pytest.raises(ValueError, match="has no old state nowhere"):
        store.read("nowhere")


def shown(monkeypatch, capsys, root: Path, mode: str = "on") -> tuple[int, str, str]:
    monkeypatch.setenv("OGY_CACHE", mode)
    capsys.readouterr()
    code = run(["show", POLICY, str(root)])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


@pytest.fixture
def cached(tmp_path, monkeypatch, capsys):
    """A base, its own cache filled by one run, and what a run without any cache prints."""
    root, home = pond(tmp_path), tmp_path / "cache"
    monkeypatch.setenv("OGY_CACHE_HOME", str(home))
    plain = shown(monkeypatch, capsys, root, "off")
    assert not home.exists()
    assert shown(monkeypatch, capsys, root) == plain
    return root, home / CACHE_FILE, plain


def one_line(monkeypatch, capsys, root, plain, *words: str) -> None:
    code, out, err = shown(monkeypatch, capsys, root)
    assert (code, out) == plain[:2]
    assert err.startswith("ogy cache: "), err
    assert err.count("\n") == 1, err
    for word in words:
        assert word in err


def test_the_cache_is_private(cached):
    _, path, _ = cached
    assert path.parent.stat().st_mode & 0o777 == 0o700
    assert {file.stat().st_mode & 0o777 for file in path.parent.iterdir()} == {0o600}


def test_a_garbage_file_is_rebuilt_and_said_once(cached, monkeypatch, capsys):
    root, path, plain = cached
    path.write_bytes(b"not a database, " * 200)
    one_line(monkeypatch, capsys, root, plain, "damaged")
    assert integrity_ok(path)
    assert shown(monkeypatch, capsys, root) == plain


def test_a_truncated_file_changes_no_output(cached, monkeypatch, capsys):
    root, path, plain = cached
    path.write_bytes(path.read_bytes()[: path.stat().st_size // 2])
    code, out, err = shown(monkeypatch, capsys, root)
    assert (code, out) == plain[:2]
    assert err.count("\n") <= 1
    assert shown(monkeypatch, capsys, root) == plain


def test_a_row_that_fails_its_checksum_is_decoded_again(cached, monkeypatch, capsys):
    root, path, plain = cached
    with sqlite3.connect(path) as connection:
        connection.execute("UPDATE documents SET value = CAST(replace(CAST(value AS TEXT), 'hold', 'HELD') AS BLOB)")
    connection.close()
    assert shown(monkeypatch, capsys, root) == plain
    assert shown(monkeypatch, capsys, root, "verify") == plain


def test_verify_fails_on_a_remembered_value_that_differs(cached, monkeypatch, capsys):
    root, path, _ = cached
    with sqlite3.connect(path) as connection:
        rows = connection.execute("SELECT key, value FROM documents").fetchall()
        for key, value in rows:
            wrong = value.replace(b"calendar days", b"working days")
            connection.execute("UPDATE documents SET value = ?, checksum = ? WHERE key = ?", (wrong, sqlite_memo.checksum(key, wrong), key))
    connection.close()
    code, out, err = shown(monkeypatch, capsys, root, "verify")
    assert (code, out) == (3, "")
    assert f"{path} holds another decoding of entries/" in err, err
    assert "Traceback" not in err

    async def answered() -> str:
        async with Client(build_v3()) as client:
            with pytest.raises(ToolError) as refused:
                await client.call_tool("show", {"address": POLICY, "directory": str(root)})
            return str(refused.value)

    told = asyncio.run(answered())
    assert f"{path} holds another decoding of entries/" in told, told


@pytest.mark.parametrize("filled", [False, True])
def test_a_read_only_folder_is_said(filled, cached, monkeypatch, capsys):
    root, path, plain = cached
    if not filled:
        rmtree(path.parent)
        path.parent.mkdir(mode=0o700)
    path.parent.chmod(0o500)
    try:
        one_line(monkeypatch, capsys, root, plain, "read-only")
    finally:
        path.parent.chmod(0o700)


def test_a_write_kept_out_by_a_lock_is_skipped_without_a_line(cached, monkeypatch, capsys):
    root, path, _ = cached
    holder = sqlite3.connect(path, isolation_level=None)
    holder.execute("BEGIN IMMEDIATE")
    held = holder.execute("SELECT count(*) FROM documents").fetchone()
    decision = root / f"{POLICY}.yml"
    decision.write_text(decision.read_text() + "# changed, so there is something to store\n")
    try:
        code, _, err = shown(monkeypatch, capsys, root)
        assert (code, err) == (0, "")
        assert holder.execute("SELECT count(*) FROM documents").fetchone() == held
    finally:
        holder.close()


def test_a_read_kept_out_by_a_lock_is_said(cached, monkeypatch, capsys):
    root, path, plain = cached
    holder = sqlite3.connect(path, isolation_level=None)
    holder.execute("PRAGMA locking_mode=EXCLUSIVE")
    holder.execute("UPDATE documents SET used = used")
    try:
        one_line(monkeypatch, capsys, root, plain, "locked")
    finally:
        holder.close()
    assert integrity_ok(path)


def test_a_full_disk_is_said(cached, monkeypatch, capsys):
    root, _, plain = cached

    def full(*_args, **_kwargs):
        message = "database or disk is full"
        raise sqlite3.OperationalError(message)

    monkeypatch.setattr(sqlite_memo, "connect", full)
    one_line(monkeypatch, capsys, root, plain, "full")


def test_a_file_deleted_while_a_command_runs_changes_nothing(cached, monkeypatch, capsys):
    root, path, plain = cached
    get_many = sqlite_memo.SqliteMemo.get_many

    def deleted_after(memo, keys):
        found = get_many(memo, keys)
        memo.delete()
        return found

    monkeypatch.setattr(sqlite_memo.SqliteMemo, "get_many", deleted_after)
    assert shown(monkeypatch, capsys, root) == plain
    assert integrity_ok(path)


@pytest.mark.parametrize("home", ["a-file/cache", "shop/entries/cache", "relative"])
def test_a_home_that_cannot_hold_the_cache_is_said(home, cached, tmp_path, monkeypatch, capsys):
    root, _, plain = cached
    (tmp_path / "a-file").write_text("")
    monkeypatch.setenv("OGY_CACHE_HOME", home if home == "relative" else str(tmp_path / home))
    one_line(monkeypatch, capsys, root, plain)
    assert not list(root.rglob("*.sqlite"))


def test_an_unknown_mode_reads_the_files_and_says_so(cached, monkeypatch, capsys):
    root, _, plain = cached
    code, out, err = shown(monkeypatch, capsys, root, "of")
    assert (code, out) == plain[:2]
    assert "OGY_CACHE is 'of'" in err


def test_a_write_that_reads_through_the_cache_twice_says_it_once(cached, tmp_path, monkeypatch, capsys):
    root, path, _ = cached
    batch = tmp_path / "batch.json"
    member = {"address": "term/leash", "create": {"area": "shop", "says": "A leash.", "avoid": ["lead"]}}
    batch.write_text(json.dumps({"members": [member], "inspection": {"absent": ["term/leash"]}}))
    loads: list[int] = []
    get_many = sqlite_memo.SqliteMemo.get_many
    monkeypatch.setattr(sqlite_memo.SqliteMemo, "get_many", lambda memo, keys: loads.append(1) or get_many(memo, keys))
    path.parent.chmod(0o500)
    try:
        capsys.readouterr()
        assert run(["put", str(root), "--file", str(batch)]) == 0
    finally:
        path.parent.chmod(0o700)
    assert len(loads) > 1
    assert capsys.readouterr().err.count("ogy cache: ") == 1


def test_a_cache_file_inside_a_base_still_fails_the_check(tmp_path, capsys):
    init_repo(tmp_path)
    root = pond(tmp_path)
    (root / CACHE_FILE).write_bytes(b"")
    commit(tmp_path, "with a cache inside")
    capsys.readouterr()
    assert run(["check", str(root), "--repo", str(tmp_path)]) == 0
    captured = capsys.readouterr()
    assert CACHE_FILE in captured.out + captured.err
    assert [finding.subject for finding in check(load(root, repository=tmp_path)) if finding.variant is Rule.STRAY_FILE] == [
        f"entries/{CACHE_FILE}"
    ]


def test_unused_rows_leave_and_the_size_is_capped(tmp_path, monkeypatch):
    said: list[str] = []
    memo = sqlite_memo.SqliteMemo(tmp_path / "cache" / CACHE_FILE, report=said.append, max_bytes=1600)
    day = [100]
    monkeypatch.setattr(sqlite_memo, "today", lambda: day[0])
    memo.put_many({"old": b"a" * 100, "used": b"b" * 100, "too-big": b"c" * 101})
    assert set(memo.get_many(["old", "used", "too-big"])) == {"old", "used"}
    day[0] = 100 + sqlite_memo.UNUSED_DAYS
    memo.get_many(["used"])
    memo.put_many({})
    day[0] += 1
    memo.put_many({})
    assert set(memo.get_many(["old", "used"])) == {"used"}
    day[0] += 1
    memo.stale.clear()
    memo.put_many({f"new-{number}": b"d" * 100 for number in range(16)})
    assert set(memo.get_many(["used", *(f"new-{number}" for number in range(16))])) == {f"new-{number}" for number in range(16)}
    assert not said


def load_in_a_process(root: str, results) -> None:
    results.put(state(load(Path(root))))


def test_two_processes_on_an_empty_cache_both_read_right(tmp_path, monkeypatch):
    root, home = pond(tmp_path), tmp_path / "cache"
    # A marked base: readers share its lock.
    (root.parent / "base.yml").write_text("format: ogy-v3\nconstitution: area/shop\n")
    expected = loaded(monkeypatch, "off", home, root)
    monkeypatch.setenv("OGY_CACHE", "verify")
    context = get_context("spawn")
    results = context.Queue()
    processes = [context.Process(target=load_in_a_process, args=(str(root), results)) for _ in range(2)]
    for process in processes:
        process.start()
    answers = [results.get(timeout=120) for _ in processes]
    for process in processes:
        process.join(timeout=120)
    assert [process.exitcode for process in processes] == [0, 0]
    assert answers == [expected, expected]
    assert integrity_ok(home / CACHE_FILE)


def test_a_row_is_json_of_value_and_body(cached):
    _, path, _ = cached
    with sqlite3.connect(path) as connection:
        value, body = json.loads(connection.execute("SELECT value FROM documents").fetchone()[0])
    connection.close()
    assert isinstance(value, dict)
    assert body is None
