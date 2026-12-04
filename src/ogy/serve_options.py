"""The board command's flags, independent of the HTTP adapter."""

from dataclasses import dataclass
from typing import Annotated, ClassVar

from pydantic import ConfigDict, Strict, TypeAdapter


@dataclass(frozen=True)
class ServeOptions:
    """Loopback port and optional export of the legacy list page."""

    # the old constructor refused an unknown key and a wrong type; so does the validation
    __pydantic_config__: ClassVar[ConfigDict] = ConfigDict(extra="forbid")

    port: Annotated[int, Strict()] = 8765
    out: Annotated[str | None, Strict()] = None


def options_of(kwargs: dict[str, object]) -> ServeOptions:
    """The options verb-cli parsed (it types its keyword arguments `object`), validated into `ServeOptions`."""
    return TypeAdapter(ServeOptions).validate_python(kwargs)
