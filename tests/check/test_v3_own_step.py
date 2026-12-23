"""decision/performer-of-ogy-steps: a step with no performer is ogy's own; only its action is required."""

import shutil
from pathlib import Path

from ogy.adapters.cli import run

FIXTURES = Path(__file__).parents[1] / "fixtures" / "v3"
HANDLE_REPORT = "  who: actor/service\n  does: Correlate and deliver report\n"


def launch_without(v3_root, replacement):
    shutil.copytree(FIXTURES / "delegate-handled" / "entries", v3_root, dirs_exist_ok=True)
    launch = v3_root / "flow/launch.yml"
    text = launch.read_text()
    assert HANDLE_REPORT in text
    launch.write_text(text.replace(HANDLE_REPORT, replacement))


def test_a_step_with_an_action_and_no_performer_raises_nothing(v3_root, capsys):
    launch_without(v3_root, "  does: Correlate and deliver report\n")
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 0
    output = capsys.readouterr().out
    assert "step-action" not in output and "handling" not in output and "ready" in output


def test_a_step_with_neither_action_nor_performer_is_still_flagged(v3_root, capsys):
    launch_without(v3_root, "")
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    output = capsys.readouterr().out
    assert "C5c flow/launch#steps/handle-report" in output and "declare the action" in output
    assert "handling" in output


def test_a_performer_without_an_action_is_still_flagged(v3_root, capsys):
    launch_without(v3_root, "  who: actor/service\n")
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 1
    assert "C5c flow/launch#steps/handle-report declare the action" in capsys.readouterr().out
