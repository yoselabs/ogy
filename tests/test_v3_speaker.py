"""The real answer verb shares one speaker policy across CLI, MCP and history."""

import asyncio
from inspect import signature

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError
from tests.test_v3_answers import files
from tests.test_v3_receipts import granted_shop, persist_snapshot

from ogy.v3 import cli, speaker
from ogy.v3.mcp_server import build_v3
from ogy.v3.receipts import locked_review
from ogy.v3.review_cards import review_cards
from ogy.v3.snapshot import load


@pytest.fixture(params=["entries", "facts"])
def reviewed_answer(tmp_path, request):
    root = tmp_path / request.param
    persist_snapshot(root, granted_shop())
    return root, review_cards(load(root), ["decision/policy"]).fingerprint


def recorded_speaker(root):
    snapshot = load(root)
    assert not snapshot.errors
    events = [event for event in snapshot.history.events.values() if event.child("choice").text("decision") == "decision/policy"]
    assert len(events) == 1
    return events[0].text("by")


@pytest.mark.parametrize("by", [None, "agent", "owner"])
def test_answer_records_only_an_explicit_owner(reviewed_answer, capsys, by):
    root, seen = reviewed_answer
    args = ["answer", str(root), "decision/policy", "three", "--seen", seen, "--said", "Use three days."]
    args.extend(["--by", by] if by else [])
    if by != "owner":
        args.extend(["--delegated", "permission"])
    assert cli.run(args) == 0
    assert recorded_speaker(root) == (by or "agent")
    assert (speaker.HINT in capsys.readouterr().out) is (by is None)


@pytest.mark.parametrize("by", [None, "agent", "owner"])
def test_generated_answer_tool_shares_the_real_speaker_surface(reviewed_answer, by):
    root, seen = reviewed_answer

    async def call():
        async with Client(build_v3()) as client:
            tools = await client.list_tools()
            assert "reply" not in {tool.name for tool in tools}
            tool = next(tool for tool in tools if tool.name == "answer")
            choices = tool.inputSchema["properties"]["by"]["anyOf"]
            assert next(branch["enum"] for branch in choices if "enum" in branch) == list(speaker.CHOICES)
            assert "by" not in tool.inputSchema.get("required", [])
            assert tool.annotations is not None and tool.annotations.readOnlyHint is False
            arguments = {"directory": str(root), "decision": "decision/policy", "option": "three", "seen": seen, "said": "Use three days."}
            if by is not None:
                arguments["by"] = by
            if by != "owner":
                arguments["delegated"] = "permission"
            return await client.call_tool("answer", arguments)

    result = asyncio.run(call())
    assert not result.is_error
    assert recorded_speaker(root) == (by or "agent")
    assert (speaker.HINT.strip() in str(result)) is (by is None)


@pytest.mark.parametrize("surface", ["cli", "mcp"])
def test_owner_answer_cannot_claim_delegation(reviewed_answer, capsys, surface):
    root, seen = reviewed_answer
    before = files(root)
    if surface == "cli":
        assert (
            cli.run(
                [
                    "answer",
                    str(root),
                    "decision/policy",
                    "three",
                    "--seen",
                    seen,
                    "--said",
                    "Use three days.",
                    "--by",
                    "owner",
                    "--delegated",
                    "permission",
                ]
            )
            == 3
        )
        assert "owner answers cannot claim delegated authority" in capsys.readouterr().out
    else:

        async def call():
            async with Client(build_v3()) as client:
                with pytest.raises(ToolError, match="owner answers cannot claim delegated authority"):
                    await client.call_tool(
                        "answer",
                        {
                            "directory": str(root),
                            "decision": "decision/policy",
                            "option": "three",
                            "seen": seen,
                            "said": "Use three days.",
                            "by": "owner",
                            "delegated": "permission",
                        },
                    )

        asyncio.run(call())
    assert files(root) == before


def test_locked_review_requires_an_explicit_speaker(tmp_path):
    with pytest.raises(TypeError, match="by"):
        signature(locked_review).bind(tmp_path, [], "unseen")
