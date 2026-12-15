"""The grilling round's input is written by `route_items.py grill-input`, and `log` names the classifier picks `--only` dropped."""

import importlib.util
import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from types import ModuleType

PANEL = Path(__file__).resolve().parents[1] / "skills" / "panel"
Json = dict[str, Any]  # pyrefly: ignore[explicit-any]


def _route_items() -> ModuleType:
    spec = importlib.util.spec_from_file_location("panel_route_items_grill", PANEL / "route_items.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ROUTE_ITEMS = _route_items()
ROW = {"finding": "f", "evidence": "e", "risk": "r", "impact": "high", "confidence": "high"}


def _row(item: str, lens: str, move: str) -> Json:
    return {"item": item, "lens": lens, "move": move, **ROW}


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("PANEL_ROUTING_LOG", str(tmp_path / "log.jsonl"))

    def cli(*args, ok=True):
        monkeypatch.setattr("sys.argv", ["route_items.py", *map(str, args)])
        capsys.readouterr()
        code = 0
        try:
            ROUTE_ITEMS.main()
        except SystemExit as exit_:
            code = 1 if isinstance(exit_.code, str) else exit_.code or 0
        out = capsys.readouterr()
        assert (code == 0) == ok, out.out + out.err
        return out.out + out.err

    return cli


def _registry(tmp_path, size):
    reg = json.loads((PANEL / "roles.json").read_text())
    reg["settings"]["batch_size"] = size
    path = tmp_path / "roles.json"
    path.write_text(json.dumps(reg))
    return path


def test_grill_input_keys_every_row_by_its_inventory_or_full_new_id_in_batches(run, tmp_path):
    merged = {
        "items": [
            {"id": "A", "rows": [_row("A", "x", "keep"), _row("A", "y", "cut")], "new": []},
            {"id": "B", "rows": [_row("B", "x", "keep")], "new": []},
            {"id": "C", "rows": [], "new": []},
            {"id": "_new", "rows": [], "new": [_row("new: shelf map", "x", "add")]},
        ]
    }
    path = tmp_path / "merged.json"
    path.write_text(json.dumps(merged))
    written = json.loads(run("grill-input", path, tmp_path, "--roles", _registry(tmp_path, 2)))
    assert [Path(p).name for p in written] == ["input-grill-1.json", "input-grill-2.json"]
    first, second = (json.loads(Path(p).read_text(encoding="utf-8")) for p in written)
    assert set(first) == {"A", "B"}
    assert set(second) == {"new: shelf map"}
    assert [r["lens"] for r in first["A"]] == ["x", "y"]
    assert set(first["A"][0]) >= {"lens", "move", "finding", "evidence", "risk", "impact", "confidence"}
    assert "item" not in first["A"][0]


def test_log_names_the_classifier_picks_that_only_dropped(run, tmp_path):
    inventory = tmp_path / "inventory.jsonl"
    inventory.write_text(json.dumps({"id": "X", "type": "unknown type"}))
    routing = tmp_path / "routing.json"
    routing.write_text(run("route", inventory, "--only", "adversary"))
    classifier = tmp_path / "classifier.json"
    classifier.write_text(json.dumps({"X": {"roles": ["adversary", "requirements-engineer"], "why": "a hook"}}))
    out = run("log", routing, classifier)
    assert "dropped by --only: X/requirements-engineer" in out
    kept = json.loads(routing.read_text())["items"][0]["roles"]
    assert [r["role"] for r in kept] == ["adversary"]
