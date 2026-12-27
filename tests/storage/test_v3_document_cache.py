"""The cache file and the stamp: other decoding code, other damage, what stays readable on disk."""

import sqlite3
from contextlib import closing
from contextvars import copy_context
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from shutil import copytree

import any_yaml
import pytest

from ogy.storage import sqlite_memo, yaml_format
from ogy.storage.base_reading import documents
from ogy.storage.document_store import DocumentStore, NoMemo, Read
from ogy.storage.yaml_format import YAML

FILES = {"entries/a.yml": b"says: kept\n"}
NAME = "documents-v1.sqlite"


def memo_at(folder: Path, said: list[str], **settings) -> sqlite_memo.SqliteMemo:
    return sqlite_memo.SqliteMemo(folder / NAME, report=said.append, **settings)


def value(format, memo) -> object:  # noqa: A002 - the design's word
    return DocumentStore(Read(FILES), format, memo).read().documents["entries/a.yml"].value()


def copy_of_the_format(path: Path, old: str, new: str):
    """The format module as another checkout would have it, loaded from its own file."""
    source = Path(yaml_format.__file__).read_text(encoding="utf-8")
    assert old in source
    path.write_text(source.replace(old, new), encoding="utf-8")
    spec = spec_from_file_location(path.stem, path)
    assert spec is not None
    assert spec.loader is not None
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.YAML


def test_changed_decoding_code_never_gets_a_hit_from_the_other_codes_rows(tmp_path):
    other = copy_of_the_format(
        tmp_path / "other_format.py", "return Document(any_yaml.load_plain(", 'return Document("changed") or Document(any_yaml.load_plain('
    )
    assert other.stamp != YAML.stamp
    said: list[str] = []
    assert value(other, memo_at(tmp_path / "cache", said)) == "changed"
    assert value(YAML, memo_at(tmp_path / "cache", said)) == {"says": "kept"}
    assert value(other, memo_at(tmp_path / "cache", said)) == "changed"
    assert not said


def test_a_changed_library_is_another_stamp(tmp_path, monkeypatch):
    library = copytree(Path(any_yaml.__file__).parent, tmp_path / "any_yaml")
    monkeypatch.setattr(any_yaml, "__file__", str(library / "__init__.py"))
    same = yaml_format.code_stamp()
    assert same == YAML.stamp
    (library / "plain.py").write_text((library / "plain.py").read_text() + "\n# changed\n")
    assert yaml_format.code_stamp() != same


def test_without_a_stamp_nothing_is_remembered(tmp_path, monkeypatch, capsys):
    monkeypatch.setitem(YAML.__dict__, "stamp", "")
    monkeypatch.setenv("OGY_CACHE_HOME", str(tmp_path / "cache"))
    # In its own context: that a command has said its line is remembered in the context.
    stored = copy_context().run(documents, FILES, tmp_path / "base")
    assert stored["entries/a.yml"].value() == {"says": "kept"}
    assert "nothing is remembered" in capsys.readouterr().err
    assert not (tmp_path / "cache").exists()


def filled(folder: Path) -> None:
    said: list[str] = []
    value(YAML, memo_at(folder, said))
    assert not said


def sql(folder: Path, *statements: str) -> None:
    with closing(sqlite3.connect(folder / NAME, isolation_level=None)) as connection:
        for statement in statements:
            connection.execute(statement)


@pytest.mark.parametrize(
    "statements",
    [
        ("DROP TABLE documents", "CREATE TABLE documents (key TEXT PRIMARY KEY, value BLOB)"),
        ("DROP TABLE documents", "CREATE VIEW documents AS SELECT 1 AS key"),
        ("DROP TABLE pruned", "CREATE TABLE pruned (other TEXT)"),
        ("UPDATE documents SET checksum = CAST(x'ff' AS TEXT)",),
    ],
)
def test_a_file_that_does_not_work_is_made_anew_once(statements, tmp_path):
    folder = tmp_path / "cache"
    filled(folder)
    sql(folder, *statements)
    said: list[str] = []
    assert value(YAML, memo_at(folder, said)) == {"says": "kept"}
    assert len(said) == 1
    assert "is made anew" in said[0]
    said.clear()
    assert value(YAML, memo_at(folder, said)) == {"says": "kept"}
    assert not said


def test_a_file_others_may_read_is_taken_back(tmp_path):
    folder = tmp_path / "cache"
    filled(folder)
    (folder / NAME).chmod(0o644)
    filled(folder)
    assert (folder / NAME).stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("linked", [NAME, f"{NAME}-wal"])
def test_a_link_is_not_followed(linked, tmp_path):
    folder, target = tmp_path / "cache", tmp_path / "target"
    filled(folder)
    target.write_bytes(b"")
    target.chmod(0o644)
    (folder / linked).unlink(missing_ok=True)
    (folder / linked).symlink_to(target)
    said: list[str] = []
    assert value(YAML, memo_at(folder, said)) == {"says": "kept"}
    assert "symbolic link" in said[0]
    assert (target.read_bytes(), target.stat().st_mode & 0o777) == (b"", 0o644)


def test_what_is_pruned_leaves_the_files_and_the_file_shrinks(tmp_path, monkeypatch):
    folder, said, day = tmp_path / "cache", [], [100]
    monkeypatch.setattr(sqlite_memo, "today", lambda: day[0])
    memo = memo_at(folder, said)
    memo.put_many({f"old-{number}": b"SECRETMARKER" * 500 for number in range(100)})
    size = (folder / NAME).stat().st_size
    day[0] += sqlite_memo.UNUSED_DAYS + 1
    memo.put_many({})
    assert not said
    assert not [path.name for path in folder.iterdir() if b"SECRETMARKER" in path.read_bytes()]
    assert (folder / NAME).stat().st_size < size / 4


def test_a_name_that_is_no_text_is_still_listed():
    store = DocumentStore(Read({"entries/\udcff.yml": b"a: 1\n"}), YAML, NoMemo())
    assert store.read().id == store.read().id


def test_a_read_that_is_busy_at_once_is_tried_again(tmp_path, monkeypatch):
    """SQLite waits for nothing while another process turns a new file to WAL."""
    folder, said, real, calls = tmp_path / "cache", [], sqlite_memo.connect, []
    filled(folder)

    def busy_once(*args, **kwargs):
        calls.append(1)
        if len(calls) > 1:
            return real(*args, **kwargs)
        error = sqlite3.OperationalError("database is locked")
        error.sqlite_errorcode = sqlite3.SQLITE_BUSY
        raise error

    monkeypatch.setattr(sqlite_memo, "connect", busy_once)
    memo = memo_at(folder, said)
    assert memo.get_many(["absent"]) == {}
    assert (len(calls), memo.unusable, said) == (2, False, [])
