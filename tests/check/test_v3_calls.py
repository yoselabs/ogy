"""Call completion and recipient acceptance through the checker CLI."""

import shutil
from pathlib import Path

import any_yaml

from ogy.adapters.cli import run
from ogy.entries.model import record_data
from ogy.storage.snapshot import load

FIXTURES = Path(__file__).parents[1] / "fixtures" / "v3"


def test_new_remote_completion_reopens_ready_caller(v3_root, capsys):
    shutil.copytree(FIXTURES / "delegate-handled" / "entries", v3_root, dirs_exist_ok=True)
    args = ["check", str(v3_root), "--ready", "flow/launch"]
    assert run(args) == 0
    capsys.readouterr()
    worker = v3_root / "flow/worker.yml"
    entry = load(v3_root).entries["flow/worker"]
    data = record_data(entry)
    steps = data["steps"]
    assert isinstance(steps, list) and isinstance(steps[0], dict)
    outcomes = steps[0]["outcomes"]
    assert isinstance(outcomes, list)
    outcomes.insert(
        0,
        {
            "id": "cancelled",
            "label": "Cancelled",
            "when": {"text": "Cancelled externally"},
            "to": {"complete": "Cancelled report"},
        },
    )
    any_yaml.replace(worker, data)
    assert run(args) == 1
    assert "flow/worker#outcomes/work/cancelled" in capsys.readouterr().out


def test_actor_recipient_has_unknown_success_even_with_failure_and_silence_handlers(v3_root, capsys):
    shutil.copytree(FIXTURES / "delegate-handled" / "entries", v3_root, dirs_exist_ok=True)
    launch = v3_root / "flow/launch.yml"
    launch.write_text(launch.read_text().replace("to: flow/worker", "to: actor/service"))
    assert run(["check", str(v3_root)]) == 0
    assert "declare known results for actor/service" in capsys.readouterr().out
