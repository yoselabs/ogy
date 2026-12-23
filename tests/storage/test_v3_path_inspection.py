"""Storage metadata distinguishes absence, symlinks and failed inspection."""

import errno
import stat
from pathlib import Path

import pytest

from ogy.storage.path_inspection import InspectionError, inspect_path


@pytest.mark.parametrize("state", ["absent", "file", "directory", "dangling-symlink", "file-symlink"])
@pytest.mark.parametrize("follow", [False, True])
def test_explicit_classification_preserves_link_and_absence_semantics(tmp_path, state, *, follow):
    target = tmp_path / "target"
    path = tmp_path / "path"
    if state == "file":
        path.touch()
    elif state == "directory":
        path.mkdir()
    elif state.endswith("symlink"):
        if state == "file-symlink":
            target.touch()
        path.symlink_to(target)
    if state == "dangling-symlink" and follow:
        with pytest.raises(InspectionError, match="cannot be inspected"):
            inspect_path(path)
    else:
        metadata = inspect_path(path, follow_symlinks=follow)
        assert (metadata is None) is (state == "absent")
        if metadata is not None:
            assert stat.S_ISLNK(metadata.st_mode) is (state.endswith("symlink") and not follow)
            assert stat.S_ISDIR(metadata.st_mode) is (state == "directory")


@pytest.mark.parametrize("failure", [errno.EIO, errno.EACCES])
@pytest.mark.parametrize("operation", ["stat", "confirmation", "nofollow"])
def test_inspection_errors_never_become_absence(tmp_path, monkeypatch, failure, operation):
    path = tmp_path / "absent"
    cause = OSError(failure, "injected inspection failure")

    def fail(*_args, **_kwargs):
        raise cause

    monkeypatch.setattr(Path, "stat" if operation == "stat" else "lstat", fail)
    with pytest.raises(InspectionError, match="storage inspection failed") as caught:
        inspect_path(path, follow_symlinks=operation != "nofollow")
    assert caught.value.__cause__ is cause
