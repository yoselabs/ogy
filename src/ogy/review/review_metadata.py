"""Exact option metadata with each accepted obligation on its own line."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.check.readiness import exact

if TYPE_CHECKING:
    from ogy.entries.model import Value


def metadata_lines(values: dict[str, Value], indent: str) -> list[str]:
    lines = []
    for key, value in sorted(values.items()):
        if key != "accepts" or not isinstance(value, list):
            lines.append(f"{indent}{key}: {exact(value)}")
            continue
        lines.append(f"{indent}accepts:" + ("" if value else " []"))
        for acceptance in value:
            if not isinstance(acceptance, dict):
                lines.append(f"{indent}  {exact(acceptance)}")
                continue
            context = {name: item for name, item in acceptance.items() if name != "obligations"}
            lines.append(f"{indent}  acceptance: {exact(context)}")
            obligations = acceptance.get("obligations")
            if isinstance(obligations, list):
                lines.extend(f"{indent}    obligation: {exact(item)}" for item in obligations)
                if not obligations:
                    lines.append(f"{indent}    obligations: []")
            elif "obligations" in acceptance:
                lines.append(f"{indent}    obligations: {exact(obligations)}")
    return lines
