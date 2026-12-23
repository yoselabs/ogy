"""`python -m ogy mcp` as a client starts it: a real process on stdio, the handshake, the tool list, one call and one bad call."""

import asyncio
import sys
from shutil import copytree
lazy from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from tests.adapters.test_mcp_v3 import PET_SHOP, VERBS

from ogy.adapters.mcp_server import build_v3


def test_the_real_server_lists_its_tools_answers_a_call_and_survives_a_bad_one(tmp_path: Path) -> None:
    root = copytree(PET_SHOP, tmp_path / "shop")
    expected = {tool.name for tool in asyncio.run(build_v3().list_tools())}
    assert expected == VERBS

    async def session() -> None:
        transport = StdioTransport(command=sys.executable, args=["-m", "ogy", "mcp"], cwd=str(tmp_path), keep_alive=False)
        async with Client(transport) as client:
            assert {tool.name for tool in await client.list_tools()} == expected
            done = await client.call_tool("show", {"view": "schema", "address": "pain"})
            assert done.structured_content is not None
            assert done.structured_content["exit_code"] == 0 and "kind pain" in done.structured_content["output"]
            bad = await client.call_tool("show", {"directory": str(root), "address": "flow/no-such-flow"}, raise_on_error=False)
            assert bad.is_error and "not found" in bad.content[0].model_dump()["text"]  # an error result, not a dead transport
            again = await client.call_tool("check", {"directory": str(root)})
            assert not again.is_error and again.structured_content is not None
            assert again.structured_content["exit_code"] == 0  # and the server goes on

    asyncio.run(session())
