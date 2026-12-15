"""The v3 MCP adapter: generated tools over the independent v3 CLI, served over stdio or pinned to a repository."""

import contextlib
import io
import re
import threading
from functools import partial, wraps
from pathlib import Path
from typing import cast
lazy from argparse import Action, ArgumentParser, Namespace
lazy from collections.abc import Callable, Sequence

from argparse_mcp import Result as ToolResult
from argparse_mcp import tools_from_parser
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.tools import FunctionTool
from fastmcp.tools.tool_transform import ToolAnnotations

from ogy.v3 import cli as v3_cli

type Result = tuple[int, list[str]]
USAGE = 2
# Both adapters redirect process streams; their generated calls must share one lock.
_CALL_LOCK = threading.RLock()


def _same_positionals(actions: Sequence[Action], normalize: Callable[[Namespace], str | None], values: dict[str, object]) -> bool:
    """A gap is harmless only when the CLI normalizes the named and shifted scalar slots identically."""
    positional = [action for action in actions if not action.option_strings]
    if any(action.nargs not in (None, "?") for action in positional):
        return False
    defaults = {action.dest: action.default for action in actions}
    given = {**defaults, **{name: value for name, value in values.items() if value is not None}}
    shifted = {**given, **{action.dest: action.default for action in positional}}
    supplied = [values[action.dest] for action in positional if values.get(action.dest) is not None]
    for action, value in zip(positional, supplied, strict=False):
        shifted[action.dest] = value
    expected, actual = Namespace(**given), Namespace(**shifted)
    for args in (expected, actual):
        for action in positional:
            value = getattr(args, action.dest)
            if value is not None and callable(action.type):
                setattr(args, action.dest, action.type(str(value)))
    if normalize(expected) is not None or normalize(actual) is not None:
        return False
    return all(str(getattr(expected, action.dest)) == str(getattr(actual, action.dest)) for action in positional)


def _argv(parser: ArgumentParser, values: dict[str, object]) -> list[str]:
    """Encode tool data as attached scalar values and delimited positionals, preserving parser order."""
    options: list[str] = []
    positions: list[str] = []
    for action in parser._actions:
        value = values.get(action.dest)
        if value is None or value is False:
            continue
        items = value if isinstance(value, list) else [value]
        if action.nargs == "+" and not items:
            message = f"usage error: '{action.dest}' needs at least one value"
            raise ToolError(message)
        if not action.option_strings:
            positions.extend(str(item) for item in items)
        elif action.nargs == 0:
            options.append(action.option_strings[0])
        elif isinstance(value, list) and action.nargs in ("+", "*"):
            if any(str(item).startswith("-") for item in items):
                message = f"usage error: option '{action.dest}' contains parser syntax"
                raise ToolError(message)
            options.extend([action.option_strings[0], *[str(item) for item in items]])
        else:
            options.extend(f"{action.option_strings[0]}={item}" for item in items)
    return [*options, "--", *positions]


def _guarded(
    fn: Callable[..., object],
    *,
    pinned: bool,
    forbidden: frozenset[str],
    parser: ArgumentParser | None = None,
    normalize: Callable[[Namespace], str | None] | None = None,
    run: Callable[[Sequence[str]], Result] | None = None,
    name: str = "",
    rewrite: Callable[[dict[str, object]], None] | None = None,
) -> Callable[..., object]:
    # object: argparse-mcp owns the generated callable's signature and result model.
    @wraps(fn)
    def call(**values: object) -> object:
        if pinned and any(values.get(field) is not None for field in forbidden):
            names = ", ".join(sorted(forbidden))
            message = f"HTTP tools are pinned; {names} are forbidden"
            raise ToolError(message)
        if parser is not None and normalize is not None:
            omitted = None
            for action in (action for action in parser._actions if not action.option_strings):
                if values.get(action.dest) is None:
                    omitted = omitted or action.dest
                elif omitted is not None:
                    if _same_positionals(parser._actions, normalize, values):
                        break
                    message = f"usage error: omitted positional '{omitted}' before supplied positional '{action.dest}'"
                    raise ToolError(message)
        if pinned and rewrite is not None:
            rewrite(values)
        # CLI calls redirect process streams; serialize across server instances.
        with _CALL_LOCK:
            if parser is not None and run is not None:
                code, lines = run([name, *_argv(parser, values)])
                return ToolResult(exit_code=code, output="\n".join(lines))
            return fn(**values)

    return call


V3_WRITES = {"put"}


def v3_annotations(name: str) -> ToolAnnotations:
    """`put` and verbs declaring RECORDS_ANSWERS write; other v3 tools read."""
    writes = name in V3_WRITES or getattr(v3_cli.MODULES.get(name), "RECORDS_ANSWERS", False)
    return ToolAnnotations(readOnlyHint=not writes, destructiveHint=writes, idempotentHint=not writes, openWorldHint=False)


def _batch_inside(argv: Sequence[str]) -> list[str]:
    """The argv with a batch file made absolute and held inside the repository (`--repo`, else the directory), symlinks resolved,
    as the v1 tools do: a relative name is read against that folder, not the server's working directory; the v3 CLI checks
    containment only when it finds a Git repository."""
    args = v3_cli.parser().parse_args(list(argv))
    batch = getattr(args, "file", None)
    if batch is None:
        return list(argv)
    home = Path(args.repo or args.directory).resolve()
    target = (home / batch).resolve()
    if not target.is_relative_to(home):
        message = "file must stay inside the repository (including symlink targets)"
        raise ToolError(message)
    at = next(index for index, arg in enumerate(argv) if arg == "--file" or arg.startswith("--file="))
    return [*argv[:at], f"--file={target}", *argv[at + (2 if argv[at] == "--file" else 1) :]]


def _run_v3(argv: Sequence[str]) -> Result:
    """The v3 CLI's result: it prints its answer, so the output is caught here; usage, unavailable-repository and not-found
    exits (2 to 4) are tool errors, at the tool boundary."""
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = v3_cli.run(_batch_inside(argv))
    except SystemExit as stop:  # argparse rejected the input
        raise ToolError(err.getvalue().strip() or f"usage error ({stop.code})") from stop
    lines = out.getvalue().splitlines()
    if code >= USAGE:
        raise ToolError("\n".join(lines))
    return code, lines


V3_PINNED_FORBIDDEN = frozenset({"repo", "rev"})


def _pin_directory(home: Path, values: dict[str, object]) -> None:
    """The `directory` of a call over HTTP: read against the repository (the repository itself when absent), and held inside it,
    symlinks resolved. Done on the tool's own values, before argparse-mcp builds the argv."""
    given = values.get("directory")
    directory = (home / str(given)).resolve() if given is not None else home
    if not directory.is_relative_to(home):
        message = "directory must stay inside the repository (including symlink targets)"
        raise ToolError(message)
    values["directory"] = str(directory)


def _pinned_run_v3(repo: Path, argv: Sequence[str]) -> Result:
    """A call over HTTP: the repository and the working copy are the server's (`directory` and a batch file are held inside it)."""
    options = argv[: argv.index("--")] if "--" in argv else argv
    if any(arg.split("=", 1)[0] in {"--repo", "--rev"} for arg in options):
        message = "HTTP tools are pinned; repo and rev are forbidden"
        raise ToolError(message)
    try:
        return _run_v3([argv[0], f"--repo={repo}", "--rev=.", *argv[1:]])
    except ToolError as error:
        # The CLI owns which views take one directory; pinning supplies a second positional.
        if match := re.search(r"--view (\S+) takes a directory only$", str(error)):
            message = f"usage error: view {match[1]} takes a directory, not an address; pass directory"
            raise ToolError(message) from error
        raise


def build_v3(repo: Path | None = None) -> FastMCP:
    """The v3 server: one tool per verb of the v3 parser (`argparse-mcp`), each running `ogy.v3.cli.run` in
    this process, so a verb added to the v3 parser appears here without an edit (bead ogy-4kq5: move to shelf verbs when the shelf
    blockers close). Over stdio a tool names its own repository (`repo`, `rev`), as the v3 CLI does; with a `repo` (HTTP) the
    server is pinned to it, as the v1 server is: `repo` and `rev` leave every tool and are refused, `directory` and `--file` stay inside."""
    top = v3_cli.parser()
    commands = next(action for action in top._actions if action.dest == "command")
    parsers = cast("dict[str, ArgumentParser]", commands.choices)
    repo = repo.resolve() if repo is not None else None  # once, so a later change of the working directory moves nothing
    server = FastMCP("ogy3", instructions=top.description, strict_input_validation=repo is not None)

    def run(argv: Sequence[str]) -> Result:
        return _run_v3(argv) if repo is None else _pinned_run_v3(repo, argv)

    for tool in tools_from_parser(top, run, usage=USAGE):
        if isinstance(tool, FunctionTool):
            tool.fn = _guarded(
                tool.fn,
                pinned=repo is not None,
                forbidden=V3_PINNED_FORBIDDEN,
                parser=parsers[tool.name],
                normalize=v3_cli.MODULES[tool.name].normalize,
                run=run,
                name=tool.name,
                rewrite=partial(_pin_directory, repo) if repo is not None else None,
            )
        if repo is not None:
            for field in V3_PINNED_FORBIDDEN:
                tool.parameters["properties"].pop(field, None)
            tool.description = re.sub(r" ?\[--(?:repo|rev) [A-Z]+\]", "", tool.description or "")  # the usage line names them too
        tool.annotations = v3_annotations(tool.name)
        server.add_tool(tool)
    return server


def main() -> None:
    """Serve the v3 tools over stdio."""
    build_v3().run("stdio")


if __name__ == "__main__":
    main()
