"""YAML, the format of a base's files: the one place where ogy parses YAML."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import any_yaml
from content_digest import digest, digest_bytes

from ogy.storage import document_store
from ogy.storage.document_store import Document, FormatError

PARSERS = ("ruamel.yaml",)


def code_stamp() -> str:
    """A digest of the code that decides what a remembered decoding is: this module, the store that writes and reads it back,
    any-yaml's source and the version of the parser under it. Read as the module loads, so it is the code that runs; empty when
    a source cannot be read, and then nothing is to be remembered."""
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
        """Plain values only: text-keyed mappings, lists, text, numbers, booleans and null."""
        try:
            return Document(any_yaml.load_plain(data.decode("utf-8")))
        except any_yaml.YAMLError as error:
            raise FormatError(str(error)) from error


YAML = YamlFormat()
