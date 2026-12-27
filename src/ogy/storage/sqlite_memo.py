"""The memo as one SQLite file in a private folder: a hash of the bytes and of the format's stamp to what they decoded to.

The file is derived and may be deleted at any time. Whatever goes wrong with it, the caller decodes: `report` is told why, a
file that does not work as written here is made anew, and nothing here raises. A row is believed only when its checksum, over key
and value, holds."""

from __future__ import annotations

import json
import os
import sqlite3
import stat
from contextlib import closing, suppress
from time import monotonic, sleep, time
from typing import TYPE_CHECKING

from content_digest import digest_bytes
from sqlite_sidecar import connect, is_busy, transaction

from ogy.storage.storage_lock import prepare_home

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Mapping
    from pathlib import Path

DEFAULT_MAX_BYTES = 256 * 1024 * 1024
# A row above this share of the whole is decoded each time instead.
ROW_SHARE = 16
UNUSED_DAYS = 30
# How long to wait for another process's lock before going without: a write is only skipped, so it waits least.
READ_WAIT_SECONDS = 1.0
WRITE_WAIT_SECONDS = 0.05
RETRY_SECONDS = 0.01
# Primary result codes that say something about the machine, not about the file: making the file anew would not help.
NOT_THE_FILE = frozenset(
    {
        sqlite3.SQLITE_AUTH,
        sqlite3.SQLITE_CANTOPEN,
        sqlite3.SQLITE_FULL,
        sqlite3.SQLITE_INTERRUPT,
        sqlite3.SQLITE_IOERR,
        sqlite3.SQLITE_NOMEM,
        sqlite3.SQLITE_PERM,
        sqlite3.SQLITE_READONLY,
    }
)
SCHEMA = (
    (
        "CREATE TABLE IF NOT EXISTS documents (key TEXT PRIMARY KEY, checksum TEXT NOT NULL, value BLOB NOT NULL, used INTEGER NOT NULL)"
        " WITHOUT ROWID"
    ),
    "CREATE TABLE IF NOT EXISTS pruned (day INTEGER NOT NULL)",
)


def checksum(key: str, value: bytes) -> str:
    return digest_bytes(key.encode() + value, length=64)


def today() -> int:
    return int(time() // 86400)


def file_is_at_fault(error: Exception) -> bool:
    """Damage SQLite names, bytes that are no text, another table layout: anything a new file would not have."""
    code = getattr(error, "sqlite_errorcode", None)
    return isinstance(error, sqlite3.Error) and (code is None or code & 0xFF not in NOT_THE_FILE)


def keep_private(path: Path) -> None:
    """Refuse a link or anything but a plain file at `path`; take what group and others may do with it away."""
    mode = path.lstat().st_mode
    if not stat.S_ISREG(mode):
        message = f"{path} is a symbolic link or no plain file"
        raise PermissionError(message)
    if mode & 0o077:
        path.chmod(stat.S_IMODE(mode) & 0o700)


class SqliteMemo:
    def __init__(self, path: Path, *, report: Callable[[str], None], max_bytes: int = DEFAULT_MAX_BYTES) -> None:
        self.path, self.report, self.max_bytes = path, report, max_bytes
        self.unusable = False
        self.stale: list[str] = []

    def get_many(self, keys: Collection[str]) -> Mapping[str, bytes]:
        found: dict[str, bytes] = {}

        def read(connection: sqlite3.Connection) -> None:
            found.clear()
            query = "SELECT key, checksum, value, used FROM documents WHERE key IN (SELECT value FROM json_each(?))"
            for key, held, value, used in connection.execute(query, [json.dumps(list(keys))]):
                if isinstance(value, bytes) and held == checksum(key, value):
                    found[key] = value
                    if used != today():
                        self.stale.append(key)

        self.on_file(read, writing=False)
        return found

    def put_many(self, items: Mapping[str, bytes]) -> None:
        """Store what was decoded, mark what was used today, and once a day drop what has not been used."""
        day = today()
        stale = self.stale
        self.stale = list[str]()

        def write(connection: sqlite3.Connection) -> None:
            if not items and not stale and connection.execute("SELECT day FROM pruned").fetchone() == (day,):
                return
            with transaction(connection):
                rows = (
                    (key, checksum(key, value), value, day) for key, value in items.items() if len(value) <= self.max_bytes // ROW_SHARE
                )
                # Replace, not ignore: a row that failed its checksum is still there.
                connection.executemany("INSERT OR REPLACE INTO documents VALUES (?, ?, ?, ?)", rows)
                connection.executemany("UPDATE documents SET used = ? WHERE key = ?", ((day, key) for key in stale))
                due = connection.execute("SELECT day FROM pruned").fetchone() != (day,)
                removed = self.prune(connection, day) if due else 0
            if removed:
                # What was dropped leaves the file and its log too: it is the text of a knowledge base.
                connection.execute("VACUUM")
                connection.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()

        self.on_file(write, writing=True)

    def prune(self, connection: sqlite3.Connection, day: int) -> int:
        """Drop what is unused or over the size, and say how many rows went."""
        removed = connection.execute("DELETE FROM documents WHERE used < ?", [day - UNUSED_DAYS]).rowcount
        total = connection.execute("SELECT coalesce(sum(length(value)), 0) FROM documents").fetchone()[0]
        dropped = []
        for key, size in connection.execute("SELECT key, length(value) FROM documents ORDER BY used"):
            if total <= self.max_bytes:
                break
            total -= size
            dropped.append((key,))
        connection.executemany("DELETE FROM documents WHERE key = ?", dropped)
        connection.execute("DELETE FROM pruned")
        connection.execute("INSERT INTO pruned VALUES (?)", [day])
        return removed + len(dropped)

    def on_file(self, work: Callable[[sqlite3.Connection], None], *, writing: bool, rebuilt: bool = False) -> None:
        if self.unusable:
            return
        wait = WRITE_WAIT_SECONDS if writing else READ_WAIT_SECONDS
        until = monotonic() + wait
        while True:
            try:
                self.attempt(work, wait)
            except (sqlite3.Error, OSError) as error:
                busy = is_busy(error)
                # SQLite says busy at once, whatever the timeout, while another process turns a new file to WAL.
                if busy and not writing and monotonic() < until:
                    sleep(RETRY_SECONDS)
                    continue
                self.failed(error, work, writing=writing, busy=busy, rebuilt=rebuilt)
            return

    def attempt(self, work: Callable[[sqlite3.Connection], None], wait: float) -> None:
        self.prepare()
        with closing(connect(self.path, timeout=wait)) as connection:
            connection.execute("PRAGMA secure_delete=ON")
            for statement in SCHEMA:
                connection.execute(statement)
            work(connection)

    def failed(self, error: Exception, work: Callable[[sqlite3.Connection], None], *, writing: bool, busy: bool, rebuilt: bool) -> None:
        if not busy and not rebuilt and file_is_at_fault(error) and self.delete():
            self.report(f"{self.path} was damaged ({error}) and is made anew")
            self.on_file(work, writing=writing, rebuilt=True)
            return
        self.unusable = True
        # A write that another process's lock kept out is only skipped: nothing was read for want of it.
        if not (busy and writing):
            self.report(f"{self.path} is not used: {error}")

    def prepare(self) -> None:
        """A private folder and file (0700, 0600): they hold the text of knowledge bases, outside their repositories."""
        prepare_home(self.path.parent)
        if not os.access(self.path.parent, os.W_OK):
            message = f"{self.path.parent} is read-only"
            raise PermissionError(message)
        for name in (self.path.name, f"{self.path.name}-wal", f"{self.path.name}-shm"):
            # Another process removes the side files as it closes.
            with suppress(FileNotFoundError):
                keep_private(self.path.with_name(name))
        # An existing file is not opened here: closing a descriptor would drop the locks SQLite holds on it in this process.
        try:
            os.close(os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        except FileExistsError:
            if not os.access(self.path, os.W_OK):
                message = f"{self.path} is read-only"
                raise PermissionError(message) from None

    def delete(self) -> bool:
        try:
            for name in (f"{self.path.name}-wal", f"{self.path.name}-shm", self.path.name):
                self.path.with_name(name).unlink(missing_ok=True)
        except OSError:
            return False
        return True
