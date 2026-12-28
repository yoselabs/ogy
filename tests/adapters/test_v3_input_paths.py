import argparse
import io
import json
import re
import sys
from pathlib import Path
from shutil import copytree

import any_yaml
import pytest
from tests.review.test_v3_receipts import persist_snapshot, shop
from tests.v3_records import load_fixture, tomorrow

from ogy.adapters import cli
from ogy.adapters.cli import run
from ogy.entries.records import record_data
from ogy.review.inspections import fingerprint
from ogy.review.review_cards import review_cards
from ogy.storage.snapshot import load

SHOP = Path("tests/fixtures/v3/pet-shop/entries")
TESTED_FILE_OPTIONS = {"put": {"--file"}, "review": set(), "answer": {"--file"}, "resolve": {"--file"}}
TESTED_STANDARD_INPUT = {"put": False, "review": False, "answer": False, "resolve": False}
BATCH_FREE_ARGUMENTS = {
    "resolve": {"-h", "--help", "--repo", "--rev", "directory", "--name"},
    "put": {"-h", "--help", "--preview", "--repo", "--rev", "directory"},
    "review": {"-h", "--help", "--repo", "--rev", "directory", "--cards", "--all", "--fills"},
    "answer": {
        "-h",
        "--help",
        "--repo",
        "--rev",
        "directory",
        "decision",
        "option",
        "--seen",
        "--said",
        "--where",
        "--fills",
        "--by",
        "--delegated",
        "--until",
        tomorrow(),
        "--note",
        "--name",
    },
}


def subparser(name: str) -> argparse.ArgumentParser:
    action = next(a for a in cli.build().parser(prog="ogy")._actions if isinstance(a, argparse._SubParsersAction))
    parser: argparse.ArgumentParser = action.choices[name]
    return parser


def file_options(name: str) -> set[str]:
    named = (a for a in subparser(name)._actions if a.option_strings)
    return {flag for a in named if str(a.metavar or a.dest).upper() == "FILE" for flag in a.option_strings}


def batch(snapshot_root: Path) -> dict[str, object]:
    snapshot = load_fixture(snapshot_root)
    return {
        "members": [{"address": "area/shop", "patch": {"says": "Updated shop."}}],
        "inspection": {"targets": [{"address": "area/shop", "seen": fingerprint(record_data(snapshot.entries["area/shop"]))}]},
    }


def write_batch(path: Path, content: dict[str, object]) -> None:
    if path.suffix == ".json":
        path.write_text(json.dumps(content), encoding="utf-8")
    else:
        any_yaml.replace(path, content)


def tree(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


@pytest.mark.parametrize("option", sorted(file_options("put")))
@pytest.mark.parametrize("suffix", [".yml", ".json"], ids=["yaml", "json"])
def test_put_previews_a_batch_given_as_a_file(tmp_path, capsys, option, suffix):
    root = copytree(SHOP, tmp_path / "shop" / "entries")
    path = tmp_path / f"batch{suffix}"
    write_batch(path, batch(root))
    before = tree(root)
    assert run(["put", str(root), "--preview", option, str(path)]) == 0
    output = capsys.readouterr().out
    assert "preview valid; no files saved" in output
    assert "Updated shop." in output
    assert tree(root) == before


@pytest.mark.parametrize("option", sorted(file_options("put")))
@pytest.mark.parametrize("suffix", [".yml", ".json"], ids=["yaml", "json"])
def test_put_saves_a_batch_given_as_a_file(tmp_path, capsys, option, suffix):
    root = copytree(SHOP, tmp_path / "shop" / "entries")
    path = tmp_path / f"batch{suffix}"
    write_batch(path, batch(root))
    before = tree(root)
    assert run(["put", str(root), option, str(path)]) == 0
    assert "candidate saved atomically" in capsys.readouterr().out
    after = tree(root)
    assert after != before
    assert "Updated shop." in after["area/shop.yml"].decode()


def test_a_path_the_help_documents_is_tested(capsys):
    for name, tested_options in TESTED_FILE_OPTIONS.items():
        assert file_options(name) == tested_options, f"{name}: a file option was added or removed; test it here"
        arguments = {a.option_strings[0] if a.option_strings else a.dest for a in subparser(name)._actions}
        unknown = arguments - BATCH_FREE_ARGUMENTS[name] - tested_options
        assert not unknown, f"{name}: new argument(s) {sorted(unknown)}; if one takes input, test its path here, then classify it"
        text = " ".join(subparser(name).format_help().lower().split())
        documents_stdin = bool(re.search(r"stdin|standard input|piped|(^|\s)'?-'?(\s|$|[,.;)])", text))
        assert documents_stdin == TESTED_STANDARD_INPUT[name], f"{name}: the help documents standard input; test it here (ogy-3qe6)"
    assert not file_options("find")
    assert "stdin" not in " ".join(subparser("find").format_help().lower().split())
    assert not file_options("locks")
    assert "stdin" not in " ".join(subparser("locks").format_help().lower().split())
    assert {tool.name for tool in cli.app().build_tools()} == {"check", "show", "put", "review", "find", "answer", "resolve", "locks"}, (
        "a verb was added: test every input path its help documents here (answer: ogy-tk6v)"
    )


def test_put_refuses_a_dash_file_cleanly_while_standard_input_is_undocumented(tmp_path, capsys, monkeypatch):
    root = copytree(SHOP, tmp_path / "shop" / "entries")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "stdin", io.StringIO("[]"))
    before = tree(root)
    assert run(["put", str(root), "--preview", "--file", "-"]) == 3
    assert "R1 batch" in capsys.readouterr().err
    assert sys.stdin.tell() == 0
    assert tree(root) == before


@pytest.mark.parametrize("suffix", [".yml", ".json"])
def test_answer_reads_a_choice_file_before_checking_speaker_authority(tmp_path, capsys, suffix):
    root = tmp_path / "entries"
    persist_snapshot(root, shop())
    display = review_cards(load(root), ["decision/policy"])
    path = tmp_path / f"choices{suffix}"
    choices = [{"decision": "decision/policy", "option": "three", "said": "Use three days."}]
    if suffix == ".json":
        path.write_text(json.dumps(choices), encoding="utf-8")
    else:
        any_yaml.replace(path, choices)
    before = tree(root)
    assert run(["answer", str(root), "--file", str(path), "--seen", display.fingerprint]) == 3
    assert "missing displayed authority" in capsys.readouterr().err
    assert tree(root) == before
