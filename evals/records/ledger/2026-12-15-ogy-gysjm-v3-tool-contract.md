### ogy-gysjm V3 tool contract (2026-12-15)

Question: does each v3 client surface have a stable tool list that independently
rejects accidental annotation, description, name, schema and size regressions?
Primary engineering metric: escaped contract mutations. Adoption rule: zero
escapes, both live surfaces matching the saved snapshot, and the requested
focused regression suite green. Untested as an agent eval; deterministic tests
and temporary working-tree mutations only, without model arms or scorers.

`tests/contracts/test_v3_tool_list.py` snapshots `build_v3()` and
`build_v3(repo)` together in `tests/contracts/ogy3.snapshot.json`. The six names
are asserted independently of the adapter's annotation function. Reads are
check/show/find/review; writes are put/answer. All four hints are required;
readOnly/destructive/idempotent are checked against that classification and
openWorld is false. Each input schema is closed. Pinned properties, required
arguments and descriptions omit repo/rev. The snapshot update remains opt-in
with OGY_UPDATE_SNAPSHOT=1; it writes, then fails and asks for diff review and
a rerun without the flag. Normal mode compares without writing. The live
surface fixture pins NO_COLOR/PYTHON_COLORS and removes FORCE_COLOR because
the adapter's argparse usage generation is colour-sensitive; src is unchanged.

Nine separate scratch edits immediately before `server.add_tool(tool)` in
`src/ogy/v3/mcp_server.py` each failed the intended property test:

- `tool.description = ""`: description/name test, both surfaces.
- `tool.name = "Bad-name"`: description/name test, both surfaces.
- `tool.annotations.idempotentHint = None`: four-hint test, both surfaces.
- `tool.annotations.openWorldHint = True`: four-hint test, both surfaces.
- `tool.annotations.readOnlyHint = False`: read/write test, both surfaces.
- `tool.parameters["additionalProperties"] = True`: schema test, both surfaces.
- Adding a repo property: pinned-arguments test.
- Appending ` --rev REV` to the description: pinned-arguments test.
- Appending 13,000 characters to descriptions: size-budget test.

Each mutation was tested alone with `pytest -q tests/contracts/test_v3_tool_list.py
-k <property>`, then restored before the next mutation. Result: 9/9 detected,
15 failing test cases across those runs, zero escaped mutations; no source diff
after restoration. The compact serialized lists are 9,957 bytes (stdio) and
7,971 bytes (HTTP), with 12,500 and 10,000-byte budgets (25.54% and 25.45%
headroom). The combined formatted snapshot file is 32,316 bytes.

Round-1 review adds three test-only scratch mutations: allowing update mode
to pass (one failure), bypassing normal comparison (one failure), and removing
the colour pin under FORCE_COLOR=1 (two failures: snapshot and pinned repo/rev
description). All three were detected, then restored byte-for-byte. Combined
with the nine earlier probes: 12/12 detected, zero escapes. The v3 contract
passes 13 cases, including update-mode and normal-mode regressions, also with
FORCE_COLOR=1. Shared description/name, four-hint and closed-schema assertions
now live in one v3-safe helper used by both contracts; the v1 snapshot is unchanged.

Validation: the requested four-worker fixture/fingerprint/contract/retirement/
eval-merge/v1-MCP/v3-MCP suite passes 174 tests. Ruff check and format
check pass across the repository;
pyrefly reports zero errors; lint-imports keeps all eight contracts. The new
test imports no v1 module, so the unchanged deletion-wave table needs no row.
V1's contract keeps the same assertions through the shared helper; script
target, recipes and import layers remain unchanged. `docs/agents/mcp.md` is
restored byte-for-byte from origin/main; the v3 contract pointer lives in the
existing AGENTS.md MCP/layer bullet and standalone switch checklist. The
checklist's 72 line references were verified against the tree; it includes
stamp/hooks, generated-text owners, goldens, usage/setup consumers, the phase 4
module switch, tracker port disposition and live versus historical docs.

Verdict: adopt this pre-switch contract. No full gate, commits, Git mutations,
publication or bead closure were performed.

WHAT ELSE: the coordinator still owns ogy-gysjm's console/recipe/architecture
switch, ogy-4uvz's procedure rewrites, row A deletion and the full gate. The
checklist names these existing tasks; no additional implementation is needed
for this pre-switch slice. Snapshot usage lines must be regenerated when the
CLI's public program name changes from ogy3 to ogy.

Record: ogy-gysjm.
