from __future__ import annotations

import stat
from collections import OrderedDict
from dataclasses import dataclass
from shutil import rmtree
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


@dataclass(frozen=True)
class RepositoryPath:
    relative: str
    mode: int
    content: bytes | None
    link: str | None = None


@dataclass(frozen=True)
class RepositoryImage:
    paths: tuple[RepositoryPath, ...]

    @classmethod
    def read(cls, root: Path) -> RepositoryImage:
        paths: list[RepositoryPath] = []
        for path in (root, *sorted(root.rglob("*"))):
            mode = path.lstat().st_mode
            relative = path.relative_to(root).as_posix()
            if stat.S_ISLNK(mode):
                paths.append(RepositoryPath(relative, stat.S_IMODE(mode), None, str(path.readlink())))
            elif stat.S_ISDIR(mode):
                paths.append(RepositoryPath(relative, stat.S_IMODE(mode), None))
            else:
                assert stat.S_ISREG(mode), f"repository fixture contains a special file: {path}"
                paths.append(RepositoryPath(relative, stat.S_IMODE(mode), path.read_bytes()))
        return cls(tuple(paths))

    def restore(self, root: Path) -> None:
        assert not root.is_symlink()
        if root.exists():
            for child in root.iterdir():
                if child.is_symlink() or child.is_file():
                    child.unlink()
                else:
                    rmtree(child)
        for item in self.paths:
            path = root / item.relative
            if item.link is not None:
                path.symlink_to(item.link)
            elif item.content is None:
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.write_bytes(item.content)
        for item in reversed(self.paths):
            if item.link is None:
                (root / item.relative).chmod(item.mode)


class PreparedRepositories:
    def __init__(self, capacity: int = 64) -> None:
        self.capacity = capacity
        self.images: OrderedDict[tuple[RepositoryImage, tuple[str, ...]], RepositoryImage] = OrderedDict()

    def apply(self, root: Path, steps: tuple[str, ...], build: Callable[[], None]) -> None:
        before = RepositoryImage.read(root)
        key = before, steps
        if key in self.images:
            self.images.move_to_end(key)
            self.images[key].restore(root)
            return
        build()
        self.images[key] = RepositoryImage.read(root)
        if len(self.images) > self.capacity:
            self.images.popitem(last=False)
