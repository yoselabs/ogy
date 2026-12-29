from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import any_yaml
from content_digest import digest, digest_bytes

from ogy.storage import document_store
from ogy.storage.document_store import Document, FormatError

PARSERS = ("ruamel.yaml",)


def code_stamp() -> str:
    library = Path(any_yaml.__file__).parent
    try:
        parts = [digest_bytes(Path(path).read_bytes(), length=64) for path in (__file__, document_store.__file__)]
        sources = sorted(library.rglob("*.py"))
        parts += [f"{path.relative_to(library).as_posix()} {digest_bytes(path.read_bytes(), length=64)}" for path in sources]
        parts += [f"{name}={version(name)}" for name in PARSERS]
    except OSError, PackageNotFoundError:
        return ""
    return digest(parts, length=64) if sources else ""


class YamlFormat:
    name = "yaml"
    suffix = ".yml"

    def __init__(self) -> None:
        self.stamp = code_stamp()

    def decode(self, data: bytes) -> Document:
        try:
            return Document(any_yaml.load_plain(data.decode("utf-8")))
        except any_yaml.YAMLError as error:
            raise FormatError(str(error)) from error

    def encode(self, _name: str, document: Document, /) -> bytes:
        if document.body is not None:
            message = "YAML documents cannot have a body"
            raise FormatError(message)
        return any_yaml.dump(document.value).encode("utf-8")


YAML = YamlFormat()
