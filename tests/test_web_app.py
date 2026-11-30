"""The TypeScript front end (ui/) ships as package data and is the board at `/`, under the board's own boundary."""

import re
import shutil
from pathlib import Path

from starlette.testclient import TestClient

from ogy.target import Target
from ogy.web.serve import application

LIBRARY = Path(__file__).parent / "fixtures/tool-library"
BUILT = Path(__file__).resolve().parents[1] / "src/ogy/web/static"


def test_the_board_serves_the_built_page_and_assets_with_no_credential(tmp_path):
    """Given the tool library, / and its assets are served as built and reference only same-origin files."""
    shutil.copytree(LIBRARY / "docs/kb", tmp_path / "docs/kb")
    with TestClient(application(Target(tmp_path)), base_url="http://127.0.0.1:8123") as client:
        page = client.get("/")
        assert page.status_code == 200
        assert "content-security-policy" not in page.headers
        assert "<script>" not in page.text
        assert " style=" not in page.text
        assert "importmap" not in page.text
        urls = re.findall(r'(?:src|href)="/(assets/[^"]+)"', page.text)
        assert urls
        for url in urls:
            asset = client.get("/" + url)
            assert asset.status_code == 200
            assert asset.content == (BUILT / url).read_bytes()
        assert not re.search(r"https?://(?!127\.0\.0\.1)", page.text)
        assert client.get("/assets/missing.js").status_code == 404


def test_nothing_is_served_under_the_old_prefixes(tmp_path):
    """Given the one front end at /, the old /app/assets, /js/, /vendor/ and /board.css files are gone, with no redirect."""
    shutil.copytree(LIBRARY / "docs/kb", tmp_path / "docs/kb")
    with TestClient(application(Target(tmp_path)), base_url="http://127.0.0.1:8123") as client:
        for path in ("/app/assets/x.js", "/js/main.js", "/vendor/lit-html.js", "/board.css"):
            response = client.get(path, follow_redirects=False)
            assert response.status_code == 200 and '<div id="app">' in response.text, path  # the page: the router says not found
            assert "location" not in response.headers
