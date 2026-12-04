"""The board command's flags, independent of the HTTP adapter."""

from dataclasses import dataclass

from pydantic import TypeAdapter


@dataclass(frozen=True)
class ServeOptions:
    """Loopback port and optional export of the legacy list page."""

    port: int = 8765
    out: str | None = None


def options_of(kwargs: dict[str, object]) -> ServeOptions:
    """The options verb-cli parsed (it types its keyword arguments `object`), validated into `ServeOptions`."""
    return TypeAdapter(ServeOptions).validate_python(kwargs)
