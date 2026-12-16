"""Literal argv encoding at the v3 tool boundary, compared with the real CLI."""

import asyncio
from pathlib import Path
from shutil import copytree, rmtree

import pytest
from fastmcp.exceptions import ToolError
from tests.conftest import commit, init_repo
from tests.test_mcp_v3 import PET_SHOP, build_v3, pinned_repo, v3_verbs
from tests.test_v3_receipts import persist_snapshot, shop

from ogy.v3 import cli
from ogy.v3.review_cards import review_cards
from ogy.v3.snapshot import load


@pytest.mark.parametrize("pinned", [False, True])
@pytest.mark.parametrize("view", ["context", "readback", "diff"])
@pytest.mark.parametrize("directory", [False, True])
def test_directory_view_address_usage_is_actionable_when_pinned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pinned: bool, view: str, directory: bool
) -> None:
    """ogy-4diy4: HTTP names the directory argument; stdio keeps the CLI positional convention."""
    home = pinned_repo(tmp_path)
    commit(home, "baseline")
    monkeypatch.chdir(home)
    arguments: dict[str, object] = {"view": view, "address": "kb"}
    if view == "diff":
        arguments["against"] = "HEAD"
    if directory:
        arguments["directory"] = "kb"

    async def scenario() -> None:
        server = build_v3(home if pinned else None)
        if pinned or directory:
            message = rf"--view {view} takes a directory only"
            if pinned and not directory:
                message += r".*pass directory instead of address"
            with pytest.raises(ToolError, match=message):
                await server.call_tool("show", arguments)
        else:
            addressed = await server.call_tool("show", arguments)
            by_directory = await server.call_tool("show", {**arguments, "address": None, "directory": "kb"})
            assert addressed.structured_content == by_directory.structured_content
            assert addressed.structured_content is not None and addressed.structured_content["exit_code"] == 0
        corrected = await server.call_tool("show", {**arguments, "address": None, "directory": "kb"})
        assert corrected.structured_content is not None and corrected.structured_content["exit_code"] == 0
        expected = {"context": "glossary:", "readback": "Recorded: 0 answers", "diff": "no differences"}[view]
        assert expected in corrected.structured_content["output"]

    asyncio.run(scenario())


@pytest.mark.parametrize("verb", sorted(v3_verbs()))
@pytest.mark.parametrize("flags", [False, True])
def test_attached_options_and_separator_match_every_verb_cli(tmp_path: Path, capsys, verb: str, flags: bool) -> None:
    """Probe encoding before adopting it: defaults, flags, lists and a real answer all pass through the dispatcher."""
    seed, root = tmp_path / "seed", tmp_path / "base"
    if verb == "answer":
        persist_snapshot(seed / "entries", shop())
    else:
        copytree(PET_SHOP, seed)
    (seed / ".batch.json").write_text('[{"address":"parameter/hold","patch":{"value":7}}]')
    results = []
    for attached in (False, True):
        copytree(seed, root)
        positions = [str(root)]
        options: dict[str, object] = {"rev": "."} if flags else {}
        if verb == "show":
            positions.insert(0, "term/animal")
            if flags:
                options["view"] = "impact"
        elif verb == "find":
            positions.append("hold")
        elif verb == "put":
            options.update(file=str(root / ".batch.json"), preview=flags)
        elif flags and verb in {"review", "check"}:
            options.update({"review": {"cards": ["decision/hold-policy"]}, "check": {"ready": "flow/missing"}}[verb])
        elif verb == "answer":
            positions += ["decision/policy", "three"]
            options.update(seen=review_cards(load(root), ["decision/policy"]).fingerprint, said="Use three days.", by="owner")
            options["pending"] = flags
        encoded = []
        for name, value in options.items():
            if value is True:
                encoded.append(f"--{name}")
            elif value is not False:
                encoded += (
                    [f"--{name}", *value] if isinstance(value, list) else ([f"--{name}={value}"] if attached else [f"--{name}", str(value)])
                )
        argv = [verb, *encoded, "--", *positions] if attached else [verb, *positions, *encoded]
        results.append((cli.run(argv), capsys.readouterr().out))
        rmtree(root)
    assert results[0] == results[1]
    assert results[0][0] in (0, 1, 3)


@pytest.mark.parametrize("pinned", [False, True])
def test_answer_stores_option_looking_said_verbatim(tmp_path: Path, pinned: bool) -> None:
    home = init_repo(tmp_path)
    root = home / "kb"
    persist_snapshot(root / "entries", shop())
    seen = review_cards(load(root), ["decision/policy"]).fingerprint
    arguments: dict[str, object] = {
        "directory": "kb" if pinned else str(root),
        "decision": "decision/policy",
        "option": "three",
        "seen": seen,
        "said": "--pending",
        "by": "owner",
    }
    answered = asyncio.run(build_v3(home if pinned else None).call_tool("answer", arguments)).structured_content
    assert answered is not None and answered["exit_code"] == 0
    events = list(load(root).history.events.values())
    assert len(events) == 1
    assert events[0].text("said") == "--pending"
    assert events[0].text("condition") == "effective"


@pytest.mark.parametrize("pinned", [False, True])
def test_literal_delimiter_address_is_read_as_the_address(tmp_path: Path, monkeypatch, pinned: bool) -> None:
    home = pinned_repo(tmp_path)
    (home / "kb").rename(home / "pain")
    monkeypatch.chdir(home)
    observed = []
    original = cli.MODULES["show"].invoke

    def observe(snapshot, args, baseline=None):
        observed.append((args.address, args.directory))
        return original(snapshot, args, baseline)

    monkeypatch.setattr(cli.MODULES["show"], "invoke", observe)
    with pytest.raises(ToolError, match="not found: --"):
        asyncio.run(build_v3(home if pinned else None).call_tool("show", {"address": "--", "directory": "pain"}))
    assert observed == [("--", home / "pain" if pinned else Path("pain"))]


@pytest.mark.parametrize("pinned", [False, True])
def test_append_options_repeat_attached_literal_values(tmp_path: Path, monkeypatch, pinned: bool) -> None:
    home = pinned_repo(tmp_path)
    original = cli.parser

    def parser(**options):
        top = original(**options)
        choices = next(action.choices for action in top._actions if action.dest == "command")
        assert isinstance(choices, dict)
        choices["review"].add_argument("--label", action="append")
        return top

    monkeypatch.setattr(cli, "parser", parser)
    observed = []
    invoke = cli.MODULES["review"].invoke

    def observe(snapshot, args, baseline=None):
        observed.append(args.label)
        return invoke(snapshot, args, baseline)

    monkeypatch.setattr(cli.MODULES["review"], "invoke", observe)
    arguments = {"directory": "kb" if pinned else str(home / "kb"), "label": ["--", "--pending"]}
    answered = asyncio.run(build_v3(home if pinned else None).call_tool("review", arguments)).structured_content
    assert answered is not None and answered["exit_code"] == 0
    assert observed == [["--", "--pending"]]


@pytest.mark.parametrize("pinned", [False, True])
def test_pinned_injection_never_fills_the_address_slot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pinned: bool) -> None:
    """ogy-q5osl: an omitted address is reported by the CLI, not read as the repository the server pins."""
    home = pinned_repo(tmp_path)
    monkeypatch.chdir(home / "kb")

    async def scenario() -> None:
        server = build_v3(home if pinned else None)
        for view, needs in (("entry", "an address"), ("impact", "an address"), ("schema", "a kind or all")):
            with pytest.raises(ToolError) as error:
                await server.call_tool("show", {"view": view})
            assert str(error.value).endswith(f"--view {view} needs {needs}")

    asyncio.run(scenario())


@pytest.mark.parametrize("pinned", [False, True])
@pytest.mark.parametrize(
    ("arguments", "usage"),
    [
        ({"view": "diff", "directory": "kb"}, "--against belongs to --view diff"),
        ({"view": "schema", "directory": "pain"}, "--view schema needs a kind or all"),
        ({"view": "entry", "directory": "kb"}, "--view entry needs an address"),
    ],
)
def test_the_gap_guard_names_the_other_usage_error_too(tmp_path: Path, pinned: bool, arguments: dict[str, object], usage: str) -> None:
    """ogy-q5osl: a refused gap also says what else is wrong with the call as named."""
    home = pinned_repo(tmp_path)

    async def scenario() -> None:
        with pytest.raises(ToolError) as error:
            await build_v3(home if pinned else None).call_tool("show", arguments)
        assert "usage error: omitted positional 'address' before supplied positional 'directory'" in str(error.value)
        assert usage in str(error.value)

    asyncio.run(scenario())


def test_pinned_errors_are_not_rewritten_by_matching_their_text(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """ogy-q5osl: the advice follows from the call, never from words in an address the caller chose."""
    home = pinned_repo(tmp_path)
    monkeypatch.chdir(home)
    address = "--view context takes a directory only"

    async def scenario() -> None:
        with pytest.raises(ToolError) as error:
            await build_v3(home).call_tool("show", {"address": address, "directory": "kb"})
        assert str(error.value).endswith(f"not found: {address}")

    asyncio.run(scenario())
