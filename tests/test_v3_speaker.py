"""Explicit speaker attribution at the v3 CLI and generated MCP boundary (ogy-vnxu)."""

import asyncio
from inspect import signature
from pathlib import Path

import pytest
from fastmcp import Client
from tests.test_v3_history import event
from tests.test_v3_history_review import account, seed

from ogy.mcp_server import build_v3
from ogy.v3 import cli
from ogy.v3.history_events import new_event
from ogy.v3.receipts import locked_review
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch


@pytest.fixture
def answer_verb(monkeypatch):
    """Slice 23/24 has no production verb yet; exercise its dispatcher contract."""
    recorded = []

    class Verb:
        HELP = "Record a test answer"
        BASELINE = False
        RECORDS_ANSWERS = True

        @staticmethod
        def configure(parser):
            parser.add_argument("directory", type=Path)

        @staticmethod
        def normalize(args):
            return None

        @staticmethod
        def static(args):
            return None

        @staticmethod
        def invoke(snapshot, args, baseline):
            data = event("answer", {}, {}, by=args.by)
            if args.by == "agent":
                data["delegated"] = "displayed-grant"
            recorded.append(new_event(data)[1])
            return 0

    monkeypatch.setattr(cli, "MODULES", {**cli.MODULES, "answer": Verb, "reply": Verb})
    return recorded


@pytest.mark.parametrize("verb", ["answer", "reply"])
@pytest.mark.parametrize("by", [None, "agent", "owner"])
def test_answer_verbs_record_only_an_explicit_owner(answer_verb, tmp_path, capsys, verb, by):
    """Given an answer verb, when attribution is omitted, record agent and explain --by owner."""
    assert cli.run([verb, str(tmp_path), *(["--by", by] if by else [])]) == 0
    assert answer_verb[-1].text("by") == (by or "agent")
    assert ("--by owner" in capsys.readouterr().out) is (by is None)


@pytest.mark.parametrize("verb", ["answer", "reply"])
@pytest.mark.parametrize("by", [None, "agent", "owner"])
def test_generated_answer_tools_share_speaker_schema_and_rule(answer_verb, tmp_path, verb, by):
    """Given a generated tool, its by choices, speaker and hint are the CLI's."""

    async def call():
        async with Client(build_v3()) as client:
            tool = next(tool for tool in await client.list_tools() if tool.name == verb)
            choices = tool.inputSchema["properties"]["by"]["anyOf"]
            assert next(branch["enum"] for branch in choices if "enum" in branch) == ["owner", "agent"]
            assert "by" not in tool.inputSchema.get("required", [])
            assert tool.annotations is not None and tool.annotations.readOnlyHint is False
            return await client.call_tool(verb, {"directory": str(tmp_path), **({"by": by} if by else {})})

    result = asyncio.run(call())
    assert not result.is_error
    assert answer_verb[-1].text("by") == (by or "agent")
    assert ("--by owner" in str(result)) is (by is None)


def test_locked_review_requires_an_explicit_speaker(tmp_path):
    """Given a direct writer, omitting by cannot silently record an owner answer."""
    with pytest.raises(TypeError, match="by"):
        signature(locked_review).bind(tmp_path, [], "unseen")


@pytest.mark.parametrize("address", ["decision/policy", "answer/approved"])
def test_show_discloses_recorded_speaker_without_authentication_claim(tmp_path, capsys, address):
    """Given a local owner answer, show names its speaker and weak trust in one line."""
    seed(tmp_path)
    baseline = read_baseline(tmp_path)
    data = account(baseline.snapshot)
    assert save_batch(tmp_path, baseline, {"members": [], "inspection": {}}, events={"approved": data}).can_save
    assert cli.run(["show", address, str(tmp_path)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line for line in lines if "local trust" in line] == ["answer approved: by owner; local trust: weak"]
