"""The loopback board reads current entries and shares its process with MCP."""

import asyncio
import re
import shutil
from pathlib import Path

import httpx
import pytest
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from starlette.testclient import TestClient
from static_page_check import budget_problems, colour_problems, import_problems, page_problems
from tests.v1_fixtures import write

from ogy import cli
from ogy.inspect import inspect
from ogy.mcp_server import build
from ogy.target import Target
from ogy.web import serve
from ogy.web.serve import application, serving

LIBRARY = Path(__file__).parent / "fixtures/tool-library"
pytestmark = pytest.mark.usefixtures("cached_yaml")
VENDORED = ("assets/vendor-libs.js", "assets/vendor-elk-worker.js", "assets/vendor-grid-worker.js")
STATIC = Path(__file__).resolve().parents[1] / "src/ogy/web/static"
BOARD_ROUTES = ("/", "/icon.svg", *("/" + path.relative_to(STATIC).as_posix() for path in (STATIC / "assets").iterdir()))


@pytest.mark.parametrize("source", [LIBRARY, Path(__file__).resolve().parents[1]], ids=["tool-library", "ogy"])
@pytest.mark.parametrize("ancestor_metadata", [False, True])
def test_every_board_route_answers_and_inspection_equals_the_library_document(tmp_path, source, ancestor_metadata):
    """Given the fixture, health, the page and its assets answer with no credential and inspection equals the library document."""
    if ancestor_metadata:
        (tmp_path / ".git").mkdir()
        tmp_path = tmp_path / "checkout"
        tmp_path.mkdir()
    shutil.copytree(source / "docs/kb", tmp_path / "docs/kb")
    target = Target(tmp_path)
    with TestClient(application(target), base_url="http://127.0.0.1:8123") as client:
        assert client.get("/healthz").json()["ready"] is True
        for route in (*BOARD_ROUTES, "/api/inspection", "/api/version", "/api/standing"):
            assert client.get(route).status_code == 200
        document = inspect(target.read()[1])
        received = client.get("/api/inspection").json()
        document["snapshot"]["version"] = received["snapshot"]["version"]
        assert received == document
        entry = document["entries"][0]
        assert client.get("/api/entry/" + entry["address"]).json() == entry
        assert client.get("/api/entry/missing").status_code == 404
        page = client.get("/")
        assert page.status_code == 200 and '<div id="app">' in page.text
        assert "content-security-policy" not in page.headers
        for route in BOARD_ROUTES[1:]:
            assert client.get(route).status_code == 200
        assert client.get("/assets/missing.js").status_code == 404


def test_a_clean_front_end_path_is_the_page_and_api_stays_json_404(tmp_path):
    """Given a deep path such as /decision/<address>, the page answers; /api, /assets and /mcp paths never become the page."""
    shutil.copytree(LIBRARY / "docs/kb", tmp_path / "docs/kb")
    with TestClient(application(Target(tmp_path)), base_url="http://127.0.0.1:8123") as client:
        for route in ("/review", "/waiting", "/board/lending", "/decision/product/lending/decision/x", "/board/%2A"):
            page = client.get(route)
            assert page.status_code == 200 and '<div id="app">' in page.text, route
            assert page.headers["cache-control"] == "no-store"
        assert client.get("/api/nothing").status_code == 404
        assert "app" not in client.get("/api/nothing").text
        assert client.get("/assets/nothing/else.js").status_code == 404


def test_an_ogy_write_changes_the_next_version_and_inspection(repo):
    """Given a running board, a per-write operation is visible without restarting it."""
    shutil.copytree(LIBRARY, repo, dirs_exist_ok=True)
    target = Target(repo)
    with TestClient(application(target), base_url="http://127.0.0.1:8123") as client:
        before = client.get("/api/version").json()
        record = '{"address":"product/lending/actor/member","says":"A person borrowing tools."}'
        code, lines = write(repo, "put", record)
        assert code == 0, lines
        assert client.get("/api/version").json() != before
        received = client.get("/api/inspection").json()
        expected = inspect(target.read()[1])
        expected["snapshot"]["version"] = received["snapshot"]["version"]
        assert received == expected
        # The page reloads both on the version event: the standing facts it gets are of the inspection's own version.
        assert client.get("/api/standing").json()["version"] == received["snapshot"]["version"]


def test_board_assets_resolve_locally_and_keep_colours_in_the_stylesheet(tmp_path):
    """Given the shipped build, its imports and page references resolve within the package."""
    assert import_problems(STATIC, vendored=VENDORED) == []
    # The page's references are root-absolute (clean URLs: /review and /board/x load the same files); the checker wants relative
    # ones, so what it reports is only that, and each such file must exist.
    problems = page_problems(STATIC)
    assert all(problem.endswith(": not a relative url") for problem in problems), problems
    references = re.findall(r'(?:src|href)="(/[^"]+)"', (STATIC / "index.html").read_text())
    assert references and all((STATIC / ref.lstrip("/")).is_file() for ref in references)
    assert colour_problems(STATIC, next((STATIC / "assets").glob("style-*.css")).relative_to(STATIC).as_posix(), vendored=VENDORED) == []
    authored = tmp_path / "static"
    shutil.copytree(STATIC, authored, ignore=shutil.ignore_patterns("vendor-*.js"))
    assert budget_problems(authored, 130 * 1024) == []


def test_serve_help_never_starts_a_server_and_view_is_absent():
    """Given a help probe, neither the MCP callback nor board callback is invoked."""

    def unexpected(*args, **kwargs):
        pytest.fail("help started a server")

    with pytest.raises(SystemExit) as stop:
        cli.main(["serve", "--help"], serve=unexpected)
    assert stop.value.code == 0
    with pytest.raises(SystemExit):
        cli.run(["view"])


def test_serve_injects_the_worktree_target_and_port(tmp_path):
    """Given command flags, the board starter receives the repository's live worktree."""
    calls = []

    def start(target, *, port):
        calls.append((target, port))

    assert cli.run(["--repo", str(tmp_path), "serve", "--port", "0"], serve=start) == (0, [])
    assert calls == [(Target(tmp_path), 0)]


def test_http_mcp_lists_the_stdio_tools_and_stops_with_its_process_scope(tmp_path):
    """Given one ephemeral loopback server, MCP with no credential lists exactly the stdio tool set."""
    shutil.copytree(LIBRARY, tmp_path, dirs_exist_ok=True)

    async def session():
        async with serving(application(Target(tmp_path))) as url:
            async with httpx.AsyncClient() as browser:
                response = await browser.get(url + "/healthz")
                assert response.json() == {"ready": True}
            transport = StreamableHttpTransport(url + "/mcp/")
            async with Client(transport) as client:
                names = {tool.name for tool in await client.list_tools()}
                result = await client.call_tool("show", {"address": "product/lending/actor/member"})
                assert not result.is_error and "A person who borrows tools." in result.content[0].model_dump()["text"]
            assert names == {tool.name for tool in await build().list_tools()} | {"spotlight", "sketch"}
            assert not names & {"view", "serve"}

    asyncio.run(session())


def test_console_prints_the_plain_bound_url_with_no_credential(monkeypatch, capsys):
    """Given an ephemeral port, the console prints the actual bound loopback URL and nothing secret."""
    monkeypatch.setattr(serve.uvicorn.Server, "run", lambda self, **kw: None)
    serve.main(Target(LIBRARY), port=0)
    assert re.fullmatch(r"ogy board: http://127\.0\.0\.1:\d+/\n", capsys.readouterr().err)


@pytest.mark.parametrize("port", [-1, 65536])
def test_console_reports_service_port_validation_as_an_ogy_refusal(monkeypatch, port):
    """Given an invalid port, the CLI reports the refusal through ogy's normal error result."""
    code, lines = cli.run(["serve", "--port", str(port)], serve=serve.main)
    assert code == cli.REFUSED and lines == ["refused: port must be between 0 and 65535"]
