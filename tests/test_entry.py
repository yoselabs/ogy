"""The console entry (`ogy`): the v3 CLI, and `ogy mcp` serving the v3 tools."""

import pytest

from ogy import entry


def test_help_names_the_six_verbs(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        entry.main(["--help"])
    assert stopped.value.code == 0
    shown = capsys.readouterr().out
    assert all(verb in shown for verb in ("check", "show", "put", "review", "find", "answer"))


def test_mcp_serves_the_v3_tools(monkeypatch: pytest.MonkeyPatch) -> None:
    served: list[str] = []
    monkeypatch.setattr(entry.mcp_server, "main", lambda: served.append("v3"))
    assert entry.main(["mcp"]) == 0
    assert served == ["v3"]
