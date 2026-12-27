"""YAML, the format of a base's files: the one place where ogy parses YAML."""

from __future__ import annotations

from functools import cached_property
from importlib.metadata import version

import any_yaml

from ogy.storage.document_store import Document, FormatError

# Raise it when `decode` can return something else for some bytes; the parsers' own versions are added by themselves.
ADAPTER_VERSION = 1
PARSERS = ("any-yaml", "ruamel.yaml")


class YamlFormat:
    name = "yaml"
    suffix = ".yml"

    @cached_property
    def stamp(self) -> str:
        return ";".join([str(ADAPTER_VERSION), *(f"{name}={version(name)}" for name in PARSERS)])

    def decode(self, data: bytes) -> Document:
        """Plain values only: text-keyed mappings, lists, text, numbers, booleans and null."""
        try:
            return Document(any_yaml.load_plain(data.decode("utf-8")))
        except any_yaml.YAMLError as error:
            raise FormatError(str(error)) from error


YAML = YamlFormat()
