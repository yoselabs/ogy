"""`ogy mcp`: the `ogy` commands as MCP tools over stdio, one tool per subcommand.

The tools are built from the argparse structure of `ogy.cli.parser()` by shelf's `argparse-mcp`, so a new subcommand appears
here without an edit; its description is the command's own (`init`, `mcp`, `serve`, `hook` and `agent-hook` are no tools).
Each tool calls `ogy.cli.run` in this process, the same operation the CLI uses.
The global options (`--repo`, `--rev`, ...) are inputs of every tool. The result is
the exit code and the output: a table or a record for an agent.

Configure it per repository in `.mcp.json` at the repository root (the server starts in that folder, so `--repo`
defaults to it):

    {
      "mcpServers": {
        "ogy": {"command": "uvx", "args": ["--from", "git+https://github.com/yoselabs/ogy", "ogy", "mcp"]}
      }
    }

Built here: decision software/cli/decision/agent-view-projection.
"""

import contextlib
import io
import re
import threading
from functools import partial, wraps
from pathlib import Path
from typing import Literal, Protocol
lazy from collections.abc import Callable, Sequence

from argparse_mcp import tools_from_parser
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.tools import FunctionTool
from fastmcp.tools.tool_transform import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field

from ogy import cli
from ogy.target import Target
from ogy.v3 import cli as v3_cli
from ogy.verdict import RefusalError
from ogy.writes import reading
lazy from ogy.jsondoc import Json, Record

NO_TOOL = ("mcp", "init", "hook", "agent-hook", "serve")  # server starters, setup and the Git and agent hooks are not tools

# Annotations are hints to the client, all four set: the read tools change nothing; `review` saves a round; `answer` and `reply`
# add agreements; `put`, `remove`, `move` and `migrate` overwrite or rewrite entries; `stamp` writes and deletes
# built lines. Every tool works on one local repository.
WRITES_ADDING = {"review", "answer", "reply"}
WRITES_OVERWRITING = {"put", "remove", "move", "migrate", "stamp"}
_CALL_LOCK = threading.RLock()
HTTP_FORBIDDEN = frozenset({"repo", "rev", "ontology", "file"})


def _guarded(
    fn: Callable[..., object],
    *,
    pinned: bool,
    forbidden: frozenset[str] = HTTP_FORBIDDEN,
    rewrite: Callable[[dict[str, object]], None] | None = None,
) -> Callable[..., object]:
    # object: argparse-mcp owns the generated callable's signature and result model.
    @wraps(fn)
    def call(**values: object) -> object:
        if pinned and any(values.get(field) is not None for field in forbidden):
            names = ", ".join(sorted(forbidden))
            message = f"HTTP tools are pinned; {names} are forbidden"
            raise ToolError(message)
        if pinned and rewrite is not None:
            rewrite(values)
        # argparse-mcp also redirects stderr: serialize the complete dependency call, across server instances.
        with _CALL_LOCK:
            return fn(**values)

    return call


def annotations(name: str) -> ToolAnnotations:
    """The four hints of a tool: read-only (and so idempotent), adding, or overwriting."""
    reads = name not in WRITES_ADDING | WRITES_OVERWRITING
    return ToolAnnotations(
        readOnlyHint=reads,
        destructiveHint=name in WRITES_OVERWRITING,
        idempotentHint=reads or name in {"put", "move", "migrate"},
        openWorldHint=False,
    )


def _run(argv: Sequence[str]) -> cli.Result:
    """The CLI's result; usage errors, refusals and entries not found (exit codes 2 to 4) are tool errors, not output."""
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            code, lines = cli.run(argv, agent=True)  # tables and records for an agent, not lines for a person
    except SystemExit as stop:  # argparse rejected the input
        raise ToolError(err.getvalue().strip() or f"usage error ({stop.code})") from stop
    if code >= cli.USAGE:
        raise ToolError("\n".join(lines))
    return code, lines


def _pinned_run(repo: Path, ontology: str | None, argv: Sequence[str]) -> cli.Result:
    if any(arg.split("=", 1)[0] in {"--repo", "--rev", "--ontology", "--file"} for arg in argv):
        message = "HTTP tools are pinned; repository overrides and file are forbidden"
        raise ToolError(message)
    pinned = ["--repo", str(repo), "--rev", "."]
    if ontology is not None:
        pinned.extend(["--ontology", ontology])
    if argv and argv[0] in (WRITES_OVERWRITING | WRITES_ADDING) - {"review"}:
        return _run([*pinned, *argv])
    try:
        with reading(Target(repo)):
            return _run([*pinned, *argv])
    except RefusalError as error:
        raise ToolError("\n".join(error.lines())) from error


class SpotlightTarget(BaseModel):
    """One entry the owner is pointed at, and the one sentence that says why."""

    model_config = ConfigDict(extra="forbid")
    address: str = Field(description="Full address of an existing entry or part, e.g. product/inspection/decision/some-question")
    says: str = Field(description="One plain sentence: why the owner should look at this entry now")


class SpotlightPort(Protocol):
    """What the board offers the spotlight and sketch tools; the web process owns it, the tools only call it."""

    def show(self, *, title: str, targets: Sequence[tuple[str, str]], session: str) -> dict[str, object]: ...
    def dismiss(self, *, session: str) -> dict[str, object]: ...
    def show_sketch(
        self, *, title: str, records: Sequence[Record], decision: str | None, option: str | None, session: str
    ) -> dict[str, object]: ...
    def dismiss_sketch(self, *, session: str) -> dict[str, object]: ...


SPOTLIGHT_DESCRIPTION = (
    "Point the owner at entries on the open board. `show` takes a title and 1 to 12 ordered targets (address and one sentence each); "
    "the board numbers them, dims the rest and, when the owner is idle, opens the first one (when busy it asks instead). "
    "`dismiss` clears it. A new `show` replaces the previous one. The spotlight lives in memory only: it writes no entry, changes no "
    "inspection version, and is gone when the server stops. Use it to explain a decision or its consequences; "
    "it records no answer. Returns the call's sequence number; an unknown address is refused."
)


def _spotlight_tool(port: SpotlightPort) -> FunctionTool:
    def spotlight(
        action: Literal["show", "dismiss"],
        title: str = "",
        targets: list[SpotlightTarget] | None = None,
        session: str = "agent",
    ) -> dict[str, object]:
        try:
            if action == "dismiss":
                return port.dismiss(session=session)
            return port.show(title=title, targets=[(item.address, item.says) for item in targets or []], session=session)
        except RefusalError as error:
            raise ToolError("\n".join(error.lines())) from error

    hints = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=False)
    return FunctionTool.from_function(spotlight, name="spotlight", description=SPOTLIGHT_DESCRIPTION, annotations=hints)


SKETCH_DESCRIPTION = (
    "Show the owner what does not exist yet. `show` takes a title and 1 to 40 `records` in the `put` format (an `address` and the "
    "kind's fields; parents before their parts or in the same call); the board draws the new entries in the sketch treatment "
    "(dashed, hatched, labelled sketch, no status colours) with the flow renderer and lists what they would touch, from the impact "
    "operation. A record whose address, kind or fields `put` would refuse is refused with its reasons; the whole-knowledge-base "
    "checks of a write are not run, so a sketch may be unfinished. To offer Keep, name an existing `decision` and its `option` key; "
    "the owner then opens that option's answer form on the board; Keep writes nothing itself, and the answer is the owner's. "
    "`dismiss` clears the sketch. The sketch is applied to a throwaway copy: it writes no entry, changes no inspection "
    "version, and is gone when the server stops."
)


def _sketch_tool(port: SpotlightPort) -> FunctionTool:
    def sketch(
        action: Literal["show", "dismiss"],
        *,
        title: str = "",
        records: list[Json] | None = None,
        decision: str | None = None,
        option: str | None = None,
        session: str = "agent",
    ) -> dict[str, object]:
        try:
            if action == "dismiss":
                return port.dismiss_sketch(session=session)
            return port.show_sketch(title=title, records=records or [], decision=decision, option=option, session=session)
        except RefusalError as error:
            raise ToolError("\n".join(error.lines())) from error

    hints = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=False)
    return FunctionTool.from_function(sketch, name="sketch", description=SKETCH_DESCRIPTION, annotations=hints)


def build(repo: Path | None = None, *, ontology: str | None = None, spotlight: SpotlightPort | None = None) -> FastMCP:
    """The server: one tool per subcommand of the CLI parser (`argparse-mcp`), each running `ogy.cli.run` in this process.

    With a `spotlight` port (the board process has one) the `spotlight` and `sketch` tools are added; the stdio server has
    no board to point at."""
    top = cli.parser()
    server = FastMCP("ogy", instructions=top.description, strict_input_validation=repo is not None)

    def run(argv: Sequence[str]) -> cli.Result:
        return _run(argv) if repo is None else _pinned_run(repo, ontology, argv)

    for tool in tools_from_parser(top, run, usage=cli.USAGE):
        if tool.name == "reply":  # the round is named over MCP: a bare reply would resolve against whichever round is newest
            tool.parameters["required"] = [*tool.parameters.get("required", []), "round"]
        if tool.name not in NO_TOOL:
            if isinstance(tool, FunctionTool):
                tool.fn = _guarded(tool.fn, pinned=repo is not None)
            if repo is not None:
                for field in HTTP_FORBIDDEN:
                    tool.parameters["properties"].pop(field, None)
                if "required" in tool.parameters:
                    tool.parameters["required"] = [name for name in tool.parameters["required"] if name not in HTTP_FORBIDDEN]
            tool.annotations = annotations(tool.name)
            server.add_tool(tool)
    if spotlight is not None:
        server.add_tool(_spotlight_tool(spotlight))
        server.add_tool(_sketch_tool(spotlight))
    return server


V3_WRITES = {"put"}  # the v3 verbs that change files; check and show (and the verbs still to come that only read) are read-only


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
    at = list(argv).index("--file") + 1
    return [*argv[:at], str(target), *argv[at + 1 :]]


def _run_v3(argv: Sequence[str]) -> cli.Result:
    """The v3 CLI's result: it prints its answer, so the output is caught here; usage, unavailable-repository and not-found
    exits (2 to 4) are tool errors, as in `_run`."""
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = v3_cli.run(_batch_inside(argv))
    except SystemExit as stop:  # argparse rejected the input
        raise ToolError(err.getvalue().strip() or f"usage error ({stop.code})") from stop
    lines = out.getvalue().splitlines()
    if code >= cli.USAGE:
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


def _pinned_run_v3(repo: Path, argv: Sequence[str]) -> cli.Result:
    """A call over HTTP: the repository and the working copy are the server's (`directory` and a batch file are held inside it)."""
    if any(arg.split("=", 1)[0] in {"--repo", "--rev"} for arg in argv):
        message = "HTTP tools are pinned; repo and rev are forbidden"
        raise ToolError(message)
    return _run_v3([argv[0], "--repo", str(repo), "--rev", ".", *argv[1:]])


def build_v3(repo: Path | None = None) -> FastMCP:
    """The phase 5 server, beside `build`: one tool per verb of the v3 parser (`argparse-mcp`), each running `ogy.v3.cli.run` in
    this process, so a verb added to the v3 parser appears here without an edit (bead ogy-4kq5: move to shelf verbs when the shelf
    blockers close). Over stdio a tool names its own repository (`repo`, `rev`), as the v3 CLI does; with a `repo` (HTTP) the
    server is pinned to it, as `build` is: `repo` and `rev` leave every tool and are refused, `directory` and `--file` stay inside."""
    top = v3_cli.parser()
    repo = repo.resolve() if repo is not None else None  # once, so a later change of the working directory moves nothing
    server = FastMCP("ogy3", instructions=top.description, strict_input_validation=repo is not None)

    def run(argv: Sequence[str]) -> cli.Result:
        return _run_v3(argv) if repo is None else _pinned_run_v3(repo, argv)

    for tool in tools_from_parser(top, run, usage=cli.USAGE):
        if isinstance(tool, FunctionTool):
            tool.fn = _guarded(
                tool.fn,
                pinned=repo is not None,
                forbidden=V3_PINNED_FORBIDDEN,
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
    build().run("stdio")


if __name__ == "__main__":  # `python -m ogy.mcp_server`: the v3 server, until `ogy` points at v3 (roadmap phase 4)
    build_v3().run("stdio")
