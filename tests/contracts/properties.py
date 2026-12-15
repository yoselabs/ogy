"""Properties of either tool surface; this helper survives v1 retirement."""

import asyncio
import re

from fastmcp import Client, FastMCP

ANNOTATIONS = {"readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"}


def live_tools(server: FastMCP) -> list[dict]:
    async def listed() -> list[dict]:
        async with Client(server) as client:
            tools = await client.list_tools()
        return [tool.model_dump(mode="json", by_alias=True, exclude_none=True) for tool in tools]

    return sorted(asyncio.run(listed()), key=lambda tool: tool["name"])


def assert_descriptions_and_names(tools: list[dict]) -> None:
    for tool in tools:
        assert tool.get("description", "").strip(), tool["name"]
        assert re.fullmatch(r"[a-z][a-z0-9_]{0,127}", tool["name"]), tool["name"]


def assert_annotations(tools: list[dict]) -> None:
    for tool in tools:
        assert set(tool["annotations"]) == ANNOTATIONS, tool["name"]
        assert tool["annotations"]["openWorldHint"] is False, tool["name"]


def assert_closed_schemas(tools: list[dict]) -> None:
    for tool in tools:
        assert tool["inputSchema"].get("additionalProperties") is False, tool["name"]
