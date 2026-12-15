"""The phase 5 MCP server (`ogy.mcp_server.build_v3`) offers one tool per verb of the v3 parser and answers like the v3 CLI
(bead ogy-4kq5: argparse-mcp over the v3 parsers, beside the v1 server until `ogy` points at v3)."""

import asyncio
from pathlib import Path
from shutil import copytree

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from ogy.mcp_server import build, build_v3
from ogy.v3 import cli as v3_cli

PET_SHOP = Path(__file__).parents[1] / "tests/fixtures/v3/pet-shop"
VERBS = {"check", "show", "put"}  # the verbs the v3 parser has now; answer, review and find join it as they are built


def tool_schemas() -> dict[str, dict]:
    return {tool.name: tool.parameters for tool in asyncio.run(build_v3().list_tools())}


def call(name: str, arguments: dict[str, object]) -> dict[str, object]:
    """The tool's structured answer: the exit code and the output."""
    answered = asyncio.run(build_v3().call_tool(name, arguments)).structured_content
    assert answered is not None
    return answered


def v3_verbs() -> set[str]:
    choices = next(a.choices for a in v3_cli.parser()._actions if a.dest == "command")
    assert choices is not None
    return set(choices)


def test_one_tool_per_v3_verb_and_the_v1_server_is_unchanged() -> None:
    assert set(tool_schemas()) == v3_verbs() == VERBS
    assert "put" in {tool.name for tool in asyncio.run(build().list_tools())}  # the v1 server still answers beside it


def test_tools_take_the_repository_and_revision_and_require_their_positionals() -> None:
    schemas = tool_schemas()
    for name, schema in schemas.items():
        assert {"repo", "rev"} <= set(schema["properties"]), name
    assert schemas["show"]["required"] == ["address"]
    assert set(schemas["put"]["required"]) == {"directory", "file"}


def test_annotations_mark_only_put_as_writing() -> None:
    tools = asyncio.run(build_v3().list_tools())
    assert all(tool.annotations is not None for tool in tools)
    assert {tool.name for tool in tools if tool.annotations and not tool.annotations.readOnlyHint} == {"put"}


def test_show_answers_like_the_cli(tmp_path: Path) -> None:
    root = copytree(PET_SHOP, tmp_path / "shop")
    entry = next(path for path in sorted(root.rglob("*.yml")) if path.parent != root and path.parent.name == "flow")
    address = f"{entry.parent.name}/{entry.stem}"
    answered = call("show", {"address": address, "directory": str(root)})
    assert answered["exit_code"] == 0
    assert address.split("/")[1] in str(answered["output"])


def test_not_found_and_usage_are_tool_errors_and_the_server_goes_on(tmp_path: Path) -> None:
    root = copytree(PET_SHOP, tmp_path / "shop")

    async def session() -> bool:
        async with Client(build_v3()) as client:
            with pytest.raises(ToolError, match="not found"):
                await client.call_tool("show", {"address": "flow/no-such-flow", "directory": str(root)})
            with pytest.raises(ToolError):
                await client.call_tool("put", {"directory": str(root), "file": str(tmp_path / "missing.yml"), "preview": True})
            return (await client.call_tool("check", {"directory": str(root)})).is_error

    assert not asyncio.run(session())


def test_put_previews_a_batch_without_saving(tmp_path: Path) -> None:
    root = copytree(PET_SHOP, tmp_path / "shop")
    batch = tmp_path / "batch.yml"
    batch.write_text("[]\n")
    before = sorted(str(path) for path in root.rglob("*"))
    answered = call("put", {"directory": str(root), "file": str(batch), "preview": True})
    assert answered["exit_code"] in (0, 1)
    assert sorted(str(path) for path in root.rglob("*")) == before
