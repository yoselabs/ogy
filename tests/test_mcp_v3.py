"""The phase 5 MCP server (`ogy.v3.mcp_server.build_v3`) offers one tool per verb of the v3 parser and answers like the v3 CLI
(bead ogy-4kq5: argparse-mcp over the v3 parsers, beside the v1 server until `ogy` points at v3)."""

import asyncio
import sys
from pathlib import Path
from shutil import copytree
from unittest.mock import ANY

import pytest
from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from fastmcp.exceptions import ToolError
from tests.conftest import commit, init_repo

from ogy.v3 import cli as v3_cli
from ogy.v3.mcp_server import build_v3

PET_SHOP = Path(__file__).parents[1] / "tests/fixtures/v3/pet-shop"
VERBS = {"check", "show", "put", "review", "find", "answer"}
pytest_plugins = ("tests.test_v3_show_views",)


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


def test_one_tool_per_v3_verb() -> None:
    assert set(tool_schemas()) == v3_verbs() == VERBS


def test_tools_take_the_repository_and_revision_and_require_their_positionals() -> None:
    schemas = tool_schemas()
    for name, schema in schemas.items():
        assert {"repo", "rev"} <= set(schema["properties"]), name
    assert schemas["show"].get("required", []) == []  # which positional a view needs is the CLI's usage error, not the schema's
    assert set(schemas["put"]["required"]) == {"directory", "file"}


def test_annotations_mark_put_and_answer_as_writing() -> None:
    tools = asyncio.run(build_v3().list_tools())
    assert all(tool.annotations is not None for tool in tools)
    assert {tool.name for tool in tools if tool.annotations and not tool.annotations.readOnlyHint} == {"put", "answer"}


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


@pytest.mark.parametrize("pinned", [False, True])
@pytest.mark.parametrize("view", ["entry", "impact", "schema"])
def test_show_refuses_directory_without_address(tmp_path: Path, pinned: bool, view: str) -> None:
    """ogy-a1co: named positionals must not slide into an omitted earlier slot."""
    home = pinned_repo(tmp_path)

    async def scenario() -> None:
        async with Client(build_v3(home if pinned else None)) as client:
            with pytest.raises(ToolError, match=r"usage.*address.*directory"):
                await client.call_tool("show", {"directory": str(home / "kb"), "view": view})

    asyncio.run(scenario())


@pytest.mark.parametrize("pinned", [False, True])
@pytest.mark.parametrize(
    ("verb", "arguments", "field"),
    [
        ("show", {"view": "schema", "address": "--", "directory": "pain"}, "address"),
        ("show", {"address": "--help"}, "address"),
        ("show", {"address": "-pain"}, "address"),
        ("find", {"directory": ".", "words": ["--", "hold"]}, "words"),
        ("find", {"directory": ".", "words": ["--rev", "HEAD", "hold"]}, "words"),
        ("find", {"directory": ".", "words": ["-h"]}, "words"),
    ],
)
def test_positional_tokens_cannot_become_parser_syntax(
    tmp_path: Path, pinned: bool, verb: str, arguments: dict[str, object], field: str
) -> None:
    async def scenario() -> None:
        async with Client(build_v3(tmp_path if pinned else None)) as client:
            with pytest.raises(ToolError, match=rf"usage error: positional '{field}'.*parser syntax"):
                await client.call_tool(verb, arguments)

    asyncio.run(scenario())


@pytest.mark.parametrize("pinned", [False, True])
@pytest.mark.parametrize("words", [["-"], ["-1"], ["-.5"], ["hold", "-", "hold"]])
def test_positional_dash_data_reaches_cli_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], pinned: bool, words: list[str]
) -> None:
    home = pinned_repo(tmp_path)
    root = home / "kb"
    if pinned:
        root = root.rename(home / "-kb")
    assert v3_cli.run(["find", str(root), "--repo", str(home), "--rev", ".", *words]) == 0
    output = capsys.readouterr().out.rstrip("\n")
    observed: list[tuple[Path, list[str]]] = []
    original = v3_cli.MODULES["find"].invoke

    def observe(snapshot, args, baseline=None):
        observed.append((args.directory, list(args.words)))
        return original(snapshot, args, baseline)

    monkeypatch.setattr(v3_cli.MODULES["find"], "invoke", observe)
    arguments: dict[str, object] = {"directory": "-kb" if pinned else str(root), "words": words}
    if not pinned:
        arguments["repo"] = str(home)
    answered = asyncio.run(build_v3(home if pinned else None).call_tool("find", arguments)).structured_content
    assert answered == {"exit_code": 0, "output": output}
    assert observed == [(root, words)]


@pytest.mark.parametrize("pinned", [False, True])
@pytest.mark.parametrize("cards", [["decision/hold-policy", "--", "kb"], ["x", "--fills", "{}"], ["x", "-h"]])
def test_option_list_items_cannot_become_parser_syntax(tmp_path: Path, pinned: bool, cards: list[str]) -> None:
    home = pinned_repo(tmp_path)
    arguments: dict[str, object] = {"directory": "kb" if pinned else str(home / "kb"), "cards": cards, "fills": "{}"}

    async def scenario() -> None:
        async with Client(build_v3(home if pinned else None)) as client:
            with pytest.raises(ToolError, match=r"usage error: option 'cards'.*parser syntax"):
                await client.call_tool("review", arguments)

    asyncio.run(scenario())


@pytest.mark.parametrize("pinned", [False, True])
@pytest.mark.parametrize("word", ["-1", "-.5"])
def test_negative_number_options_change_token_interpretation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pinned: bool, word: str
) -> None:
    original = v3_cli.parser

    def parser(*, repository=False):
        top = original(repository=repository)
        choices = next(action.choices for action in top._actions if action.dest == "command")
        assert isinstance(choices, dict)
        choices["find"].add_argument("-1", dest="negative_one", action="store_true")
        return top

    monkeypatch.setattr(v3_cli, "parser", parser)

    async def scenario() -> None:
        async with Client(build_v3(tmp_path if pinned else None)) as client:
            with pytest.raises(ToolError, match=r"usage error: positional 'words'.*parser syntax"):
                await client.call_tool("find", {"directory": str(tmp_path), "words": [word]})

    asyncio.run(scenario())


@pytest.mark.parametrize("pinned", [False, True])
@pytest.mark.parametrize(("verb", "field"), [("review", "cards"), ("find", "words")])
def test_explicit_empty_lists_cannot_be_silently_omitted(tmp_path: Path, pinned: bool, verb: str, field: str) -> None:
    async def scenario() -> None:
        async with Client(build_v3(tmp_path if pinned else None)) as client:
            with pytest.raises(ToolError, match=rf"usage error: '{field}' needs at least one value"):
                await client.call_tool(verb, {"directory": str(tmp_path), field: []})

    asyncio.run(scenario())


@pytest.mark.parametrize("pinned", [False, True])
@pytest.mark.parametrize("directory", [False, True])
def test_variable_option_cannot_consume_explicit_or_injected_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pinned: bool, directory: bool
) -> None:
    root = copytree(PET_SHOP, tmp_path / "shop")
    init_repo(root)
    monkeypatch.chdir(tmp_path if pinned else root)
    arguments: dict[str, object] = {"cards": ["decision/hold-policy"]}
    if directory:
        arguments["directory"] = str(root)

    async def scenario() -> None:
        async with Client(build_v3(root if pinned else None)) as client:
            if pinned or directory:
                with pytest.raises(ToolError, match=r"usage error: option 'cards' would consume positional 'directory'"):
                    await client.call_tool("review", arguments)
            else:
                answered = await client.call_tool("review", arguments)
                assert answered.structured_content is not None and answered.structured_content["exit_code"] == 0

    asyncio.run(scenario())


@pytest.mark.parametrize("pinned", [False, True])
def test_a_following_option_stops_variable_option_consumption(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pinned: bool) -> None:
    home = pinned_repo(tmp_path)
    arguments: dict[str, object] = {
        "directory": "kb" if pinned else str(home / "kb"),
        "cards": ["decision/hold-policy"],
        "fills": "{}",
    }
    observed: list[list[str]] = []
    original = v3_cli.MODULES["review"].invoke

    def observe(snapshot, args, baseline=None):
        observed.append(list(args.cards))
        return original(snapshot, args, baseline)

    monkeypatch.setattr(v3_cli.MODULES["review"], "invoke", observe)
    answered = asyncio.run(build_v3(home if pinned else None).call_tool("review", arguments)).structured_content
    assert answered is not None and answered["exit_code"] == 0
    assert "decision/hold-policy" in str(answered["output"])
    assert observed == [["decision/hold-policy"]]


@pytest.mark.parametrize("view", ["context", "readback", "diff"])
@pytest.mark.parametrize("directory", [None, "."])
def test_pinned_directory_only_views_match_cli(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], view: str, directory: str | None
) -> None:
    home = init_repo(tmp_path)
    copytree(PET_SHOP, home, dirs_exist_ok=True)
    commit(home, "baseline")
    hold = home / "parameter/hold.yml"
    hold.write_text(hold.read_text().replace("value: 3", "value: 5"))
    arguments: dict[str, object] = {"view": view}
    extra = ["--against", "HEAD"] if view == "diff" else []
    if extra:
        arguments["against"] = "HEAD"
    if directory is not None:
        arguments["directory"] = directory
    code = v3_cli.run(["show", "--view", view, str(home), "--repo", str(home), *extra])
    expected = capsys.readouterr().out.rstrip("\n")
    assert code == 0
    answered = asyncio.run(build_v3(home).call_tool("show", arguments)).structured_content
    assert answered == {"exit_code": code, "output": expected}
    assert {"context": "glossary:", "readback": "Recorded: 0 answers", "diff": "parameter/hold: value"}[view] in expected


@pytest.mark.parametrize("pinned", [False, True])
@pytest.mark.parametrize("view", ["context", "readback", "diff"])
@pytest.mark.parametrize("spelling", ["kb", "./kb", "kb/", "kb/../kb"])
def test_directory_only_views_accept_the_cli_single_positional_convention(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], pinned: bool, view: str, spelling: str
) -> None:
    home = pinned_repo(tmp_path)
    commit(home, "baseline")
    root = home / "kb"
    extra = ["--against", "HEAD"] if view == "diff" else []
    arguments: dict[str, object] = {"view": view, "directory": spelling if pinned else str(home) + "/" + spelling}
    if extra:
        arguments["against"] = "HEAD"
    if not pinned:
        arguments["repo"] = str(home)
    assert v3_cli.run(["show", "--view", view, str(root), "--repo", str(home), *extra]) == 0
    expected = capsys.readouterr().out.rstrip("\n")
    answered = asyncio.run(build_v3(home if pinned else None).call_tool("show", arguments)).structured_content
    assert answered == {"exit_code": 0, "output": expected}


@pytest.mark.parametrize("pinned", [False, True])
def test_show_trailing_directory_omission_is_valid(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pinned: bool) -> None:
    home = init_repo(tmp_path)
    copytree(PET_SHOP, home, dirs_exist_ok=True)
    monkeypatch.chdir(home)
    answered = asyncio.run(build_v3(home if pinned else None).call_tool("show", {"address": "term/animal"})).structured_content
    assert answered is not None and answered["exit_code"] == 0
    assert "An animal awaiting placement." in str(answered["output"])


@pytest.mark.parametrize(("verb", "pinned"), [("show", False), ("review", False), ("review", True)])
def test_optional_positionals_can_all_be_omitted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, verb: str, pinned: bool) -> None:
    root = copytree(PET_SHOP, tmp_path / "shop")
    init_repo(root)
    monkeypatch.chdir(tmp_path if pinned else root)
    arguments: dict[str, object] = {"view": "context"} if verb == "show" else {}
    answered = asyncio.run(build_v3(root if pinned else None).call_tool(verb, arguments)).structured_content
    assert answered is not None and answered["exit_code"] == 0


@pytest.mark.parametrize("verb", sorted(v3_verbs()))
@pytest.mark.parametrize("pinned", [False, True])
def test_parser_positionals_keep_their_slots(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, verb: str, pinned: bool) -> None:
    """Every verb forwards complete calls and optional prefixes, and refuses interior gaps (ogy-a1co)."""
    parser = v3_cli.parser()
    choices = next(action.choices for action in parser._actions if action.dest == "command")
    assert isinstance(choices, dict)
    sub = choices[verb]
    positionals = [action for action in sub._actions if not action.option_strings]
    arguments: dict[str, object] = {
        action.dest: [action.dest] if action.nargs in ("+", "*") else action.dest
        for action in sub._actions
        if action.required or not action.option_strings
    }
    arguments["directory"] = str(tmp_path)
    captured: list[list[str]] = []

    def run(argv) -> tuple[int, list[str]]:
        captured.append(list(argv))
        return 0, ["forwarded"]

    monkeypatch.setattr("ogy.v3.mcp_server._run_v3", run)

    async def scenario() -> None:
        async with Client(build_v3(tmp_path if pinned else None)) as client:
            complete = await client.call_tool(verb, arguments)
            assert complete.structured_content == {"exit_code": 0, "output": "forwarded"}
            parsed = parser.parse_args(captured[-1])
            for action in positionals:
                assert str(getattr(parsed, action.dest)) == str(arguments[action.dest])
            for index, action in enumerate(positionals):
                if index + 1 < len(positionals):
                    given = {key: value for key, value in arguments.items() if key != action.dest}
                    with pytest.raises(ToolError) as error:
                        await client.call_tool(verb, given)
                    assert action.dest in str(error.value)
                    if not action.required:
                        assert f"supplied positional '{positionals[index + 1].dest}'" in str(error.value)
                if all(later.nargs in ("?", "*") for later in positionals[index:]):
                    given = {key: value for key, value in arguments.items() if key not in {a.dest for a in positionals[index:]}}
                    assert (await client.call_tool(verb, given)).structured_content == {"exit_code": 0, "output": "forwarded"}

    asyncio.run(scenario())


@pytest.mark.parametrize("verb", ["show", "check"])
def test_nested_option_attribution_matches_cli(nested_effect_shop: Path, capsys: pytest.CaptureFixture[str], verb: str) -> None:
    arguments: dict[str, object] = {"directory": str(nested_effect_shop)}
    argv = [verb]
    if verb == "show":
        arguments.update(address="actor/clerk", view="impact")
        argv += ["actor/clerk", "--view", "impact"]
    code = v3_cli.run([*argv, str(nested_effect_shop)])
    output = capsys.readouterr().out.rstrip("\n")
    assert call(verb, arguments) == {"exit_code": code, "output": output}
    if verb == "show":
        references = output.partition("referenced by:")[2]
        assert "decision/hold-policy (options/short.sets.term/animal.facts/contact.source)" in references
        assert "term/animal (" not in references


@pytest.mark.parametrize("verb", ["show", "check"])
def test_effective_and_pending_principle_matches_cli(
    effective_pending_principle_shop: Path, capsys: pytest.CaptureFixture[str], verb: str
) -> None:
    root = effective_pending_principle_shop
    arguments: dict[str, object] = {"directory": str(root)} if verb == "check" else {"address": str(root), "view": "context"}
    code = v3_cli.run([verb, str(root), *(["--view", "context"] if verb == "show" else [])])
    output = capsys.readouterr().out.rstrip("\n")
    assert call(verb, arguments) == {"exit_code": code, "output": output}
    if verb == "show":
        assert "decision/be-kind: Be kind? (Yes.; pending: No.)" in output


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
    """`python -m ogy.v3.mcp_server` starts the v3 server on stdio; a refused call leaves it answering the next one."""
    root = copytree(PET_SHOP, tmp_path / "shop")

    async def session() -> tuple[set[str], object]:
        async with Client(StdioTransport(sys.executable, ["-m", "ogy.v3.mcp_server"])) as client:
            names = {tool.name for tool in await client.list_tools()}
            with pytest.raises(ToolError, match=r"usage.*address.*directory"):
                await client.call_tool("show", {"directory": str(root)})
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
