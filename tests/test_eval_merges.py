"""Parallel eval records survive Git merges (ogy-v18c4)."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

import pytest
from git_porcelain import Identity, merge, run_git
from tests.conftest import commit, init_repo

FILES = ("evals/ledger.md", "evals/metrics.md")
HEADER = "# Eval records\n\n"
ROWS = "| first | pass |\n| second | pass |\n| third | pass |\n"


def record(lane: str, *, convention: bool) -> str:
    body = (
        f"Parallel {lane} evaluation: deterministic regression only.\n"
        f"Question for {lane}: do independently added records survive line for line?\n"
        f"The {lane} lane measures missing and duplicated record lines.\n"
        f"Primary engineering metric for {lane}: zero missing observations.\n"
        "Both files record deterministic engineering observations.\n"
        f"Regression in {lane}: both insertion positions and both files.\n"
        f"Adoption for {lane} requires a separate heading and complete body.\n"
        f"Validation for {lane} includes an attribute-free conflict control.\n"
        f"The {lane} result is deterministic, with no model comparison.\n"
        "No agent-performance claim.\n"
    )
    if convention:
        return f"### ogy-{lane} Parallel evaluation (2026-12-15)\n\n{body}Record: ogy-{lane}.\n\n"
    return body + "\n"


@pytest.mark.parametrize("attributes", [False, True], ids=["control", "union"])
@pytest.mark.parametrize("position", ["prepend", "append"])
@pytest.mark.parametrize("convention", [False, True], ids=["paragraph", "record"])
def test_parallel_eval_records_merge(tmp_path: Path, attributes: bool, position: str, convention: bool) -> None:
    """Given two lanes adding to the same section, only the attributes keep both without conflict."""
    init_repo(tmp_path)
    source = Path(__file__).resolve().parents[1] / ".gitattributes"
    if attributes and source.is_file():
        shutil.copyfile(source, tmp_path / ".gitattributes")
    (tmp_path / "evals").mkdir()
    for name in FILES:
        (tmp_path / name).write_text(HEADER + ROWS)
    base = commit(tmp_path, "Existing eval records")

    for lane in ("left", "right"):
        run_git(tmp_path, "checkout", "-q", "-b", lane, base, ambient=os.environ)
        row = record(lane, convention=convention)
        for name in FILES:
            body = row + ROWS if position == "prepend" else ROWS + row
            (tmp_path / name).write_text(HEADER + body)
        commit(tmp_path, f"Record {lane} eval")

    identity = Identity("ogy-test", "test@ogy.invalid")
    result = merge(tmp_path, "left", ambient=os.environ, author=identity, committer=identity)
    assert result.state == ("merged" if attributes else "conflict"), result
    assert set(result.conflicted) == (set() if attributes else set(FILES))
    for name in FILES:
        text = (tmp_path / name).read_text()
        if attributes:
            assert text.startswith(HEADER)
            assert text.count(ROWS) == 1
            if convention:
                for lane in ("left", "right"):
                    expected = record(lane, convention=True).rstrip("\n") + "\n"
                    assert text.count(expected) == 1
                    assert text.splitlines().count(expected.splitlines()[0]) == 1
                    assert text.splitlines().count(f"Record: ogy-{lane}.") == 1
                assert text.count("No agent-performance claim.\n") == 2
            else:
                assert text.count(record("left", convention=False)) == 1
                assert text.count(record("right", convention=False)) == 1
        else:
            assert "<<<<<<<" in text


@pytest.mark.parametrize("name", FILES)
@pytest.mark.parametrize("position", ["prepend", "append"])
@pytest.mark.parametrize("convention", [False, True])
def test_merge_file_union_keeps_complete_records(tmp_path: Path, name: str, position: str, convention: bool) -> None:
    """The built-in driver itself keeps shared interior and closing lines in each record."""
    init_repo(tmp_path)
    paths = [tmp_path / label for label in ("left", "base", "right")]
    paths[1].write_text(HEADER + ROWS)
    for path, lane in ((paths[0], "left"), (paths[2], "right")):
        addition = record(lane, convention=convention)
        body = addition + ROWS if position == "prepend" else ROWS + addition
        path.write_text(HEADER + body)
    merged = run_git(tmp_path, "merge-file", "-p", "--union", *(str(path) for path in paths), ambient=os.environ)
    if convention:
        for lane in ("left", "right"):
            assert merged.count(record(lane, convention=True).rstrip("\n") + "\n") == 1, name
        assert merged.count("No agent-performance claim.\n") == 2
    else:
        assert "model comparison.\nParallel right" in merged
        assert merged.count("No agent-performance claim.\n") == 1


def valid_new_records(text: str) -> bool:
    """Validate only the supplied new prefix, never the historical document tail."""
    records = re.split(r"(?m)(?=^### )", text.strip())
    identifiers: set[str] = set()
    for item in filter(None, records):
        lines = item.strip().splitlines()
        heading = re.fullmatch(r"### (ogy-[\w-]+(?:, ogy-[\w-]+)*) .+ \(\d{4}-\d{2}-\d{2}\)", lines[0])
        if not heading or lines[-1] != f"Record: {heading[1]}.":
            return False
        if heading[1] in identifiers:
            return False
        identifiers.add(heading[1])
        if sum(line.startswith("Record: ") for line in lines) != 1:
            return False
    return bool(text.strip())


@pytest.mark.parametrize(
    ("text", "valid"),
    [
        (record("left", convention=True), True),
        (record("left", convention=True) + record("right", convention=True), True),
        (record("left", convention=False), False),
        (record("left", convention=True) * 2, False),
        (record("left", convention=True) + record("right", convention=True).replace("### ", ""), False),
        (record("left", convention=True).replace("### ", ""), False),
        (record("left", convention=True).replace("Record: ogy-left.\n", ""), False),
        (record("left", convention=True).replace("Record: ogy-left.", "Record: ogy-right."), False),
        (record("left", convention=True) + record("right", convention=False), False),
        (record("left", convention=True).replace("Record: ogy-left.", "Record: ogy-left.\nRecord: ogy-left."), False),
    ],
)
def test_new_record_shape(text: str, valid: bool) -> None:
    assert valid_new_records(text) is valid


@pytest.mark.parametrize("name", FILES)
def test_new_eval_records_follow_convention(name: str) -> None:
    text = (Path(__file__).resolve().parents[1] / name).read_text()
    # This immutable first legacy record marks the cutover; its tail is never validated.
    legacy = "Slice 26 Astra round 2 (`ogy-clfxq`, `ogy-xbjqv`, 2026-12-15):"
    prefix, boundary, _history = text.split("\n\n", 1)[1].partition(legacy)
    assert boundary, "Legacy boundary moved; preserve old records"
    assert valid_new_records(prefix), f"{name}: new records need unique ### headings and matching Record: lines"
