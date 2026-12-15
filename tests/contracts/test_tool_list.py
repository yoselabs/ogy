"""The tool list is the public contract: a committed snapshot of what a client sees, and properties every live tool must hold.

Change a description, schema or annotation on purpose, run `OGY_UPDATE_SNAPSHOT=1 uv run pytest tests/contracts`, read the diff of
`ogy.snapshot.json` and commit both.
"""

import json
import os
from pathlib import Path

from tests.contracts.properties import assert_annotations, assert_closed_schemas, assert_descriptions_and_names, live_tools

from ogy.mcp_server import build

SNAPSHOT = Path(__file__).parent / "ogy.snapshot.json"
READS = {"check", "status", "show", "find", "anchors", "impact", "diagram", "diff", "history", "work", "glossary", "kinds", "dropped"}
SIZE_BUDGET = 60_000  # bytes of the serialized list: every tool description and schema enters an agent's context


def test_the_tool_list_is_the_committed_snapshot() -> None:
    wire = json.dumps(live_tools(build()), indent=2, sort_keys=True) + "\n"
    if os.environ.get("OGY_UPDATE_SNAPSHOT") == "1":
        SNAPSHOT.write_text(wire)
    assert wire == SNAPSHOT.read_text(), "the tool list changed: regenerate with OGY_UPDATE_SNAPSHOT=1 and read the diff"


def test_every_tool_has_a_description_and_a_stable_name() -> None:
    assert_descriptions_and_names(live_tools(build()))


def test_every_tool_sets_all_four_annotations_on_purpose() -> None:
    assert_annotations(live_tools(build()))


def test_a_read_tool_is_read_only_and_not_destructive() -> None:
    tools = {tool["name"]: tool["annotations"] for tool in live_tools(build())}
    assert set(tools) >= READS
    for name in READS:
        assert tools[name]["readOnlyHint"] is True and tools[name]["destructiveHint"] is False, name
    for name in ("put", "remove", "move", "migrate"):  # these overwrite or rewrite entries
        assert tools[name]["readOnlyHint"] is False and tools[name]["destructiveHint"] is True, name


def test_every_input_schema_is_closed() -> None:
    assert_closed_schemas(live_tools(build()))


def test_the_list_stays_within_its_size_budget() -> None:
    assert len(json.dumps(live_tools(build()))) < SIZE_BUDGET
