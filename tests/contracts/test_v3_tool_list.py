"""The v3 client contract over stdio and repository-pinned HTTP.

Update deliberately with `OGY_UPDATE_SNAPSHOT=1 uv run --frozen --no-sync pytest tests/contracts/test_v3_tool_list.py`,
then review `ogy3.snapshot.json` alongside the adapter change.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from pathlib import Path

import pytest
from fastmcp import Client

from ogy.v3.mcp_server import build_v3

SNAPSHOT = Path(__file__).parent / "ogy3.snapshot.json"
ANNOTATIONS = {"readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"}
READS = {"check", "show", "find", "review"}
WRITES = {"put", "answer"}
# Serialized wire-list bytes, with approximately 25% headroom per surface.
SIZE_BUDGET = {"stdio": 12_500, "http": 10_000}


def live_tools(repo: Path | None = None) -> list[dict]:
    async def listed() -> list[dict]:
        async with Client(build_v3(repo)) as client:
            tools = await client.list_tools()
        return [tool.model_dump(mode="json", by_alias=True, exclude_none=True) for tool in tools]

    return sorted(asyncio.run(listed()), key=lambda tool: tool["name"])


@pytest.fixture(scope="module")
def surfaces(tmp_path_factory: pytest.TempPathFactory) -> dict[str, list[dict]]:
    return {"stdio": live_tools(), "http": live_tools(tmp_path_factory.mktemp("pinned"))}


@pytest.fixture(params=("stdio", "http"))
def tools(request: pytest.FixtureRequest, surfaces: dict[str, list[dict]]) -> list[dict]:
    return surfaces[request.param]


def test_the_tool_lists_are_the_committed_snapshot(surfaces: dict[str, list[dict]]) -> None:
    wire = json.dumps(surfaces, indent=2, sort_keys=True) + "\n"
    if os.environ.get("OGY_UPDATE_SNAPSHOT") == "1":
        SNAPSHOT.write_text(wire)
    assert wire == SNAPSHOT.read_text(), "the tool lists changed: regenerate with OGY_UPDATE_SNAPSHOT=1 and read the diff"


def test_every_tool_has_a_description_and_a_stable_name(tools: list[dict]) -> None:
    for tool in tools:
        assert tool.get("description", "").strip(), tool["name"]
        assert re.fullmatch(r"[a-z][a-z0-9_]{0,127}", tool["name"]), tool["name"]


def test_every_tool_sets_all_four_annotations_on_purpose(tools: list[dict]) -> None:
    for tool in tools:
        assert set(tool["annotations"]) == ANNOTATIONS, tool["name"]
        assert tool["annotations"]["openWorldHint"] is False, tool["name"]


def test_reads_and_writes_have_the_intended_annotations(tools: list[dict]) -> None:
    by_name = {tool["name"]: tool["annotations"] for tool in tools}
    assert set(by_name) == READS | WRITES
    for name, hints in by_name.items():
        reads = name in READS
        assert hints["readOnlyHint"] is reads, name
        assert hints["destructiveHint"] is (not reads), name
        assert hints["idempotentHint"] is reads, name


def test_every_input_schema_is_closed(tools: list[dict]) -> None:
    for tool in tools:
        assert tool["inputSchema"].get("additionalProperties") is False, tool["name"]


def test_pinned_tools_omit_repository_arguments(surfaces: dict[str, list[dict]]) -> None:
    for tool in surfaces["http"]:
        schema = tool["inputSchema"]
        assert not {"repo", "rev"} & schema["properties"].keys(), tool["name"]
        assert not {"repo", "rev"} & set(schema.get("required", [])), tool["name"]
        assert not re.search(r"\b(?:repo|rev)\b", tool["description"]), tool["name"]


def test_the_lists_stay_within_their_size_budgets(surfaces: dict[str, list[dict]]) -> None:
    for surface, listed in surfaces.items():
        assert len(json.dumps(listed).encode("utf-8")) < SIZE_BUDGET[surface], surface
