"""One loopback process for the current board API and the existing MCP tools. Local only: no authentication.

Built here: decision software/cli/decision/serve-includes-mcp.
Built here: decision software/cli/decision/view-server-substrate.
Built here: decision software/cli/decision/view-frontend-build (it serves the React bundle `just ui::build` makes with pnpm).
Built here: decision software/viewing/decision/frontend-vendored-libraries (the bundle holds pnpm packages; nothing vendored)."""

from __future__ import annotations

import contextlib
import sys
from typing import TYPE_CHECKING

import uvicorn
from async_scope.asgi import ServeError, bind_loopback, serve_asgi
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from ogy.mcp_server import build
from ogy.verdict import RefusalError
from ogy.web import api, sketch, spotlight
from ogy.web.cache import InspectionCache
from ogy.web.spotlight import Spotlight

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Mapping, Sequence

    from starlette.requests import Request

    from ogy.target import Target


def application(target: Target) -> Starlette:
    """Compose the board API and keep MCP's lifespan in the same process."""
    cache = InspectionCache(target)

    def missing(addresses: Sequence[str]) -> list[str]:
        known = {entry["address"] for entry in cache.current()["entries"]}
        return [address for address in addresses if address not in known]

    def sketcher(records: Sequence[Mapping[object, object]], decision: str | None, option: str | None) -> dict[str, object]:
        known = {entry["address"]: entry for entry in cache.current()["entries"] if isinstance(entry["address"], str)}
        return sketch.build(target, known, records, decision=decision, option=option)

    def healthz(_: Request) -> JSONResponse:
        return JSONResponse({"ready": True})

    hub = Spotlight(missing, sketcher)
    mcp = build(target.repo, ontology=target.ontology, spotlight=hub).http_app(path="/mcp/", json_response=True, stateless_http=True)
    return Starlette(
        routes=[Route("/healthz", healthz), *api.routes(target, cache, *spotlight.routes(hub, cache.version)), Mount("/", app=mcp)],
        lifespan=mcp.lifespan,
        exception_handlers={RefusalError: api.refusal},
    )


@contextlib.asynccontextmanager
async def serving(app: Starlette, *, port: int = 0) -> AsyncGenerator[str]:
    """Serve on IPv4 loopback for the body, yielding the bound URL."""
    async with serve_asgi(app, port=port) as url:
        yield url


def main(target: Target, *, port: int = 8765) -> None:
    """Run the board on 127.0.0.1 until a stop signal; uvicorn owns graceful lifespan shutdown."""
    if not 0 <= port <= 65535:
        message = "port must be between 0 and 65535"
        raise RefusalError(message)
    try:
        with bind_loopback(port=port) as sock:
            sys.stderr.write(f"ogy board: http://127.0.0.1:{sock.getsockname()[1]}/\n")
            app = application(target)
            config = uvicorn.Config(app, server_header=False, log_level="warning", access_log=False, timeout_graceful_shutdown=2)
            uvicorn.Server(config).run(sockets=[sock])
    except ServeError as error:
        message = f"{error}; use --port 0 to choose an available port"
        raise RefusalError(message) from error
