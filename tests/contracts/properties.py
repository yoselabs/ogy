"""Properties of either tool surface; this helper survives v1 retirement."""

import re

ANNOTATIONS = {"readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"}


def assert_descriptions_and_names(tools: list[dict]) -> None:
    for tool in tools:
        assert tool.get("description", "").strip(), tool["name"]
        assert re.fullmatch(r"[a-z][a-z0-9_]{0,127}", tool["name"]), tool["name"]


def assert_annotations(tools: list[dict]) -> None:
    for tool in tools:
        assert set(tool["annotations"]) == ANNOTATIONS, tool["name"]
        assert tool["annotations"]["openWorldHint"] is False, tool["name"]


def assert_closed_schemas(tools: list[dict]) -> None:
    for tool in tools:
        assert tool["inputSchema"].get("additionalProperties") is False, tool["name"]
