"""The real answer verb shares one speaker policy across CLI, MCP and history."""

import asyncio
from inspect import signature

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError
from tests.events.test_v3_resolve import merged_fork, resolve, tips
from tests.review.test_v3_receipts import granted_shop, persist_snapshot, shop
from tests.v3_records import files, record_answer

from ogy.adapters import cli
from ogy.adapters.mcp_server import build_v3
from ogy.entries.model import Record, record_data
from ogy.events import speaker
from ogy.events.history_events import read_event, seal_answer
from ogy.review.receipts import locked_review
from ogy.review.review_cards import review_cards
from ogy.storage.snapshot import load


@pytest.fixture
def reviewed_answer(tmp_path):
    root = tmp_path / "entries"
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
            assert tool.inputSchema["properties"]["by"]["enum"] == list(speaker.CHOICES)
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
        assert "owner answers cannot claim delegated authority" in capsys.readouterr().err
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


def answer_as(root, card, option, *flags):
    seen = review_cards(load(root), [card]).fingerprint
    return cli.run(["answer", str(root), card, option, "--seen", seen, "--said", f"Choose {option}.", *flags])


def printed(capsys, *args):
    capsys.readouterr()
    assert cli.run(list(args)) == 0
    return capsys.readouterr().out


def test_two_people_on_one_base_are_shown_by_name(tmp_path, capsys, monkeypatch):
    """ogy-5q3kz: an older unnamed answer stays `owner`; Git's name is the default and --name states another person."""
    root = tmp_path / "entries"
    snapshot = shop()
    for name in ("other", "old"):
        snapshot.add(Record({"kind": "decision", "id": name, "area": "shop", "options": [{"id": "keep"}]}))
    record_answer(snapshot, "decision/old", "keep", identity="unnamed")
    persist_snapshot(root, snapshot)
    old = {path: data for path, data in files(root).items() if "history" in path}

    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "user.name")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "Alice Doe")
    assert answer_as(root, "decision/policy", "three", "--by", "owner") == 0
    assert "Recorded decision/policy by Alice Doe: " in capsys.readouterr().out
    assert answer_as(root, "decision/other", "keep", "--by", "owner", "--name", "Bob Roe") == 0

    readback = printed(capsys, "show", "--view", "readback", str(root))
    assert " Alice Doe: decision/policy -> three" in readback
    assert " Bob Roe: decision/other -> keep" in readback
    for card, who in (("decision/policy", "Alice Doe"), ("decision/other", "Bob Roe"), ("decision/old", "owner")):
        assert f"Agreed by: {who}" in printed(capsys, "review", str(root), "--cards", card)
    assert 'name: "Alice Doe"' in printed(capsys, "review", str(root), "--cards", "decision/policy")
    found = printed(capsys, "find", str(root), "Choose")
    assert "by Alice Doe, event" in found and "by Bob Roe, event" in found
    assert {path: data for path, data in files(root).items() if path in old} == old
    assert not load(root).errors


ROLE_NAMES = ["Agent", "the owner", "Bob Agent", "Alice\nagent", "nobody", "\uff4f\uff57\uff4e\uff45\uff52", "Owner-Smith"]
MALFORMED_NAMES = [
    "owner (postponed)",
    "nobody yet (proposal only)",
    "Bob, agent under delegation abc",
    "x | agreed by: owner",
    "Bob\u200bRoe",
    "123",
    "a" * 101,
]


@pytest.mark.parametrize(
    "case",
    [
        (["--name", "Alice"], "Git Person", "pass --by owner with --name"),
        (["--by", "agent", "--name", "Alice"], "Git Person", "pass --by owner with --name"),
        (["--by", "owner"], "", "set git config user.name or pass --name"),
        (["--by", "owner", "--name", " "], "Git Person", "set git config user.name or pass --name"),
        (["--by", "owner", "--name", "Alice <a@example.invalid>"], "Git Person", "must not be an email address"),
        (["--by", "owner"], "a@example.invalid", "must not be an email address"),
        *((["--by", "owner", "--name", name], "Git Person", "must not read as a role") for name in ROLE_NAMES),
        *((["--by", "owner", "--name", name], "Git Person", "a name is at most 100 letters") for name in MALFORMED_NAMES),
    ],
)
def test_a_name_is_refused_with_its_reason_and_nothing_is_written(reviewed_answer, capsys, monkeypatch, case):
    flags, configured, refusal = case
    root, seen = reviewed_answer
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "user.name")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", configured)
    before = files(root)
    delegated = [] if "owner" in flags else ["--delegated", "permission"]
    args = ["answer", str(root), "decision/policy", "three", "--seen", seen, "--said", "Use three days.", *flags, *delegated]
    assert cli.run(args) == 3
    output = capsys.readouterr()
    assert refusal in output.out + output.err
    assert files(root) == before


def test_an_agent_answer_records_no_name_and_needs_a_grant(reviewed_answer, capsys):
    root, _ = reviewed_answer
    before = files(root)
    assert answer_as(root, "decision/policy", "three") == 3
    assert files(root) == before
    assert answer_as(root, "decision/policy", "three", "--delegated", "permission") == 0
    assert " agent: decision/policy -> three" in printed(capsys, "show", "--view", "readback", str(root))
    events = load(root).history.events.values()
    assert all(not event.has("name") for event in events if event.text("by") == "agent")


def test_a_name_on_an_agents_event_is_not_readable_even_resealed(reviewed_answer):
    """An event that arrives by merge or hand edit, not through the answer verb, is held to the same rule."""
    root, _ = reviewed_answer
    assert answer_as(root, "decision/policy", "three", "--delegated", "permission") == 0
    key, event = next((key, event) for key, event in load(root).history.events.items() if event.text("by") == "agent")
    with pytest.raises(ValueError, match="only a person's answer carries a name"):
        read_event(key, seal_answer(key, {**record_data(event), "name": "Alice Doe"}))


def test_a_resolve_event_can_carry_the_name(tmp_path):
    root = merged_fork(tmp_path, "successors")
    assert resolve(root, tips(load(root))[0]).can_save
    key, event = next((key, event) for key, event in load(root).history.events.items() if event.text("operation") == "resolve")
    named = read_event(key, seal_answer(key, {**record_data(event), "name": "Alice Doe"}))
    assert speaker.display_name(named) == "Alice Doe"
    assert speaker.display_name(event) == "owner"


@pytest.mark.parametrize(
    ("stated", "stored"),
    [
        ("Zoë", "Zoë"),
        ("Zoe\u0308", "Zoë"),
        ("O\u2019Brien", "O\u2019Brien"),
        ("Jean-Luc", "Jean-Luc"),
        ("Денис", "Денис"),
        ("李雷", "李雷"),
        ("J. R. Smith", "J. R. Smith"),
        ("  Bob\u00a0 Roe ", "Bob Roe"),
        ("Agentova 2", "Agentova 2"),
        ("a" * 100, "a" * 100),
    ],
)
def test_a_persons_name_is_stored_normalised(stated, stored):
    assert speaker.person_name("owner", stated, lambda: None) == stored
    speaker.validate_name("owner", stored)


@pytest.mark.parametrize("name", ["Zoe\u0308", "Bob  Roe", " Bob", "the owner"])
def test_a_stored_name_is_held_to_the_same_rule(name):
    with pytest.raises(ValueError, match="a name"):
        speaker.validate_name("owner", name)
