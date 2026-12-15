"""The CLI and library calls over a small knowledge base kept in Git."""

import io
lazy from pathlib import Path

import pytest
from tests.conftest import commit
from tests.v1_fixtures import ogy

from ogy import cli, ops
from ogy.semdiff import Change


def test_show_prints_parent_links_and_referrers(repo: Path) -> None:
    code, lines = ogy(repo, "show", "product/app/workflow/borrow/step/ask/choice/go")
    assert code == cli.OK
    assert "parent: product/app/workflow/borrow/step/ask" in lines and "parent: product/app/workflow/borrow" in lines
    assert "links then -> product/app/workflow/borrow/end/done" in lines
    assert "links on -> product/app/actor/member" in lines
    assert "referenced by software/app/handler/lend (performs)" in lines


def test_show_of_a_workflow_lists_its_parts(repo: Path) -> None:
    _, lines = ogy(repo, "show", "product/app/workflow/borrow")
    assert {"part: product/app/workflow/borrow/step/ask", "part: product/app/workflow/borrow/end/done"} <= set(lines)


def test_impact_lists_the_closure(repo: Path) -> None:
    code, lines = ogy(repo, "impact", "product/app/quantity/fee")
    assert (
        code == cli.OK and lines[1] == "a change here marks: 1 hand item, 1 recheck"
    )  # the one function that makes the work says it first
    assert "recheck product/app/workflow/borrow/step/ask/timeout (reads product/app/quantity/fee)" in lines
    code, lines = ogy(repo, "impact", "product/app/workflow/borrow/step/ask/choice/go")
    assert {
        "reaches product/app/workflow/borrow/end/done",
        "reaches product/app/workflow/borrow",
        "reaches product/app/actor/member",
        "recheck software/app/handler/lend (reads product/app/workflow/borrow/step/ask/choice/go)",
    } <= set(lines)
    assert not any(line.startswith("reached by software/app/handler/lend") for line in lines)  # marked above, not repeated below it


def test_work_and_check_exit_codes(repo: Path) -> None:
    code, lines = ogy(repo, "work")
    assert code == cli.FINDINGS and any(line.startswith("unbuilt: product/app/workflow/borrow/step/ask/choice/go") for line in lines)
    assert any(line.startswith("unbuilt: product/app/actor/member") and "no baseline: run `ogy migrate`" in line for line in lines)
    assert ogy(repo, "check") == (cli.OK, ["ok"])
    assert ogy(repo, "show", "product/app/quantity/none")[0] == cli.NOT_FOUND
    assert ogy(repo, "show", "value/fee")[0] == cli.NOT_FOUND
    assert ogy(repo, "--ontology", "nothing", "check")[0] == cli.USAGE


def test_worktree_edits_are_seen_before_commit(repo: Path) -> None:
    path = repo / "docs/kb/product/app/quantities.yml"
    path.write_text(path.read_text().replace("is: 2", "is: 3"))
    code, lines = ogy(repo, "diff", "HEAD", ".")
    assert code == cli.OK
    assert lines == ["changed product/app/quantity/fee", "  is: 2 -> 3"]
    assert ogy(repo, "--rev", ".", "check") == (cli.OK, ["ok"])


def test_diff_reads_only_changed_files(repo: Path) -> None:
    target = ops.Target(repo)
    assert ops.run_diff(target, "HEAD", "HEAD").reads == 0
    path = repo / "docs/kb/product/app/quantities.yml"
    path.write_text(path.read_text().replace("is: 2", "is: 4"))
    change = commit(repo, "change one value")
    run = ops.run_diff(target, f"{change}~1", change)
    assert run.reads == 2
    assert {str(item.address): item.change for item in run.value.changes} == {"product/app/quantity/fee": Change.CHANGED}


def test_diff_names_added_and_removed_entries(repo: Path) -> None:
    (repo / "docs/kb/product/app/quantities.yml").write_text("- {id: late, says: Late., is: 1, unit: days}\n")
    change = commit(repo, "replace")
    found = {str(item.address): item.change for item in ops.run_diff(ops.Target(repo), f"{change}~1", change).value.changes}
    assert found == {"product/app/quantity/fee": Change.REMOVED, "product/app/quantity/late": Change.ADDED}


def test_diagram_draws_a_workflow_only(repo: Path) -> None:
    code, lines = ogy(repo, "diagram", "product/app/workflow/borrow")
    assert code == cli.OK and lines[0] == "flowchart TD"
    assert any("ask" in line and "done" in line and "--" in line for line in lines)
    assert ogy(repo, "diagram", "product/app/quantity/fee") == (cli.REFUSED, ["product/app/quantity/fee has no flow to draw"])


@pytest.mark.parametrize("command", ["put", "stamp"])
@pytest.mark.parametrize("escape", ["parent", "parent-link", "absolute"])
def test_file_input_refuses_checkout_escape(repo: Path, command: str, escape: str) -> None:
    """ogy-cdhf: given an outside file, parent traversal and linked parents cannot make it an input."""
    outside = repo.with_name(repo.name + "-outside")
    outside.mkdir()
    (outside / "input").write_text("not an input")
    (repo / "linked").symlink_to(outside, target_is_directory=True)
    paths = {"parent": f"../{outside.name}/input", "parent-link": "linked/input", "absolute": str(outside / "input")}
    name = paths[escape]
    flag = "--file" if command == "put" else "--report"
    code, lines = cli.run(["--repo", str(repo), command, flag, name])
    if command == "put":
        assert code == cli.REFUSED
        assert lines == ["refused: file must stay inside the repository (including symlink targets)"]
    else:
        assert code == cli.USAGE
        assert lines == [f"usage: --report names a file inside the repository: {name}"]


def test_file_input_missing_behavior(repo: Path) -> None:
    """ogy-cdhf: a missing report is usage; a missing put file raises its read error."""
    assert cli.run(["--repo", str(repo), "stamp", "--report", "missing.xml"]) == (
        cli.USAGE,
        ["usage: --report names a file inside the repository: missing.xml"],
    )
    with pytest.raises(FileNotFoundError):
        cli.run(["--repo", str(repo), "put", "--file", "missing.json"])


def test_put_stdin_stays_separate_from_checkout_paths(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """ogy-cdhf: stdin ignores a disk path named dash; MCP still refuses stdin."""
    (repo / "-").symlink_to(repo.parent, target_is_directory=True)
    monkeypatch.setattr("sys.stdin", io.StringIO("[]"))
    args = ["--repo", str(repo), "put"]
    assert cli.run([*args, "--file", "-"]) == cli.run([*args, "[]"])
    assert cli.run([*args, "--file", "-"], agent=True) == (
        cli.REFUSED,
        ["refused: --file - reads standard input, which an MCP tool cannot: pass the records"],
    )


@pytest.mark.parametrize("prefix", ["ogy.yml", "missing-dir"])
@pytest.mark.parametrize("command,flag,text", [("put", "--file", "[]"), ("stamp", "--report", "<testsuite/>")])
def test_file_inputs_keep_normalized_traversal(repo: Path, prefix: str, command: str, flag: str, text: str) -> None:
    """ogy-cdhf: Unlike evidence reads, these inputs already normalized file/.. and missing/.. on main."""
    (repo / "input").write_text(text)
    args = ["--repo", str(repo), command, flag]
    assert cli.run([*args, f"{prefix}/../input"]) == cli.run([*args, "input"])
