"""The phase 5 MCP server (`ogy.mcp_server.build_v3`) offers one tool per verb of the v3 parser and answers like the v3 CLI
(bead ogy-4kq5: argparse-mcp over the v3 parsers, beside the v1 server until `ogy` points at v3)."""

import asyncio
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from shutil import copytree
from unittest.mock import ANY

import pytest
from fastmcp import Client, FastMCP
from fastmcp.client.transports import StdioTransport
from fastmcp.exceptions import ToolError
from fastmcp.tools.function_tool import FunctionTool
from tests.conftest import init_repo

from ogy import cli
from ogy.mcp_server import build, build_v3
from ogy.v3 import cli as v3_cli

PET_SHOP = Path(__file__).parents[1] / "tests/fixtures/v3/pet-shop"
VERBS = {"check", "show", "put", "find"}  # the verbs the v3 parser has now; answer and review join it as they are built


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
    assert schemas["show"].get("required", []) == []  # which positional a view needs is the CLI's usage error, not the schema's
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


def test_show_views_are_reachable_as_tool_arguments() -> None:
    answered = call("show", {"view": "schema", "address": "pain"})
    assert answered["exit_code"] == 0
    assert "kind pain" in str(answered["output"])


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


def tree_bytes(root: Path) -> dict[str, bytes]:
    return {str(path.relative_to(root)): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


def test_put_previews_a_valid_change_without_saving(tmp_path: Path) -> None:
    root = copytree(PET_SHOP, tmp_path / "shop")
    batch = tmp_path / "shop" / ".batch" / "batch.json"
    batch.parent.mkdir()
    batch.write_text('[{"address": "parameter/hold", "patch": {"value": 7}}]\n')
    before = tree_bytes(root)
    answered = call("put", {"directory": str(root), "file": str(batch), "preview": True})
    assert answered["exit_code"] == 0
    assert "preview valid" in str(answered["output"])
    assert tree_bytes(root) == before  # contents, not only names


def test_findings_are_a_result_and_a_refused_call_leaves_the_server_answering(tmp_path: Path) -> None:
    root = copytree(PET_SHOP, tmp_path / "shop")

    async def session() -> dict[str, object] | None:
        async with Client(build_v3()) as client:
            with pytest.raises(ToolError):
                await client.call_tool("put", {"directory": str(root), "file": "/nowhere", "preview": True})
            return (await client.call_tool("check", {"directory": str(root), "ready": "flow/missing"})).structured_content

    answered = asyncio.run(session())
    assert answered is not None and answered["exit_code"] == 1
    assert "flow/missing" in str(answered["output"])


def test_exit_two_from_the_dispatcher_and_from_argparse_are_tool_errors(tmp_path: Path) -> None:
    root = copytree(PET_SHOP, tmp_path / "shop")

    async def session() -> None:
        async with Client(build_v3()) as client:
            with pytest.raises(ToolError):  # argparse: an unknown revision flag value type is not needed; a missing positional is
                await client.call_tool("show", {"directory": str(root)})
            with pytest.raises(ToolError):  # argparse: an empty readiness selection
                await client.call_tool("check", {"directory": str(root), "ready": " "})
            assert not (await client.call_tool("check", {"directory": str(root)})).is_error

    asyncio.run(session())


def test_a_batch_file_outside_the_repository_is_refused_before_reading(tmp_path: Path) -> None:
    root = copytree(PET_SHOP, tmp_path / "shop")
    outside = tmp_path / "outside.yml"
    outside.write_text("[]\n")
    link = root / "link.yml"
    link.symlink_to(outside)
    before = tree_bytes(root)

    async def refused(file: str) -> str:
        async with Client(build_v3()) as client:
            with pytest.raises(ToolError) as error:
                await client.call_tool("put", {"directory": str(root), "file": file, "preview": True, "repo": str(root)})
        return str(error.value)

    for file in (str(outside), str(link), str(root / ".." / "outside.yml")):
        assert "inside the repository" in asyncio.run(refused(file))
    assert tree_bytes(root) == before


def test_dispatcher_exits_two_and_three_are_tool_errors_and_the_client_survives(tmp_path: Path) -> None:
    root = copytree(PET_SHOP, tmp_path / "shop")

    async def session() -> None:
        async with Client(build_v3()) as client:
            with pytest.raises(
                ToolError, match="outside repository"
            ):  # the dispatcher's own exit 2: a revision read of a folder Git does not hold
                await client.call_tool("check", {"directory": str(root), "rev": "HEAD"})
            with pytest.raises(ToolError, match="entry directory unavailable"):  # exit 3
                await client.call_tool("check", {"directory": str(tmp_path / "nowhere")})
            assert (await client.call_tool("check", {"directory": str(root)})).structured_content == {"exit_code": 0, "output": ANY}

    asyncio.run(session())


def test_a_relative_batch_name_is_read_inside_the_repository_not_the_working_directory(tmp_path: Path, monkeypatch) -> None:
    root = copytree(PET_SHOP, tmp_path / "shop")
    (root / ".batch").mkdir()
    (root / ".batch" / "batch.json").write_text('[{"address": "parameter/hold", "patch": {"value": 7}}]\n')
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    answered = call("put", {"directory": str(root), "file": ".batch/batch.json", "preview": True})
    assert answered["exit_code"] == 0 and "preview valid" in str(answered["output"])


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


def test_an_explicit_repository_is_the_base_of_a_relative_batch_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Given a repository above the entry directory, a batch name relative to the repository is read, one beside the
    entries is not."""
    (tmp_path / "home").mkdir()
    home = init_repo(tmp_path / "home")
    root = copytree(PET_SHOP, home / "kb")
    (home / "batch.json").write_text('[{"address": "parameter/hold", "patch": {"value": 7}}]\n')
    monkeypatch.chdir(tmp_path)
    given = {"directory": str(root), "repo": str(home), "preview": True}
    answered = call("put", {**given, "file": "batch.json"})
    assert answered["exit_code"] == 0 and "preview valid" in str(answered["output"])

    async def refused() -> None:
        async with Client(build_v3()) as client:
            with pytest.raises(ToolError):  # `repo` is the base, so this name is not found there
                await client.call_tool("put", {**given, "file": "kb/batch.json"})

    asyncio.run(refused())


def test_the_module_serves_v3_over_a_real_stdio_transport(tmp_path: Path) -> None:
    """`python -m ogy.mcp_server` starts the v3 server on stdio; a refused call leaves it answering the next one."""
    root = copytree(PET_SHOP, tmp_path / "shop")

    async def session() -> tuple[set[str], object]:
        async with Client(StdioTransport(sys.executable, ["-m", "ogy.mcp_server"])) as client:
            names = {tool.name for tool in await client.list_tools()}
            with pytest.raises(ToolError, match="not found"):
                await client.call_tool("show", {"address": "flow/no-such-flow", "directory": str(root)})
            return names, (await client.call_tool("check", {"directory": str(root)})).structured_content

    names, answered = asyncio.run(session())
    assert names == VERBS
    assert isinstance(answered, dict) and answered["exit_code"] == 0


def pinned_repo(tmp_path: Path) -> Path:
    """A Git repository holding the pet shop under `kb`, and a second copy of it outside, which a pinned server must not reach."""
    (tmp_path / "home").mkdir()
    home = init_repo(tmp_path / "home")
    copytree(PET_SHOP, home / "kb")
    copytree(PET_SHOP, tmp_path / "other")
    return home


def test_the_pinned_server_offers_every_stdio_tool_without_repo_and_rev(tmp_path: Path) -> None:
    async def scenario() -> None:
        async with Client(build_v3()) as stdio, Client(build_v3(pinned_repo(tmp_path))) as http:
            originals = {tool.name: tool.model_dump() for tool in await stdio.list_tools()}
            for tool in await http.list_tools():
                original = originals.pop(tool.name)
                for field in ("repo", "rev"):
                    original["inputSchema"]["properties"].pop(field, None)
                original["description"] = tool.description  # the usage line is checked on its own, below
                assert tool.model_dump() == original
            assert not originals

    asyncio.run(scenario())


def test_a_pinned_call_cannot_name_another_repository_or_revision_or_leave_it(tmp_path: Path) -> None:
    home = pinned_repo(tmp_path)
    (home / "kb" / "escape").symlink_to(tmp_path / "other")
    (home / ".batch").mkdir()
    (home / ".batch" / "ok.json").write_text('[{"address": "parameter/hold", "patch": {"value": 7}}]\n')
    (tmp_path / "outside.json").write_text("[]\n")

    async def refused(name: str, arguments: dict[str, object], match: str) -> None:
        async with Client(build_v3(home)) as client:
            with pytest.raises(ToolError, match=match):
                await client.call_tool(name, arguments)

    async def scenario() -> None:
        for field, value in (("repo", str(tmp_path / "other")), ("rev", "HEAD")):  # refused by name, even when valid
            await refused("check", {"directory": "kb", field: value}, "pinned|forbidden|Unexpected|Additional")
        for directory in (str(tmp_path / "other"), "../other", "kb/escape"):  # elsewhere, above, and through a symlink
            await refused("check", {"directory": directory}, "directory must stay inside the repository")
            await refused("show", {"address": "flow/x", "directory": directory}, "directory must stay inside the repository")
        for file in (str(tmp_path / "outside.json"), "../outside.json"):
            await refused("put", {"directory": "kb", "file": file, "preview": True}, "file must stay inside the repository")

    asyncio.run(scenario())
    server = build_v3(home)
    previewed = asyncio.run(server.call_tool("put", {"directory": "kb", "file": ".batch/ok.json", "preview": True})).structured_content
    assert previewed is not None and previewed["exit_code"] == 0 and "preview valid" in str(previewed["output"])


def test_a_pinned_directory_may_be_spelled_any_way_inside_the_repository_or_left_out(tmp_path: Path) -> None:
    home = pinned_repo(tmp_path)
    next(path for path in sorted((home / "kb").rglob("*.yml")) if path.parent.name == "term").unlink()  # the pinned copy differs
    server = build_v3(home)

    async def check(directory: str) -> str:
        answered = (await server.call_tool("check", {"directory": directory})).structured_content
        assert answered is not None
        return str(answered["output"])

    async def scenario() -> list[str]:
        return [await check(spelling) for spelling in ("kb", "./kb", "kb/", str(home / "kb"), "kb/../kb")]

    reads = asyncio.run(scenario())
    assert len(set(reads)) == 1  # every spelling reads the same entries
    direct = asyncio.run(build_v3().call_tool("check", {"directory": str(home / "kb")})).structured_content
    outside = asyncio.run(build_v3().call_tool("check", {"directory": str(tmp_path / "other")})).structured_content
    assert direct is not None and outside is not None
    assert reads[0] == direct["output"] != outside["output"]  # the pinned copy's own answer, not the other copy's


def test_a_pinned_server_reads_its_own_working_copy_whatever_the_process_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = pinned_repo(tmp_path)
    flow = next(path for path in sorted((home / "kb").rglob("*.yml")) if path.parent.name == "flow")
    (tmp_path / "other" / "flow" / flow.name).unlink()  # the copy the process runs in no longer holds this flow
    monkeypatch.chdir(tmp_path / "other")
    answered = asyncio.run(build_v3(home).call_tool("show", {"address": f"flow/{flow.stem}", "directory": "kb"})).structured_content
    assert answered is not None and answered["exit_code"] == 0 and flow.stem in str(answered["output"])


def test_a_pinned_show_without_a_directory_reads_the_repository_itself(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "home").mkdir()
    home = init_repo(tmp_path / "home")
    copytree(PET_SHOP, home, dirs_exist_ok=True)  # the entries sit at the top of the repository
    monkeypatch.chdir(tmp_path)
    flow = next(path for path in sorted(home.rglob("*.yml")) if path.parent.name == "flow")
    answered = asyncio.run(build_v3(home).call_tool("show", {"address": f"flow/{flow.stem}"})).structured_content
    assert answered is not None and answered["exit_code"] == 0 and flow.stem in str(answered["output"])


def test_a_relative_repository_is_resolved_once_when_the_server_is_built(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = pinned_repo(tmp_path)
    monkeypatch.chdir(tmp_path)
    server = build_v3(Path("home"))  # relative to the directory the server was started in
    monkeypatch.chdir(tmp_path / "other")  # the process moves on; the pinned repository does not
    answered = asyncio.run(server.call_tool("check", {"directory": "kb"})).structured_content
    assert answered is not None and answered["exit_code"] == 0
    assert home.is_dir()


def test_a_pinned_tool_does_not_describe_repo_or_rev(tmp_path: Path) -> None:
    pinned = {tool.name: tool.description or "" for tool in asyncio.run(build_v3(pinned_repo(tmp_path)).list_tools())}
    stdio = {tool.name: tool.description or "" for tool in asyncio.run(build_v3().list_tools())}
    assert pinned.keys() == stdio.keys()
    for name, description in pinned.items():
        assert "--repo" not in description and "--rev" not in description, name
        assert "[--repo REPO]" in stdio[name] and "[--rev REV]" in stdio[name], name  # stdio still names both
        assert description.startswith(f"usage: ogy3 {name}"), name
        assert description == stdio[name].replace(" [--repo REPO]", "").replace(" [--rev REV]", ""), name  # and nothing else is lost
