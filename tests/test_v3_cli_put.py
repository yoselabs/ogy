"""The v3 put verb lives in its own module behind the dispatcher (lane C seam)."""

import pytest

from ogy.v3.cli import run


def test_put_requires_file(capsys):
    """put without --file fails argument parsing."""
    with pytest.raises(SystemExit) as exited:
        run(["put", ".", "--preview"])
    assert exited.value.code == 2
    assert "--file" in capsys.readouterr().err


@pytest.mark.parametrize("revision", [".", "HEAD"])
@pytest.mark.parametrize("spelling", ["absolute", "parent", "symlink"])
def test_selected_preview_refuses_outside_batch(selected_repo, tmp_path, monkeypatch, capsys, *, revision, spelling):
    """ogy-ciho: Preview's batch input obeys the selected repository boundary too."""
    repo, _ = selected_repo
    outside = tmp_path.with_name(tmp_path.name + "-batch.json")
    outside.write_text("[]")
    monkeypatch.chdir(repo)
    path = str(outside) if spelling == "absolute" else f"../{outside.name}"
    if spelling == "symlink":
        (repo / "batch.json").symlink_to(outside)
        path = "batch.json"
    assert run(["put", "entries", "--repo", str(repo), "--rev", revision, "--preview", "--file", path]) == 3
    assert "outside repository" in capsys.readouterr().out
