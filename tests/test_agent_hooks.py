"""The agent hooks `ogy init` installs (`ogy agent-hook <event>`): the owner's words logged before the agent acts, what is owed
printed at session start and after compaction, and a stop refused while a finding the agent may fix is left."""

import datetime as dt
import io
import json
import re
lazy from pathlib import Path

from tests.conftest import commit
lazy import pytest

from ogy import agenthooks, cli

BEADS = {"hooks": {"SessionStart": [{"matcher": "", "hooks": [{"type": "command", "command": "bd prime --hook-json"}]}]}}


def hook(repo: Path, event: str, payload: object, monkeypatch: pytest.MonkeyPatch) -> tuple[int, list[str]]:
    """What the agent runs: `ogy agent-hook <event>`, its JSON on standard input."""
    monkeypatch.setattr("sys.stdin", io.StringIO(payload if isinstance(payload, str) else json.dumps(payload)))
    return cli.run(["--repo", str(repo), "agent-hook", event])


def test_init_installs_the_hooks_for_claude_code_and_codex_beside_another_tools(tmp_path: Path) -> None:
    """product/capture/rule/agent-hooks-print-what-is-owed and owner-words-logged-first: init installs prompt, start and stop
    for each supported agent; another tool's hooks stay; a second init adds nothing."""
    for rel in (agenthooks.CLAUDE, agenthooks.CODEX):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(json.dumps(BEADS))
    assert cli.run(["--repo", str(tmp_path), "init", "--land", "main"])[0] == cli.OK
    first = {rel: (tmp_path / rel).read_text() for rel in (agenthooks.CLAUDE, agenthooks.CODEX)}
    for text in first.values():
        hooks = json.loads(text)["hooks"]
        commands = {name: [h["command"] for group in groups for h in group["hooks"]] for name, groups in hooks.items()}
        assert commands["SessionStart"][0] == "bd prime --hook-json"
        assert [run.split(" agent-hook ")[1] for run in commands["SessionStart"][1:]] == ["start"]
        assert [run.split(" agent-hook ")[1] for run in commands["UserPromptSubmit"]] == ["prompt"]
        assert [run.split(" agent-hook ")[1] for run in commands["Stop"]] == ["stop"]
        assert [run.split(" agent-hook ")[1] for run in commands["PostToolUse"]] == ["edit"]  # after a tool edits a file
        assert all(group["matcher"] for group in hooks["PostToolUse"])  # for an edit tool only
        assert agenthooks.missing(json.loads(text)) == []
    assert cli.run(["--repo", str(tmp_path), "init"])[0] == cli.OK
    assert {rel: (tmp_path / rel).read_text() for rel in first} == first
    assert "deny" in json.loads(first[agenthooks.CLAUDE])["permissions"]  # the deny rules share the file


def test_init_refuses_hooks_of_the_wrong_shape_before_any_write(tmp_path: Path) -> None:
    (tmp_path / ".codex").mkdir()
    (tmp_path / agenthooks.CODEX).write_text(json.dumps({"hooks": []}))
    code, lines = cli.run(["--repo", str(tmp_path), "init", "--land", "main"])
    assert code == cli.REFUSED and ".codex/hooks.json: hooks is not an object" in lines[0]
    assert not (tmp_path / "ogy.yml").exists()


def test_the_prompt_hook_logs_the_owners_words_under_a_dated_heading_and_never_blocks(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """product/capture/rule/owner-words-logged-first: each submitted prompt is appended, word for word, under a dated heading of
    the inputs file before the agent acts; the hook prints nothing (the prompt reaches the agent as it was) and exits 0."""
    assert hook(repo, "prompt", {"prompt": "Checkout is broken.", "session_id": "s"}, monkeypatch) == (cli.OK, [])
    assert hook(repo, "prompt", {"prompt": "And the fee is wrong."}, monkeypatch) == (cli.OK, [])
    text = (repo / agenthooks.INPUTS).read_text()
    assert text.startswith("# Owner inputs")
    heads = re.findall(r"^## (\d{4}-\d\d-\d\d \d\d:\d\d), prompt$", text, re.MULTILINE)
    assert len(heads) == 2 and text.index("Checkout is broken.") < text.index("And the fee is wrong.")
    for nothing in ("not json", {"prompt": "  "}, {}, ""):  # nothing to log: still exit 0, nothing written
        assert hook(repo, "prompt", nothing, monkeypatch) == (cli.OK, [])
    assert (repo / agenthooks.INPUTS).read_text() == text
    (repo / "ogy.yml").write_text("inputs: notes/words.md\nland: main\n")
    hook(repo, "prompt", {"prompt": "Elsewhere."}, monkeypatch)
    assert "Elsewhere." in (repo / "notes/words.md").read_text()
    (repo / "ogy.yml").write_text("unknown: 1\n")  # ogy cannot read its settings: the prompt still goes through
    assert hook(repo, "prompt", {"prompt": "Still heard."}, monkeypatch) == (cli.OK, [])


def test_the_heading_carries_the_injected_clock(tmp_path: Path) -> None:
    fixed = dt.datetime(2031, 2, 3, 4, 5, tzinfo=dt.UTC)
    written = agenthooks.log_prompt(tmp_path, json.dumps({"prompt": "Hi"}), now=lambda: fixed)
    assert written is not None and "\n## 2031-02-03 04:05, prompt\n\nHi\n" in written.read_text()


def test_session_start_prints_what_waits_on_the_owner_and_what_the_agent_owes(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """product/capture/rule/agent-hooks-print-what-is-owed: one condensed line each, then the do-now line `ogy work` ends with;
    the same at startup and after compaction (`source: compact`)."""
    for source in ("startup", "compact"):
        code, lines = hook(repo, "start", {"source": source}, monkeypatch)
        assert code == cli.OK and lines[0] == "ogy: what is owed", lines
        assert re.fullmatch(r"waiting on the owner: \d+ card\(s\) \(ogy review\)", lines[1])
        assert re.fullmatch(r"agent: 0 finding\(s\) to fix \(ogy check\); \d+ work item\(s\) \(ogy work\)", lines[2])
        assert lines[-1].startswith("do now (")
    assert hook(repo.parent / "nowhere", "start", {}, monkeypatch) == (cli.OK, [])  # no knowledge base: silent


def test_stop_is_refused_while_a_finding_the_agent_may_fix_is_left(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """product/capture/rule/agent-hooks-print-what-is-owed: the agents' block names the findings; a stop the block itself
    caused (`stop_hook_active`) passes, so a finding the agent cannot fix never loops; a clean base stops."""
    assert hook(repo, "stop", {"stop_hook_active": False}, monkeypatch) == (cli.OK, [])
    path = repo / "docs/kb/product/app/quantities.yml"
    path.write_text(path.read_text() + "- id: stray\n  says: A stray.\n  is: one\n")
    commit(repo, "stray")
    code, lines = hook(repo, "stop", {"stop_hook_active": False}, monkeypatch)
    block = json.loads(lines[0])
    assert code == cli.OK and block["decision"] == "block" and "finding(s) you may fix" in block["reason"], lines
    assert hook(repo, "stop", {"stop_hook_active": True}, monkeypatch) == (cli.OK, [])
