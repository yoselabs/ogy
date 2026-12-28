import asyncio
lazy from collections.abc import Mapping

import pytest
from fastmcp import Client, FastMCP
from fastmcp.exceptions import ToolError


async def refused(server: FastMCP, name: str, arguments: Mapping[str, object]) -> str:
    async with Client(server) as client:
        with pytest.raises(ToolError) as error:
            await client.call_tool(name, dict(arguments))
    return str(error.value)


def refusal_of(server: FastMCP, name: str, arguments: Mapping[str, object]) -> str:
    return asyncio.run(refused(server, name, arguments))
