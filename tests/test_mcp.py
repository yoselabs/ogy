"""The MCP server offers one tool per `ogy` subcommand and answers like the CLI."""

import argparse
import asyncio
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
lazy from pathlib import Path

import pytest
from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from fastmcp.exceptions import ToolError
from fastmcp.tools import FunctionTool
from tests.v1_fixtures import GOOD
lazy from fastmcp import FastMCP

from ogy import cli, entry
from ogy.mcp_server import build
from ogy.v3 import cli as v3_cli
from ogy.v3 import mcp_server as v3_server
from ogy.v3.mcp_server import build_v3


def commands() -> set[str]:
    sub = next(a for a in cli.parser()._actions if isinstance(a, argparse._SubParsersAction))
    return set(sub.choices)


def tools(server: FastMCP) -> dict[str, dict]:
    return {tool.name: tool.parameters for tool in asyncio.run(server.list_tools())}


def write_kb(root: Path) -> None:
    for rel, text in GOOD.items():
        (root / "docs/kb" / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / "docs/kb" / rel).write_text(text)


def test_one_tool_per_subcommand() -> None:
    assert set(tools(build())) == commands() - {"mcp", "init", "hook", "agent-hook", "serve"}


def test_every_tool_takes_the_global_options() -> None:
    for name, schema in tools(build()).items():
        assert "kb" not in schema["properties"], name  # the folder is fixed: docs/kb
        assert {"repo", "rev"} <= set(schema["properties"]), name


def test_positionals_are_required() -> None:
    schema = tools(build())["diff"]
    assert {"before", "after"} <= set(schema["required"])
    assert "required" not in tools(build())["check"] or not tools(build())["check"]["required"]


def test_check_returns_the_cli_output(tmp_path: Path) -> None:
    write_kb(tmp_path)
    args = {"repo": str(tmp_path), "rev": "."}
    result = asyncio.run(build().call_tool("check", args))
    code, lines = cli.run(["--repo", str(tmp_path), "--rev", ".", "check"], agent=True)  # the tool answers with a table for an agent
    assert result.structured_content == {"exit_code": code, "output": "\n".join(lines)}


def call(name: str, arguments: dict[str, object]) -> str:
    """The message of the tool error a call ends in."""
    with pytest.raises(ToolError) as error:
        asyncio.run(build().call_tool(name, arguments))
    return str(error.value)


def test_exit_codes_2_to_4_are_tool_errors_and_the_server_goes_on(tmp_path: Path) -> None:
    write_kb(tmp_path)
    where = {"repo": str(tmp_path), "rev": "."}
    assert "no entry product/app/nope/x" in call("show", {**where, "address": "product/app/nope/x"})  # 4: not found
    assert "has no flow to draw" in call("diagram", {**where, "address": "product/app/actor/member"})  # 3: refused
    assert "no knowledge-base folder docs/kb/" in call("check", {"repo": str(tmp_path / "nowhere"), "rev": "."})  # 3: refused
    done = asyncio.run(build().call_tool("check", where)).structured_content
    assert done == {"exit_code": cli.OK, "output": "problem\tpath\taddress\tdetail"}


def test_the_reply_tool_requires_its_round() -> None:
    assert "round" in tools(build())["reply"]["required"]


PROTOCOL_VERSION = "2025-11-25"  # the revision this server negotiates; an SDK bump that moves it shows here as a diff


def test_the_negotiated_protocol_version_is_pinned() -> None:
    async def negotiated() -> str:
        async with Client(build()) as client:
            assert client.initialize_result is not None
            return str(client.initialize_result.protocolVersion)

    assert asyncio.run(negotiated()) == PROTOCOL_VERSION


def test_a_client_sees_the_tool_set_and_a_call_round_trips(tmp_path: Path) -> None:
    write_kb(tmp_path)

    async def session() -> tuple[set[str], bool, object]:
        async with Client(build()) as client:
            listed = {tool.name for tool in await client.list_tools()}
            result = await client.call_tool("check", {"repo": str(tmp_path), "rev": "."})
            return listed, result.is_error, result.structured_content

    listed, is_error, structured = asyncio.run(session())
    assert listed == commands() - {"mcp", "init", "hook", "agent-hook", "serve"}
    assert not is_error and structured == {"exit_code": cli.OK, "output": "problem\tpath\taddress\tdetail"}


def test_a_wrong_or_unknown_argument_is_an_error_result_naming_it(tmp_path: Path) -> None:
    write_kb(tmp_path)
    where = {"repo": str(tmp_path), "rev": "."}

    async def bad(arguments: dict[str, object]) -> tuple[bool, str]:
        async with Client(build()) as client:
            result = await client.call_tool("show", arguments, raise_on_error=False)
            return result.is_error, result.content[0].model_dump()["text"]

    wrong_type = asyncio.run(bad({**where, "address": 5}))
    unknown = asyncio.run(bad({**where, "address": "product/app/actor/member", "colour": "red"}))
    assert wrong_type[0] and "address" in wrong_type[1]
    assert unknown[0] and "colour" in unknown[1]


def test_file_inputs_cannot_escape_the_repository(repo, tmp_path_factory):
    """Given a file argument or symlink outside the repo, even stdio refuses before reading it."""
    write_kb(repo)
    outside = tmp_path_factory.mktemp("outside") / "records.yml"
    outside.write_text("this is synthetic outside data\n")
    link = repo / "link.yml"
    link.symlink_to(outside)
    for file in (str(outside), "link.yml", str(Path("..") / outside.relative_to(repo.parent))):
        assert "inside the repository" in call("put", {"repo": str(repo), "file": file})


def test_overlapping_tool_calls_do_not_overlap_stderr_capture(monkeypatch):
    """Given overlapping tool requests, parser capture is serialized and stderr is restored."""
    entered = threading.Event()
    second = threading.Event()
    release = threading.Event()
    original = sys.stderr

    def run(argv, *, agent):
        if "--removed" in argv:
            second.set()
        else:
            entered.set()
            assert release.wait(5)
        return cli.OK, []

    monkeypatch.setattr(cli, "run", run)
    server = build()
    tool = next(item for item in asyncio.run(server.list_tools()) if item.name == "find")
    assert isinstance(tool, FunctionTool)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(tool.fn)
        assert entered.wait(5)
        later = pool.submit(tool.fn, removed=True)
        try:
            assert not second.wait(0.1)
        finally:
            release.set()
        first.result(timeout=5)
        later.result(timeout=5)
    assert sys.stderr is original


def test_the_v1_server_is_unchanged() -> None:
    assert "put" in {tool.name for tool in asyncio.run(build().list_tools())}


def test_overlapping_v3_calls_do_not_overlap_their_stream_capture(monkeypatch: pytest.MonkeyPatch) -> None:
    """Given a call held mid-capture, a second v3 call and a v1 call wait for it; afterwards every stream is back."""
    out, err = sys.stdout, sys.stderr
    held_in, v3_in, v1_in, release = (threading.Event() for _ in range(4))

    def run_v3(argv: list[str]) -> int:
        if argv[0] == "show":
            held_in.set()
            assert release.wait(5)
        else:
            v3_in.set()
        sys.stdout.write("held\n" if argv[0] == "show" else "other\n")
        return 0

    def run_v1(argv: list[str], *, agent: bool) -> tuple[int, list[str]]:
        v1_in.set()
        return 0, []

    monkeypatch.setattr(v3_cli, "run", run_v3)
    monkeypatch.setattr(cli, "run", run_v1)

    def tool_of(server: FastMCP, name: str) -> FunctionTool:
        found = next(t for t in asyncio.run(server.list_tools()) if t.name == name)
        assert isinstance(found, FunctionTool)
        return found

    show, check, v1_find = tool_of(build_v3(), "show"), tool_of(build_v3(), "check"), tool_of(build(), "find")
    with ThreadPoolExecutor(max_workers=3) as pool:
        first = pool.submit(show.fn, address="flow/x", directory=".")
        assert held_in.wait(5)
        second = pool.submit(check.fn, directory=".")
        third = pool.submit(v1_find.fn)
        try:
            assert not v3_in.wait(0.2) and not v1_in.is_set()  # neither enters while the first holds the capture
        finally:
            release.set()
        assert first.result(timeout=5).output == "held"
        assert second.result(timeout=5).output == "other"
        third.result(timeout=5)
    assert sys.stdout is out and sys.stderr is err


def test_the_console_mcp_command_starts_the_v3_main(monkeypatch: pytest.MonkeyPatch) -> None:
    """Given the console entry, when mcp is requested, then it starts the v3 adapter."""
    started: list[bool] = []

    def legacy() -> None:
        pytest.fail("the console started the v1 MCP server")

    monkeypatch.setattr("ogy.mcp_server.main", legacy)
    monkeypatch.setattr(v3_server, "main", lambda: started.append(True))
    assert entry.main(["mcp"]) == 0
    assert started == [True]


def test_the_old_module_path_still_serves_v3_over_stdio() -> None:
    """Both module paths serve exactly the tools `build_v3` registers."""

    async def names(module: str) -> set[str]:
        async with Client(StdioTransport(sys.executable, ["-m", module])) as client:
            return {tool.name for tool in await client.list_tools()}

    expected = set(tools(build_v3()))
    assert expected
    assert asyncio.run(names("ogy.mcp_server")) == expected
    assert asyncio.run(names("ogy.v3.mcp_server")) == expected
