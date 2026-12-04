"""The two open shapes of authored and wire data, written once: the only `Any` in the code base.

A JSON document is a mapping whose values are open (the ontology, not Python, says what a field holds), and a record
arrives from invalid YAML as well, so even its keys are open. Typing them as `object` would turn every read into a
cast, so the open part is named here and the rest of the code says `Json` or `Record`."""

from collections.abc import Mapping
from typing import Any

Json = dict[str, Any]  # pyrefly: ignore[explicit-any]
Record = Mapping[Any, Any]  # pyrefly: ignore[explicit-any]
