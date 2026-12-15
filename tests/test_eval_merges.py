"""Eval records are one file each, so parallel PRs merge on GitHub without a conflict (ogy-xfe8s, was ogy-v18c4)."""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest
from git_porcelain import Identity, merge, run_git
from tests.conftest import commit, init_repo

ROOT = Path(__file__).resolve().parents[1]
KINDS = ("ledger", "metrics")


def record(lane: str, *, convention: bool) -> str:
    body = (
        f"Parallel {lane} evaluation: deterministic regression only.\n"
        f"Question for {lane}: do independently added records survive line for line?\n"
        "No agent-performance claim.\n"
    )
    if convention:
        return f"### ogy-{lane} Parallel evaluation (2026-12-15)\n\n{body}Record: ogy-{lane}.\n\n"
    return body + "\n"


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


def test_two_prs_adding_record_files_merge_without_a_conflict_and_without_attributes(tmp_path: Path) -> None:
    """Given two lanes that each add a ledger and a metrics record file, the merge keeps all four and needs no merge driver."""
    init_repo(tmp_path)
    for kind in KINDS:
        (tmp_path / "evals" / "records" / kind).mkdir(parents=True)
        (tmp_path / "evals" / "records" / kind / ".keep").write_text("")
    base = commit(tmp_path, "Existing eval records")
    for lane in ("left", "right"):
        run_git(tmp_path, "checkout", "-q", "-b", lane, base, ambient=os.environ)
        for kind in KINDS:
            (tmp_path / "evals" / "records" / kind / f"2026-12-15-ogy-{lane}-parallel-evaluation.md").write_text(
                record(lane, convention=True).strip() + "\n"
            )
        commit(tmp_path, f"Record {lane} eval")
    identity = Identity("ogy-test", "test@ogy.invalid")
    result = merge(tmp_path, "left", ambient=os.environ, author=identity, committer=identity)
    assert (result.state, result.conflicted) == ("merged", ())
    for kind in KINDS:
        assert sorted(p.name for p in (tmp_path / "evals" / "records" / kind).glob("*.md")) == [
            f"2026-12-15-ogy-{lane}-parallel-evaluation.md" for lane in ("left", "right")
        ]


def _record_files() -> list[Path]:
    return sorted(p for kind in KINDS for p in (ROOT / "evals" / "records" / kind).glob("*.md"))


def test_the_record_files_are_present() -> None:
    assert _record_files()


@pytest.mark.parametrize("path", _record_files(), ids=lambda p: f"{p.parent.name}/{p.name}")
def test_each_record_file_holds_one_valid_record_named_after_it(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert len(re.findall(r"(?m)^### ", text)) == 1, f"{path}: one record per file"
    assert valid_new_records(text), f"{path}: needs a ### heading and a matching last `Record:` line"
    heading = re.fullmatch(r"### (ogy-[\w-]+)(?:, ogy-[\w-]+)* .+ \((\d{4}-\d{2}-\d{2})\)", text.splitlines()[0])
    assert heading
    assert path.name.startswith(f"{heading[2]}-{heading[1]}-"), f"{path}: name is <date>-<first bead id>-<title>.md"


def test_the_headings_are_unique_within_each_kind() -> None:
    for kind in KINDS:
        headings = [p.read_text(encoding="utf-8").splitlines()[0] for p in (ROOT / "evals" / "records" / kind).glob("*.md")]
        assert len(headings) == len(set(headings)), kind


@pytest.mark.parametrize("kind", KINDS)
def test_the_frozen_history_takes_no_new_records_and_no_merge_driver_remains(kind: str) -> None:
    text = (ROOT / "evals" / f"{kind}.md").read_text(encoding="utf-8")
    assert not re.search(r"(?m)^(### ogy-|Record: )", text), f"{kind}.md is frozen: add a file under evals/records/{kind}/"
    assert not (ROOT / ".gitattributes").exists() or "merge=union" not in (ROOT / ".gitattributes").read_text()
