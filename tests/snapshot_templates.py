from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
lazy from collections.abc import Callable

from tests.write.test_v3_writer import creates

from ogy.storage.snapshot import base_path
from ogy.storage.storage import read_baseline
from ogy.write.writer import save_batch


@dataclass(frozen=True)
class StoredPath:
    relative: str
    content: bytes | None
    mode: int


@cache
def template(build: Callable[[Path, str], None], variant: str, *, existed: bool) -> tuple[StoredPath, ...]:
    with TemporaryDirectory(prefix="ogy-v3-template-") as temporary:
        root = Path(temporary) / "entries"
        if existed:
            root.mkdir()
        build(root, variant)
        paths = [root, *sorted(root.rglob("*"))]
        if base_path(root).exists():
            paths.append(base_path(root))
        return tuple(
            StoredPath(
                "../base.yml" if path == root.parent / "base.yml" else path.relative_to(root).as_posix(),
                path.read_bytes() if path.is_file() else None,
                path.stat().st_mode & 0o7777,
            )
            for path in paths
        )


def inside_repository(root: Path) -> bool:
    return any((folder / ".git").exists() for folder in root.parents)


def copy_template(root: Path, build: Callable[[Path, str], None], variant: str = "", *, copy_root_mode: bool = False) -> None:
    if inside_repository(root) or not root.parent.exists():
        build(root, variant)
        return
    original_mode = root.stat().st_mode & 0o7777 if root.exists() else None
    image = template(build, variant, existed=root.exists())
    assert all(item.content is None or isinstance(item.content, bytes) for item in image)
    for item in image:
        path = root / item.relative
        if item.content is None:
            path.mkdir(parents=True, exist_ok=True)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(item.content)
        if item.relative != "." or original_mode is None or copy_root_mode:
            path.chmod(item.mode)
    if original_mode is not None and not copy_root_mode:
        assert root.stat().st_mode & 0o7777 == original_mode


def build_bootstrap(root: Path, _variant: str) -> None:
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save


def bootstrap(root: Path) -> None:
    copy_template(root, build_bootstrap)
