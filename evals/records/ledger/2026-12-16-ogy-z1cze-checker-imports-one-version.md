### ogy-z1cze Checker imports and file-level import parsing made one each (2026-12-16)

Question: can tests import the checker from where it is defined, and the deletion-wave guard
share the importer tool's file reader, with no test lost? Primary metric: tests passing and
collected. Adoption rule: all pass, no assertion removed.

Scenario: D-A22 (twelve test files imported `check`, `plain_check`, `explanation` through
`ogy.v3.cli`) and D-A35 (`tools/v1_importers.importers` and `tests/test_v1_deletion_waves.imports_of`
each resolved a file's package and parsed it). Tests that deliberately patch or invoke the
command keep the CLI seam. The re-export in `cli.py`/`cli_check.py` is lane C's and stays listed.

Arms: before versus after; no source module of ogy changed (only `tools/v1_importers.py`).

Results: 4736 v3, mcp, contract, importer and deletion-wave tests pass; 15 files, +43/-33 lines.

Verdict: adopt. Deterministic refactor, not a model-quality measurement.
Record: ogy-z1cze.
