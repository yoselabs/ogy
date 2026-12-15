"""The v3 client contract over stdio and repository-pinned HTTP.

Update deliberately with `OGY_UPDATE_SNAPSHOT=1 uv run --frozen --no-sync pytest tests/contracts/test_v3_tool_list.py`,
then read the diff of `ogy3.snapshot.json` and rerun without the flag. Update mode always fails.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from pathlib import Path

import pytest
from fastmcp import Client
from tests.contracts.properties import assert_annotations, assert_closed_schemas, assert_descriptions_and_names

from ogy.v3.mcp_server import build_v3

SNAPSHOT = Path(__file__).parent / "ogy3.snapshot.json"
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
    # Adapter usage comes from argparse, whose ANSI output depends on the ambient environment.
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("NO_COLOR", "1")
        patch.setenv("PYTHON_COLORS", "0")
        patch.delenv("FORCE_COLOR", raising=False)
        return {"stdio": live_tools(), "http": live_tools(tmp_path_factory.mktemp("pinned"))}


@pytest.fixture(params=("stdio", "http"))
def tools(request: pytest.FixtureRequest, surfaces: dict[str, list[dict]]) -> list[dict]:
    return surfaces[request.param]


def test_the_tool_lists_are_the_committed_snapshot(surfaces: dict[str, list[dict]]) -> None:
    wire = json.dumps(surfaces, indent=2, sort_keys=True) + "\n"
    if os.environ.get("OGY_UPDATE_SNAPSHOT") == "1":
        SNAPSHOT.write_text(wire)
        pytest.fail("Snapshot updated: read the diff and rerun without OGY_UPDATE_SNAPSHOT")
    assert wire == SNAPSHOT.read_text(), "the tool lists changed: regenerate with OGY_UPDATE_SNAPSHOT=1 and read the diff"


def test_every_tool_has_a_description_and_a_stable_name(tools: list[dict]) -> None:
    assert_descriptions_and_names(tools)


def test_every_tool_sets_all_four_annotations_on_purpose(tools: list[dict]) -> None:
    assert_annotations(tools)


def test_reads_and_writes_have_the_intended_annotations(tools: list[dict]) -> None:
    by_name = {tool["name"]: tool["annotations"] for tool in tools}
    assert set(by_name) == READS | WRITES
    for name, hints in by_name.items():
        reads = name in READS
        assert hints["readOnlyHint"] is reads, name
        assert hints["destructiveHint"] is (not reads), name
        assert hints["idempotentHint"] is reads, name


def test_every_input_schema_is_closed(tools: list[dict]) -> None:
    assert_closed_schemas(tools)


def test_pinned_tools_omit_repository_arguments(surfaces: dict[str, list[dict]]) -> None:
    for tool in surfaces["http"]:
        schema = tool["inputSchema"]
        assert not {"repo", "rev"} & schema["properties"].keys(), tool["name"]
        assert not {"repo", "rev"} & set(schema.get("required", [])), tool["name"]
        assert not re.search(r"\b(?:repo|rev)\b", tool["description"]), tool["name"]


def test_the_lists_stay_within_their_size_budgets(surfaces: dict[str, list[dict]]) -> None:
    for surface, listed in surfaces.items():
        assert len(json.dumps(listed).encode("utf-8")) < SIZE_BUDGET[surface], surface


def test_snapshot_update_writes_then_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An inherited update flag cannot approve the snapshot it just overwrote."""
    monkeypatch.setattr(__name__ + ".SNAPSHOT", tmp_path / "snapshot.json")
    monkeypatch.setenv("OGY_UPDATE_SNAPSHOT", "1")
    with pytest.raises(pytest.fail.Exception, match="read the diff and rerun without OGY_UPDATE_SNAPSHOT"):
        test_the_tool_lists_are_the_committed_snapshot({"stdio": []})
    assert json.loads(SNAPSHOT.read_text()) == {"stdio": []}


def test_snapshot_normal_mode_compares_without_writing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Normal mode accepts matching bytes and refuses changed bytes without rewriting them."""
    monkeypatch.setattr(__name__ + ".SNAPSHOT", tmp_path / "snapshot.json")
    monkeypatch.delenv("OGY_UPDATE_SNAPSHOT", raising=False)
    wire = json.dumps({"stdio": []}, indent=2, sort_keys=True) + "\n"
    SNAPSHOT.write_text(wire)
    test_the_tool_lists_are_the_committed_snapshot({"stdio": []})
    with pytest.raises(AssertionError, match="the tool lists changed"):
        test_the_tool_lists_are_the_committed_snapshot({"stdio": [{"name": "changed"}]})
    assert SNAPSHOT.read_text() == wire
