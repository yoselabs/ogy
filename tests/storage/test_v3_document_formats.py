import ast
import os
import pwd
from pathlib import Path

import pytest
from any_document_store import DocumentStore, FormatError, NoMemo, Read, Unreadable, identical

from ogy.storage.base_reading import cache_home
from ogy.storage.yaml_format import YAML

SOURCE = Path(__file__).parents[2] / "src" / "ogy"

DECODED = {
    b"a: yes\non: off\n": {"a": "yes", "on": "off"},
    b"n: 007\nf: 1.0\ne: 1e3\nb: true\nz: ~\n": {"n": 7, "f": 1.0, "e": 1000.0, "b": True, "z": None},
    b"- &x [1]\n- *x\n": [[1], [1]],
    b"s: |\n  one\n  two\nq: 'it''s'\nu: \"\\u00e9\"\n": {"s": "one\ntwo\n", "q": "it's", "u": "\u00e9"},
    b"": None,
    b"%YAML 1.1\n---\na: yes\n": {"a": True},
}
REFUSED = [b"when: 2026-12-27\n", b"1: one\n", b"a: [\n", b"a: 1\na: 2\n", b"--- 1\n--- 2\n"]


def test_the_format_decodes_as_written_down():
    for data, expected in DECODED.items():
        assert identical(YAML.decode(data).value, expected), data
    for data in REFUSED:
        with pytest.raises(FormatError):
            YAML.decode(data)


class Kept(dict):
    def get_many(self, keys):
        return {key: self[key] for key in keys if key in self}

    def put_many(self, items):
        self.update(items)


def test_a_changed_byte_or_stamp_is_another_key_and_a_refusal_is_not_remembered(monkeypatch):
    memo = Kept()
    files = {"entries/a.yml": b"a: 1\n", "entries/b.yml": b"a: [\n", "entries/c.yml": b"\xff", "note.md": b"a: 1\n"}
    stored = DocumentStore(Read(files), YAML, memo, verify=False).read().documents
    assert list(stored) == ["entries/a.yml", "entries/b.yml", "entries/c.yml"]
    assert len(memo) == 1
    for name in ("entries/b.yml", "entries/c.yml"):
        assert isinstance(stored[name].content, Unreadable)
        with pytest.raises(ValueError):
            stored[name].value()
    DocumentStore(Read({"entries/a.yml": b"a: 1 \n"}), YAML, memo, verify=False).read()
    assert len(memo) == 2
    monkeypatch.setitem(YAML.__dict__, "stamp", "another")
    DocumentStore(Read(files), YAML, memo, verify=False).read()
    assert len(memo) == 3


def test_a_document_is_the_same_decoded_recalled_and_never_remembered():
    data = b"z: 1\na: [true, 1.5, -0.0, null]\n"
    plain = DocumentStore(Read({"a.yml": data}), YAML, NoMemo(), verify=False).read().documents["a.yml"]
    memo = Kept()
    for _ in range(2):
        again = DocumentStore(Read({"a.yml": data}), YAML, memo, verify=True).read().documents["a.yml"]
        assert again.digest == plain.digest
        assert identical(again.value(), plain.value())


def names(path: Path) -> set[str]:
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom | ast.Import):
            found |= {alias.name for alias in node.names} | {f"module {getattr(node, 'module', '')}"}
        elif isinstance(node, ast.Attribute):
            found.add(node.attr)
        elif isinstance(node, ast.Name):
            found.add(node.id)
    return found


def test_only_the_format_module_parses_yaml():
    parsing = {path.name for path in SOURCE.rglob("*.py") if "load_plain" in names(path)}
    assert parsing == {"yaml_format.py"}


def test_code_above_storage_names_no_source_format_or_memo():
    inside = {"Source", "Format", "Memo", "NoMemo", "SqliteMemo", "WorktreeSource", "RevisionSource", "YAML", "YamlFormat", "Read"}
    modules = {f"module ogy.storage.{name}" for name in ("yaml_format", "sqlite_memo")}
    above = [path for path in SOURCE.rglob("*.py") if path.relative_to(SOURCE).parts[0] != "storage"]
    assert above
    assert {str(path.relative_to(SOURCE)): names(path) & (inside | modules) for path in above if names(path) & (inside | modules)} == {}


def test_tests_never_use_the_accounts_cache(tmp_path_factory):
    account = Path(pwd.getpwuid(os.getuid()).pw_dir) / ".cache" / "ogy"
    assert cache_home() != account
    assert cache_home().is_relative_to(tmp_path_factory.getbasetemp())
