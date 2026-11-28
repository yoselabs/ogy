"""The TypeScript front end (ui/) ships as package data and is served at /app/ under the board's own boundary."""

import re
import shutil
from pathlib import Path

from starlette.testclient import TestClient

from ogy.target import Target
from ogy.web.serve import application

LIBRARY = Path(__file__).parent / "fixtures/tool-library"
HEADERS = {"X-Ogy-Token": "test-secret"}
BUILT = Path(__file__).resolve().parents[1] / "src/ogy/web/static/app"


def test_app_requires_auth_and_serves_the_built_page_and_assets_under_the_csp(tmp_path):
    """Given the tool library, /app/ and its assets need the token, carry the CSP and reference only same-origin files."""
    shutil.copytree(LIBRARY / "docs/kb", tmp_path / "docs/kb")
    with TestClient(application(Target(tmp_path), "test-secret"), base_url="http://127.0.0.1:8123") as client:
        assert client.get("/app/").status_code == 401
        assert client.get("/app").status_code == 401
        page = client.get("/app/", headers=HEADERS)
        assert page.status_code == 200
        assert "default-src 'self'" in page.headers["content-security-policy"]
        assert "<script>" not in page.text
        assert " style=" not in page.text
        assert "importmap" not in page.text
        urls = re.findall(r'(?:src|href)="(\./assets/[^"]+)"', page.text)
        assert urls
        for url in urls:
            served = "/app/" + url.removeprefix("./")
            assert client.get(served).status_code == 401
            asset = client.get(served, headers=HEADERS)
            assert asset.status_code == 200
            assert asset.content == (BUILT / url.removeprefix("./")).read_bytes()
        assert not re.search(r"https?://(?!127\.0\.0\.1)", page.text)
        assert client.get("/app/assets/missing.js", headers=HEADERS).status_code == 404
