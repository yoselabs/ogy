"""What the YAML format decodes, what of it is remembered, and who may name the store's parts."""

import ast
import os
import pwd
from importlib.metadata import version
from pathlib import Path

import pytest

from ogy.storage.base_reading import cache_home
from ogy.storage.document_store import Document, DocumentStore, FormatError, NoMemo, Read, Unreadable, identical, recalled, remembered
from ogy.storage.yaml_format import ADAPTER_VERSION, YAML

SOURCE = Path(__file__).parents[2] / "src" / "ogy"

# What adapter version 1 decodes. A difference here with the same ADAPTER_VERSION would let an old row answer for the new decoding:
# raise the version and write the new results.
DECODED = {
    1: {
        b"a: yes\non: off\n": {"a": "yes", "on": "off"},
        b"n: 007\nf: 1.0\ne: 1e3\nb: true\nz: ~\n": {"n": 7, "f": 1.0, "e": 1000.0, "b": True, "z": None},
        b"- &x [1]\n- *x\n": [[1], [1]],
        b"s: |\n  one\n  two\nq: 'it''s'\nu: \"\\u00e9\"\n": {"s": "one\ntwo\n", "q": "it's", "u": "\u00e9"},
        b"": None,
        b"%YAML 1.1\n---\na: yes\n": {"a": True},
    }
}
REFUSED = [b"when: 2026-12-27\n", b"1: one\n", b"a: [\n", b"a: 1\na: 2\n", b"--- 1\n--- 2\n"]


def test_the_format_decodes_what_its_version_says():
    for data, expected in DECODED[ADAPTER_VERSION].items():
        assert identical(YAML.decode(data).value, expected), data
    for data in REFUSED:
        with pytest.raises(FormatError):
            YAML.decode(data)


def test_the_stamp_names_the_adapter_and_the_installed_parsers():
    assert YAML.stamp == f"{ADAPTER_VERSION};any-yaml={version('any-yaml')};ruamel.yaml={version('ruamel.yaml')}"


class Kept(dict):
    def get_many(self, keys):
        return {key: self[key] for key in keys if key in self}

    def put_many(self, items):
        self.update(items)


def test_a_changed_byte_or_stamp_is_another_key_and_a_refusal_is_not_remembered(monkeypatch):
    memo = Kept()
    files = {"entries/a.yml": b"a: 1\n", "entries/b.yml": b"a: [\n", "entries/c.yml": b"\xff", "note.md": b"a: 1\n"}
    stored = DocumentStore(Read(files), YAML, memo).read().documents
    assert list(stored) == ["entries/a.yml", "entries/b.yml", "entries/c.yml"]
    assert len(memo) == 1
    for name in ("entries/b.yml", "entries/c.yml"):
        assert isinstance(stored[name].content, Unreadable)
        with pytest.raises(ValueError):
            stored[name].value()
    DocumentStore(Read({"entries/a.yml": b"a: 1 \n"}), YAML, memo).read()
    assert len(memo) == 2
    monkeypatch.setitem(YAML.__dict__, "stamp", "another")
    DocumentStore(Read(files), YAML, memo).read()
    assert len(memo) == 3


def test_a_document_is_the_same_decoded_recalled_and_never_remembered():
    data = b"z: 1\na: [true, 1.5, -0.0, null]\n"
    plain = DocumentStore(Read({"a.yml": data}), YAML, NoMemo()).read().documents["a.yml"]
    memo = Kept()
    for _ in range(2):
        again = DocumentStore(Read({"a.yml": data}), YAML, memo, verify=True).read().documents["a.yml"]
        assert again.digest == plain.digest
        assert identical(again.value(), plain.value())


def shared() -> list:
    item = [1]
    return [item, item]


@pytest.mark.parametrize("value", [float("nan"), float("inf"), {1: "one"}, (1,), shared(), "\ud800", "\ud83d\ude00"])
def test_what_would_not_read_back_the_same_is_not_remembered(value):
    assert remembered(Document(value)) is None


@pytest.mark.parametrize("value", [True, 1, 1.0, -0.0, {"b": 1, "a": "\u00e9"}, [None, ""]])
def test_what_reads_back_the_same_is_remembered(value):
    text = remembered(Document(value))
    assert text is not None
    found = recalled(text)
    assert found is not None
    assert identical(found.value, value)


@pytest.mark.parametrize(("one", "other"), [(True, 1), (1, 1.0), (0.0, -0.0), ({"a": 1, "b": 2}, {"b": 2, "a": 1})])
def test_identical_tells_apart_what_equality_does_not(one, other):
    assert not identical(one, other)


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
    """The inside of the files adapter is chosen in storage only, so another store can stand in for it."""
    inside = {"Source", "Format", "Memo", "NoMemo", "SqliteMemo", "WorktreeSource", "RevisionSource", "YAML", "YamlFormat", "Read"}
    modules = {f"module ogy.storage.{name}" for name in ("yaml_format", "sqlite_memo")}
    above = [path for path in SOURCE.rglob("*.py") if path.relative_to(SOURCE).parts[0] != "storage"]
    assert above
    assert {str(path.relative_to(SOURCE)): names(path) & (inside | modules) for path in above if names(path) & (inside | modules)} == {}


def test_tests_never_use_the_accounts_cache(tmp_path_factory):
    account = Path(pwd.getpwuid(os.getuid()).pw_dir) / ".cache" / "ogy"
    assert cache_home() != account
    assert cache_home().is_relative_to(tmp_path_factory.getbasetemp())
