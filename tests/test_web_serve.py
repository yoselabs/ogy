"""The board and MCP over loopback: pins, the repository lock and the console. Local only, no authentication."""

import asyncio
import shutil
import socket
from pathlib import Path

import pytest
from fastmcp import Client
from fastmcp.tools import FunctionTool
from starlette.testclient import TestClient

from ogy import cli
from ogy.mcp_server import build
from ogy.target import Target
from ogy.web import serve
from ogy.web.serve import application
from ogy.writes import locked

LIBRARY = Path(__file__).parent / "fixtures/tool-library"
BASE = "http://127.0.0.1:8123"


def test_http_tool_contract_is_stdio_minus_repository_escape_arguments():
    """Given the tool list, HTTP removes only the four escape arguments and refuses each at runtime."""

    async def scenario():
        async with Client(build()) as stdio, Client(build(LIBRARY)) as http:
            originals = {tool.name: tool.model_dump() for tool in await stdio.list_tools()}
            for tool in await http.list_tools():
                original = originals.pop(tool.name)
                for field in ("repo", "rev", "ontology", "file"):
                    original["inputSchema"]["properties"].pop(field, None)
                if "required" in original["inputSchema"]:
                    original["inputSchema"]["required"] = [
                        name for name in original["inputSchema"]["required"] if name not in {"repo", "rev", "ontology", "file"}
                    ]
                assert tool.model_dump() == original
            assert not originals
            for field in ("repo", "rev", "ontology", "file"):
                with pytest.raises(Exception, match=r"pinned|forbidden|not permitted|Unexpected keyword|Additional properties"):
                    await http.call_tool("status", {field: "/outside"})

    asyncio.run(scenario())


def test_read_cannot_observe_a_trial_write(repo):
    """Given a writer holding ogy's lock, the board refuses rather than showing trial bytes."""
    shutil.copytree(LIBRARY, repo, dirs_exist_ok=True)
    target = Target(repo)
    with TestClient(application(target), base_url=BASE) as client:
        before = client.get("/api/version").json()
        path = repo / "docs/kb/product/lending/area.yml"
        original = path.read_text()
        with locked(target, "trial"):
            path.write_text("says: This trial will be refused.\n")
            for route in ("/api/version", "/api/inspection", "/api/entry/product/lending/actor/member"):
                assert client.get(route).status_code == 400
            path.write_text(original)
        assert client.get("/api/version").json() == before


@pytest.mark.parametrize("tool,arguments", [("show", {"address": "product/lending/actor/member"}), ("review", {})])
def test_http_mcp_reads_also_refuse_a_repository_under_trial_write(repo, tool, arguments):
    """Given the same writer lock, MCP must not expose the transient data through another route."""
    shutil.copytree(LIBRARY, repo, dirs_exist_ok=True)

    async def scenario():
        async with Client(build(repo)) as client:
            with locked(Target(repo), "trial"):
                result = await client.call_tool(tool, arguments, raise_on_error=False)
                assert result.is_error
                assert "lock" in result.content[0].model_dump()["text"]

    asyncio.run(scenario())


def test_serve_refuses_revision_instead_of_ignoring_it():
    """Given an explicit historical revision, serve refuses before invoking a starter."""
    calls = []
    code, lines = cli.run(["--rev", "HEAD", "serve"], serve=lambda *a, **kw: calls.append(a))
    assert code == cli.REFUSED and "--rev" in " ".join(lines) and not calls


def test_busy_port_is_a_refusal_with_an_ephemeral_port_hint(monkeypatch):
    """Given a port held by another listener, the console refuses without a traceback."""
    with socket.socket() as held:
        held.bind(("127.0.0.1", 0))
        held.listen()
        code, lines = cli.run(["serve", "--port", str(held.getsockname()[1])], serve=serve.main)
    assert code == cli.REFUSED and "--port 0" in " ".join(lines)


def test_console_disables_uvicorn_identifying_headers(monkeypatch):
    """Given a console server, the transport must not append a Server header."""
    configs = []
    monkeypatch.setattr(serve.uvicorn.Server, "run", lambda self, **kw: configs.append(self.config))
    serve.main(Target(LIBRARY), port=0)
    assert len(configs) == 1 and configs[0].server_header is False


@pytest.mark.parametrize("field", ["repo", "rev", "ontology", "file"])
def test_http_tool_runner_refuses_overrides_even_when_validation_is_bypassed(field):
    """Given direct tool execution, the runner still refuses pin escapes without reading files."""

    async def scenario():
        server = build(LIBRARY)
        tools = {tool.name: tool for tool in await server.list_tools()}
        tool = tools["put"]
        assert isinstance(tool, FunctionTool)
        with pytest.raises(Exception, match=r"pinned|forbidden"):
            tool.fn(**{field: "/synthetic-outside"})

    asyncio.run(scenario())
