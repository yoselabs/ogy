"""The grilling round's input is written by `route_items.py grill-input`, and `log` names the classifier picks `--only` dropped."""

import importlib.util
import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from types import ModuleType

PANEL = Path(__file__).resolve().parents[2] / "skills" / "panel"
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
        code, said = 0, ""
        try:
            ROUTE_ITEMS.main()
        except SystemExit as exit_:
            said = exit_.code if isinstance(exit_.code, str) else ""
            code = 1 if said else exit_.code or 0
        out = capsys.readouterr()
        assert (code == 0) == ok, out.out + out.err + said
        return out.out + out.err + said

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


def test_grill_input_refuses_a_run_folder_that_already_holds_input_files(run, tmp_path):
    merged = tmp_path / "merged.json"
    merged.write_text(json.dumps({"items": [{"id": "A", "rows": [_row("A", "x", "keep")], "new": []}]}))
    run("grill-input", merged, tmp_path, "--roles", _registry(tmp_path, 2))
    before = (tmp_path / "input-grill-1.json").read_text(encoding="utf-8")
    assert "already holds" in run("grill-input", merged, tmp_path, "--roles", _registry(tmp_path, 1), ok=False)
    assert (tmp_path / "input-grill-1.json").read_text(encoding="utf-8") == before


def test_grill_input_reads_the_batch_size_of_the_registry_the_routing_recorded(run, tmp_path):
    inventory = tmp_path / "inventory.jsonl"
    inventory.write_text("\n".join(json.dumps({"id": i, "type": "field"}) for i in ("X", "Y")))
    routing = tmp_path / "routing.json"
    routing.write_text(run("route", inventory, "--roles", _registry(tmp_path, 1), "--only", "adversary"))
    merged = tmp_path / "merged.json"
    rows = [{"id": i, "rows": [_row(i, "adversary", "stops")], "new": []} for i in ("X", "Y")]
    merged.write_text(json.dumps({"routing": str(routing), "items": rows}))
    assert len(json.loads(run("grill-input", merged, tmp_path))) == 2


def test_grill_input_never_overwrites_a_file_another_run_created_after_the_check(run, tmp_path, monkeypatch):
    merged = tmp_path / "merged.json"
    merged.write_text(json.dumps({"items": [{"id": "A", "rows": [_row("A", "x", "keep")], "new": []}]}))
    other = tmp_path / "input-grill-1.json"
    other.write_text("another run's input", encoding="utf-8")
    monkeypatch.setattr(Path, "glob", lambda *_a, **_k: iter(()))  # the check saw nothing; the file appeared since
    assert "already exists" in run("grill-input", merged, tmp_path, "--roles", _registry(tmp_path, 2), ok=False)
    assert other.read_text(encoding="utf-8") == "another run's input"


def _routed(run, tmp_path, *, merged_routing=True):
    inventory = tmp_path / "inventory.jsonl"
    inventory.write_text("\n".join(json.dumps({"id": i, "type": "field"}) for i in ("X", "Y")))
    registry = _registry(tmp_path, 1)
    routing = tmp_path / "routing.json"
    routing.write_text(run("route", inventory, "--roles", registry, "--only", "adversary"))
    merged = tmp_path / "merged.json"
    rows = [{"id": i, "rows": [_row(i, "adversary", "stops")], "new": []} for i in ("X", "Y")]
    merged.write_text(json.dumps({"routing": str(routing), "items": rows}) if merged_routing else json.dumps({"items": rows}))
    return merged, routing, registry


def test_grill_input_refuses_cleanly_when_the_recorded_routing_is_gone(run, tmp_path):
    merged, routing, registry = _routed(run, tmp_path)
    routing.unlink()
    said = run("grill-input", merged, tmp_path, "--roles", registry, ok=False)
    assert str(routing) in said
    assert "Traceback" not in said
    assert not list(tmp_path.glob("input-grill-*.json"))


def test_grill_input_refuses_cleanly_when_the_recorded_registry_is_gone(run, tmp_path):
    merged, _routing, registry = _routed(run, tmp_path)
    registry.unlink()
    said = run("grill-input", merged, tmp_path, ok=False)
    assert str(registry) in said
    assert "Traceback" not in said
    assert not list(tmp_path.glob("input-grill-*.json"))


def test_grill_input_without_a_recorded_routing_uses_the_roles_option_and_a_readable_recorded_registry_wins(run, tmp_path):
    merged, _routing, registry = _routed(run, tmp_path, merged_routing=False)
    assert len(json.loads(run("grill-input", merged, tmp_path, "--roles", registry))) == 2  # two items, batch size 1
    for stale in tmp_path.glob("input-grill-*.json"):
        stale.unlink()
    merged, _routing, _ = _routed(run, tmp_path)
    (tmp_path / "other").mkdir()
    other = _registry(tmp_path / "other", 5)  # a different explicit registry; the recorded one (size 1) still decides
    assert len(json.loads(run("grill-input", merged, tmp_path, "--roles", other))) == 2  # the recorded size 1 decides; size 5 would give 1


@pytest.mark.parametrize("which", ["routing", "registry"])
def test_grill_input_refuses_cleanly_when_the_recorded_file_is_not_json(run, tmp_path, which):
    merged, routing, registry = _routed(run, tmp_path)
    target = routing if which == "routing" else registry
    target.write_text('{"truncated": ', encoding="utf-8")
    said = run("grill-input", merged, tmp_path, "--roles", registry, ok=False)
    assert str(target) in said
    assert "Traceback" not in said
    assert not list(tmp_path.glob("input-grill-*.json"))
