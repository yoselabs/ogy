"""The ui/ unit tests read the real documents of the tool library; this keeps those copies equal to what the server sends."""

import json
import os
import shutil
from pathlib import Path

from starlette.testclient import TestClient

from ogy.target import Target
from ogy.web.serve import application

LIBRARY = Path(__file__).parent / "fixtures/tool-library"
FIXTURES = Path(__file__).resolve().parents[1] / "ui/tests/fixtures"
HEADERS = {"X-Ogy-Token": "test-secret"}
REGENERATE = "OGY_UI_FIXTURES"


def _documents(repo: Path) -> dict[str, object]:
    shutil.copytree(LIBRARY, repo, dirs_exist_ok=True)
    with TestClient(application(Target(repo), "test-secret"), base_url="http://127.0.0.1:8123", headers=HEADERS) as client:
        inspection = client.get("/api/inspection").json()
        standing = client.get("/api/standing").json()
    standing["repository"] = "tool-library"
    return {"tool-library.inspection.json": inspection, "tool-library.standing.json": standing}


def test_ui_fixtures_equal_the_documents_the_server_sends(repo):
    """Given the tool library, the committed ui fixtures are the served inspection and standing documents.

    Regenerate with `OGY_UI_FIXTURES=1 just test tests/test_ui_fixtures.py` after a kind or field change.
    """
    documents = _documents(repo)
    for name, document in documents.items():
        path = FIXTURES / name
        if os.environ.get(REGENERATE):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(document, indent=1, sort_keys=True) + "\n")
        assert json.loads(path.read_text()) == document, f"{name} is stale: rerun with {REGENERATE}=1"
