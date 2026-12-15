"""Build v3 setup once per worker; materialize independent, byte-identical test bases."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
lazy from collections.abc import Callable

from tests.test_v3_writer import creates

from ogy.v3.snapshot import base_path
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch


@dataclass(frozen=True)
class StoredPath:
    relative: str
    content: bytes | None
    mode: int


@cache
def template(build: Callable[[Path, str], None], variant: str, layout: str, *, existed: bool) -> tuple[StoredPath, ...]:
    """The image of one build, made where the test would make it: `existed` says whether the destination was already an empty folder."""
    with TemporaryDirectory(prefix="ogy-v3-template-") as temporary:
        root = Path(temporary) / layout
        if existed:
            root.mkdir()
        build(root, variant)
        paths = [root, *sorted(root.rglob("*"))]
        if layout == "entries" and base_path(root).exists():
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
    """Materialise the build's files at `root`. A destination inside a Git repository, or whose parent folder does not exist yet, is
    built for real, as its tests need that context (a bootstrap beside an existing HEAD; one that creates its own parents); an absent
    or an existing empty destination under an existing parent each gets an image built in the same state."""
    if inside_repository(root) or not root.parent.exists():
        build(root, variant)
        return
    original_mode = root.stat().st_mode & 0o7777 if root.exists() else None
    image = template(build, variant, "entries" if root.name == "entries" else "facts", existed=root.exists())
    # The cache holds only frozen records and bytes, never a mutable snapshot or a live directory.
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
