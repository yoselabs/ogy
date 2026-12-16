"""Call completion and recipient acceptance through the checker CLI."""

import shutil
from pathlib import Path

import any_yaml

from ogy.v3.cli import run
from ogy.v3.model import record_data
from ogy.v3.snapshot import load

FIXTURES = Path(__file__).parent / "fixtures" / "v3"


def test_new_remote_completion_reopens_ready_caller(tmp_path, capsys):
    shutil.copytree(FIXTURES / "delegate-handled" / "entries", tmp_path, dirs_exist_ok=True)
    args = ["check", str(tmp_path), "--ready", "flow/launch"]
    assert run(args) == 0
    capsys.readouterr()
    worker = tmp_path / "flow/worker.yml"
    entry = load(tmp_path).entries["flow/worker"]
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


def test_actor_recipient_has_unknown_success_even_with_failure_and_silence_handlers(tmp_path, capsys):
    shutil.copytree(FIXTURES / "delegate-handled" / "entries", tmp_path, dirs_exist_ok=True)
    launch = tmp_path / "flow/launch.yml"
    launch.write_text(launch.read_text().replace("to: flow/worker", "to: actor/service"))
    assert run(["check", str(tmp_path)]) == 0
    assert "declare known results for actor/service" in capsys.readouterr().out
