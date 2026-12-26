"""Fresh agent capture through the real v3 CLI, with one entries layout (ogy-99qb)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import TYPE_CHECKING, cast

import any_yaml
import pytest

from ogy.adapters.cli import run
from ogy.storage.snapshot import base_path
lazy from ogy.entries.model import Value

if TYPE_CHECKING:
    from collections.abc import Callable

FIXTURE = Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries"


def displayed_fingerprint(output: str) -> str:
    match = re.search(r"^Display fingerprint: ([a-f0-9]{64})$", output, re.MULTILINE)
    assert match is not None, output
    return match[1]


def capture_files(root: Path) -> dict[Path, bytes]:
    paths = {path for path in root.rglob("*") if path.is_file()} | {base_path(root)}
    return {path.relative_to(root.parent): path.read_bytes() for path in paths}


@pytest.fixture
def captured_shop(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> tuple[Path, Callable[..., str]]:
    """Save a partial shop and finish capture through put, without installing entries directly."""
    root = tmp_path / "entries"
    batch = tmp_path / "capture.json"

    def command(*args: str, code: int = 0) -> str:
        assert run(args) == code
        captured = capsys.readouterr()
        if code >= 2:  # a refusal speaks on stderr
            assert not captured.out
            return captured.err
        assert not captured.err
        return captured.out

    def put(records: list[dict[str, Value]]) -> str:
        members = []
        for record in records:
            data = dict(record)
            address = f"{data.pop('kind')}/{data.pop('id')}"
            members.append({"address": address, "create": data})
        batch.write_text(json.dumps({"members": members, "inspection": {"absent": [m["address"] for m in members]}}))
        return command("put", str(root), "--file", str(batch))

    records: list[dict[str, Value]] = []
    for path in sorted(FIXTURE.rglob("*.yml")):
        data = any_yaml.load_plain(path.read_text())
        assert isinstance(data, dict)
        records.append(cast("dict[str, Value]", data))
    hold = next(record for record in records if record["kind"] == "parameter")
    hold["value"] = 5
    partial = [record for record in records if record["kind"] in {"area", "parameter"}]
    assert "candidate saved atomically" in put(partial)
    assert "value: 5" in command("show", "parameter/hold", str(root))
    assert_capture_patch(root, batch, command)
    assert "target decision/hold-policy must resolve" in command("check", str(root))  # Missing decision is saved as work left.

    grant: dict[str, Value] = {
        "kind": "decision",
        "id": "capture-grant",
        "area": "shop",
        "says": "May the agent choose the holding period?",
        "because": ["pain/abandoned-reservations"],
        "options": [
            {
                "id": "allow",
                "label": "Agent may choose the holding period.",
                "delegates": {"targets": ["decision/hold-policy"], "when": {"text": "Only this capture run."}},
            },
            {"id": "owner", "label": "Owner chooses the holding period."},
        ],
    }
    assert "candidate saved atomically" in put([record for record in records if record not in partial] + [grant])
    return root, command


def assert_capture_patch(root: Path, batch: Path, command: Callable[..., str]) -> None:
    """A displayed entry fingerprint permits one patch and refuses reuse after meaning changes."""
    shown = command("show", "parameter/hold", str(root))
    match = re.search(r"^Entry fingerprint: ([a-f0-9]{64})$", shown, re.MULTILINE)
    assert match is not None, shown
    seen = match[1]
    patch = {
        "members": [{"address": "parameter/hold", "patch": {"says": "Hold duration in calendar days."}}],
        "inspection": {"targets": [{"address": "parameter/hold", "seen": seen}]},
    }
    batch.write_text(json.dumps(patch), encoding="utf-8")
    assert "candidate saved atomically" in command("put", str(root), "--file", str(batch))
    updated = command("show", "parameter/hold", str(root))
    assert "says: Hold duration in calendar days." in updated
    assert "value: 5" in updated
    assert f"Entry fingerprint: {seen}" not in updated
    before = capture_files(root)
    refused = command("put", str(root), "--file", str(batch), code=3)
    assert "R2" in refused and "inspected target changed or is missing" in refused
    assert capture_files(root) == before


def test_fresh_capture_review_answer_and_readback(captured_shop: tuple[Path, Callable[..., str]]) -> None:
    """Given a partial shop, refuse stale assent, then read back owner and agent answers."""
    root, command = captured_shop
    review = command("review", str(root), "--cards", "decision/hold-policy")
    assert "How long should the shop hold an animal?" in review
    assert "Option short:" in review and "Option long:" in review
    assert "parameter/hold.value: 5 -> 3" in review
    assert "Postponed answers: none" in review
    stale = displayed_fingerprint(review)
    assert "waiting" in command("check", str(root))
    assert "value: 5" in command("show", "parameter/hold", str(root))

    permission = displayed_fingerprint(command("review", str(root), "--cards", "decision/capture-grant"))
    assert "answers saved atomically" in command(
        "answer",
        str(root),
        "decision/capture-grant",
        "allow",
        "--seen",
        permission,
        "--by",
        "owner",
        "--said",
        "Let the agent choose this holding period.",
        "--where",
        "ai:capture/short",
    )
    readback = command("show", "--view", "readback", str(root))
    event = re.search(r"^  event: (\S+)$", readback, re.MULTILINE)
    assert event is not None
    delegated = event[1]
    before = capture_files(root)
    refused = command(
        "answer",
        str(root),
        "decision/hold-policy",
        "short",
        "--seen",
        stale,
        "--by",
        "owner",
        "--said",
        "Use three days.",
        code=3,
    )
    assert "R2" in refused and "review changed; display it again" in refused
    assert capture_files(root) == before

    fresh = displayed_fingerprint(command("review", str(root), "--cards", "decision/hold-policy"))
    assert fresh != stale
    accepted = command(
        "answer",
        str(root),
        "decision/hold-policy",
        "short",
        "--seen",
        fresh,
        "--said",
        "Use three days for this capture.",
        "--where",
        "ai:capture/short",
        "--delegated",
        delegated,
    )
    assert "answers saved atomically" in accepted
    assert "Answer recorded by agent; use --by owner to record a person's answer." in accepted
    assert "value: 3" in command("show", "parameter/hold", str(root))
    assert_capture_handoff(root, command, delegated)


def assert_capture_handoff(root: Path, command: Callable[..., str], delegated: str) -> None:
    """Both live answers survive reloading; built checks are clean and omissions explicit."""
    readback = command("show", "--view", "readback", str(root))
    assert "Recorded today: 2 answers, 0 with a note" in readback
    assert "ogy-test: decision/capture-grant -> allow" in readback
    assert "agent: decision/hold-policy -> short" in readback
    assert "said: Let the agent choose this holding period." in readback
    assert "said: Use three days for this capture." in readback
    assert readback.count("[effective]") == 2
    assert f"delegated: {delegated}" in readback
    clean = command("check", str(root))
    assert "hole: 0, to ask: 0, waiting: 0" in clean
    assert "agent repairs:\n  none" in clean
    ready = command("check", str(root), "--ready", "flow/launch")
    for disclosure in (
        "V1a evidence freshness",
        "V1b selected execution",
        "C2b definition hints",
        "C3a avoided words",
        "C5h route hints",
    ):
        assert f"not checked: {disclosure} (not built)" in ready
