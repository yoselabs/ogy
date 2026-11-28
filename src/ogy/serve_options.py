"""The board command's flags, independent of the HTTP adapter."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ServeOptions:
    """Loopback port of the board."""

    port: int = 8765
