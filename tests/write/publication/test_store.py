from pathlib import Path
from typing import Never

import any_yaml
import pytest
from tests.write.test_v3_writer import creates

from ogy.entries.values import FillValue, Unresolved
from ogy.storage import publication_recovery
from ogy.storage.documents import document_bytes
from ogy.storage.path_inspection import InspectionError
from ogy.storage.records.file_journal import ReloadRefusedError
from ogy.storage.storage import read_baseline
from ogy.write.publication import publish
from ogy.write.writer import save_batch
lazy from ogy.entries.values import Value


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("entries/parameter/duration", {"kind": "parameter", "id": "duration", "area": "work", "value": 3}),
        ("base", {"format": "ogy-v3", "constitution": "area/work"}),
        ("entries/history/events/x", {"operation": "create", "before": {}, "after": {"term/x": "f" * 64}, "where": "unknown"}),
        ("entries/history/content/x", {"kind": "term", "id": "x", "area": "work", "says": "é\u2028"}),
    ],
)
def test_publish_passes_documents_directly_and_preserves_each_record_encoding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, value: Value
) -> None:
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    snapshot = read_baseline(root).snapshot
    path = tmp_path / (name + ".yml")
    unrelated = tmp_path / "entries/parameter/unrelated.yml"
    unrelated.write_bytes(b"[unreadable YAML")
    read_bytes = Path.read_bytes

    def read(target: Path) -> bytes:
        assert target != unrelated
        return read_bytes(target)

    def unexpected_decode(_text: str) -> Never:
        pytest.fail("publish/save decoded a document")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_bytes", read)
        patch.setattr(any_yaml, "load_plain", unexpected_decode)
        assert publish(root, {path: value}, set(), lambda: snapshot) is snapshot
    assert path.read_bytes() == document_bytes(path, value)


@pytest.mark.parametrize("section", ["events", "content"])
def test_publish_refuses_identical_existing_history_before_any_write(tmp_path: Path, section: str) -> None:
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    snapshot = read_baseline(root).snapshot
    history = root / "history" / section / "x.yml"
    value: Value = {"kept": True}
    publish(root, {history: value}, set(), lambda: snapshot)
    target = root / "parameter/duration.yml"
    before = target.read_bytes()

    def unexpected() -> Never:
        pytest.fail("history refusal ran verification")

    with pytest.raises(ReloadRefusedError, match="create-only"):
        publish(root, {target: {"changed": True}, history: value}, set(), unexpected)
    assert target.read_bytes() == before
    assert history.read_bytes() == document_bytes(history, value)


@pytest.mark.parametrize("error", [OSError("unavailable"), InspectionError("uninspectable")])
def test_recovery_wraps_root_inspection_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    calls: list[bool] = []

    def unavailable(_path: Path, **_kwargs: object) -> Path:
        calls.append(True)
        raise error

    with monkeypatch.context() as patch:
        patch.setattr(Path, "resolve", unavailable)
        with pytest.raises(ReloadRefusedError, match=f"publication recovery unavailable for {tmp_path}") as caught:
            publication_recovery.recover_publication(tmp_path)
    assert caught.value.__cause__ is error
    assert calls == [True]


@pytest.mark.parametrize("value", [Unresolved.UNKNOWN, FillValue("duration")])
def test_publish_refuses_nonliteral_domain_values_before_writing(tmp_path: Path, value: Value) -> None:
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    snapshot = read_baseline(root).snapshot
    target = root / "parameter/duration.yml"
    before = target.read_bytes()
    with pytest.raises(ReloadRefusedError, match="literal document"):
        publish(root, {target: {"value": [value]}}, set(), lambda: snapshot)
    assert target.read_bytes() == before
