"""A command reads the base from disk once per process (decision/one-load-per-process; the slow reads are bead ogy-gdoa6)."""

import json
from pathlib import Path
from shutil import copytree

import pytest

from ogy.adapters.cli import run
from ogy.review.review_cards import review_cards
from ogy.storage import snapshot as snapshot_module
from ogy.storage.snapshot import load

POND = Path(__file__).parents[2] / "tests/fixtures/v3/pet-shop/entries"
POLICY = "decision/hold-policy"
# Commands that read the base more than once today; ogy-gdoa6 is the speed fix, and the xfail turns into a failure when it lands.
RELOADS = {
    "answer": "answer reads the base 5 times today (ogy-gdoa6)",
    "put": "put reads the base 4 times today (ogy-gdoa6)",
}


def arguments(command: str, root: Path, tmp_path: Path) -> list[str]:
    if command == "show":
        return ["show", POLICY, str(root)]
    if command == "check":
        return ["check", str(root)]
    if command == "answer":
        seen = review_cards(load(root), [POLICY]).fingerprint
        return ["answer", str(root), POLICY, "long", "--seen", seen, "--said", "Hold five days.", "--by", "owner"]
    batch = tmp_path / "batch.json"
    members = [{"address": "term/leash", "create": {"area": "shop", "says": "A leash.", "avoid": ["lead"]}}]
    batch.write_text(json.dumps({"members": members, "inspection": {"absent": ["term/leash"]}}))
    return ["put", str(root), "--file", str(batch)]


@pytest.mark.parametrize(
    "command",
    [
        "show",
        "check",
        pytest.param("answer", marks=pytest.mark.xfail(reason=RELOADS["answer"], strict=True)),
        pytest.param("put", marks=pytest.mark.xfail(reason=RELOADS["put"], strict=True)),
    ],
)
def test_command_reads_the_base_once(command, tmp_path, monkeypatch, capsys):
    """Given a synthetic base, each command reads the files of the base once, however many snapshots it builds."""
    root = copytree(POND, tmp_path / "shop" / "entries")
    argv = arguments(command, root, tmp_path)
    capsys.readouterr()
    reads: list[int] = []
    original = snapshot_module.snapshot_files

    def counted(*args, **kwargs):
        reads.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(snapshot_module, "snapshot_files", counted)
    assert run(argv) == 0, argv
    assert len(reads) == 1, reads
