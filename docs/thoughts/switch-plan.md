# The switch: what goes, row by row (plan only; bead ogy-hpkmp)

Owner, 2026-12-14: only one version of everything in the end. This lists the thirteen duplicate-mechanism rows of
[one-version.md](one-version.md) that go with the switch (ogy-slr7m, the v1 deletion), with the exact files each deletes or edits, so
the switch is one mechanical pull request after the coordinator says it is done. Nothing is deleted by this document. The v1 module
rows (A to G) stay in [v1-retirement.md](v1-retirement.md) "Deletion waves", which `tests/test_v1_deletion_waves.py` keeps true; this
file adds only what the waves do not name: the non-Python files, the shared files to edit, and what must be true first.

Order of the switch pull request, each step leaving `just check` green: (1) repoint entry points (D-B3, D-B2), (2) delete row A with
its tests (D-A34, D-B2 files), (3) rows B to G in order, each carrying its rows below, (4) the ontology and docs last (D-B1, D-B7 to
D-B17). Rows 0 (convert) is separate and waits for the owner to accept the converted KB.

## Preconditions (all must hold before step 1)

- Owner accepts the converted KB (phase 4 gate); lane D's converter has run on `docs/kb`; `just ogy3 check` is clean on it.
- `ogy-4uvz`: branch `claude/v3-mcp-entry-ready` (`ogy mcp` served by v3) merged with main; `tests/test_stdio_serves.py` ported to it.
- `ogy-gysjm`: its pre-switch half is merged (#155); its switch-time edits (entry points, justfile, import-linter, contracts, docs that name the v1 CLI) are rows of the `ogy-slr7m` branch, as are `ogy-byni6` (delete `tools/ogy_beads.py`, `tests/test_ogy_beads.py`, the justfile recipe, the `any-tracker` and `beads-client` dev deps and their mentions; the sync retires with v1, decision `v3-retire-sync-board`; coordinator ruling 2026-12-16) and the `skills/ogy-build` skill with its tests (the universal build ledger is cut in design-v3, so there is nothing to port).
- Decision on the board and HTML export (section 8 of v1-retirement.md); skills rewritten (`ogy-capture` rewritten against `docs/thoughts/v3-capture-quickstart.md`, ogy-build retired as above) so no skill names a retired verb.

## The thirteen rows

| Row | v1 files deleted (exact) | Shared files edited | v3 keeper that must already pass | Wave |
|---|---|---|---|---|
| D-A34 MCP tool-list snapshot | `tests/contracts/test_tool_list.py`, `tests/contracts/ogy.snapshot.json` | `tests/contracts/properties.py` only if it names the v1 tool set | `tests/contracts/test_v3_tool_list.py`, `ogy3.snapshot.json` (both v3 surfaces, annotations, schema validation, update mode `:84,93`) | A |
| D-B1 software ontology | `src/ogy/ontologies/software/ontology.yml`, `starts.yml`, `agents.md`, all 31 `kinds/*.yml` (actor, answer, area, attribute, capability, case, choice, decision, dependency, effect, end, entity, enum, goal, handler, input, interface, option, pain, principle, proposal, quantity, rule, setting, state, step, term, timeout, transition, workaround, workflow), `src/ogy/ontology.py` | `pyproject.toml` package data and import-linter contracts naming `ogy.ontology`; `.config/blueprint.toml:32-38` | `src/ogy/v3/schema.py:42-146` plus every obligation row in v1-retirement.md section 2 mapped | G |
| D-B2 MCP over requirements ops | `src/ogy/mcp_server.py`, `src/ogy/entry.py` | `.mcp.json` (launch `python -I -m ogy mcp` now served by v3), `src/ogy/init.py:43-44,144` goes with row C, `tests/test_stdio_serves.py` ported not deleted | `src/ogy/v3/mcp_server.py:111-144`, `tests/test_mcp_v3*.py`, `tests/contracts/test_v3_tool_list.py` | A (+ C for init) |
| D-B3 launch and dispatch | `src/ogy/__main__.py`, `src/ogy/entry.py` (v1 dispatch) | `pyproject.toml` `[project.scripts]` `ogy = "ogy.v3.cli:main"` (or the moved entry), `justfile` recipes `ogy` and `ogy3` become one `ogy` (`justfile:21-29`), `README.md:320-323` | `src/ogy/v3/__main__.py:3-6`, `src/ogy/v3/cli.py:26-48`, CLI-only `locks` at `cli.py:34` | A |
| D-B4 kind and field coverage | `tests/test_tool_library.py`, `src/ogy/kindexample.py`, the v1 link `src/ogy/reference/tool-library` (not `tool-library-v3`, the v3 example), `tests/fixtures/example-tool-library/`, `tests/fixtures/example-ogy-kb/`, `tests/fixtures/tool-library/` (v1 data) | `AGENTS.md:10-12` (drop the v1 half of the coverage rule), `UNEXERCISED` stays in `tests/test_v3_fixture_coverage.py` | `tests/test_v3_fixture_coverage.py:22-24,66-92` and `tests/fixtures/v3/tool-library/entries` | A (test), C (kindexample) |
| D-B7 proving, stamping, build work | `skills/ogy-build/` whole folder, `tests/test_stamping.py`, `src/ogy/stamping.py`, `stampsrc.py`, `stampverb.py`, `restamp.py`, `built.py`, `buildparts.py`, `builtmigrate.py`, `proofreceipt.py` | `justfile:49-69` (`test`/`stamp` recipes lose the `ogy stamp --report` step), `README.md:93-123`, ledger lines in `AGENTS.md` | disposition at v1-retirement.md `:188,196-198`; v3 `schema.py:57-63,126` declarations | A (test), B, C, D, E, G |
| D-B8 starter card | `skills/ogy-capture/SKILL.md:44-90` (section), `src/ogy/inbox.py`, `tests/test_inbox.py`, `tests/test_starter_card.py` | `src/ogy/ontologies/software/agents.md` goes with D-B1; rendered `AGENTS.md:170-196` regenerated by blueprint, never hand-edited | `docs/thoughts/v3-capture-quickstart.md:5-20`, `skills/elicit/SKILL.md:92-104` | E |
| D-B9 live answer and delegation | `skills/ogy-capture/SKILL.md:162-164,171-185`, `src/ogy/reply.py`, `src/ogy/delegation.py`, `tests/test_reply.py`, `tests/test_delegation.py` | `README.md:124-144`, rendered `AGENTS.md:19-28,197-205` | `skills/elicit/SKILL.md:195-202`, `src/ogy/v3/cli_answer.py:37-44` | C, E |
| D-B13 discovery | `skills/ogy-capture/SKILL.md:12-27,92-97` | `.config/blueprint.toml:32-38` (inner-loop and glossary lines name `just ogy glossary`), `README.md:41,51`, rendered `AGENTS.md:131-139,241-245` | `src/ogy/v3/show_views.py:62-84`, quickstart `:5-20` | (docs) |
| D-B14 failed or unanswered calls | `src/ogy/ontologies/software/kinds/case.yml`, `choice.yml`, `timeout.yml` (with D-B1) | `skills/ogy-capture/SKILL.md:137-139`, `README.md:276-279` | `src/ogy/v3/calls.py:67-117`, `rules.py:40-44`; repeat-safety obligation has no v3 successor: disposition needed at v1-retirement.md `:149` | G |
| D-B15 pet reservation example | `examples/pet-shop/docs/kb/product/reservations/workflow/release-expired.yml` only (decided); every other pet-shop file stays | `examples/pet-shop/README.md:19-21`, `tests/test_examples.py:52-60` | `tests/fixtures/v3/pet-shop/entries/flow/launch.yml:4-11,19-60` | A (test_examples) |
| D-B16 relocate or remove | `skills/ogy-capture/SKILL.md:195-205`, `src/ogy/moves.py`, `relocate.py`, `removal.py`, `removed.py`, `removed_moves.py`, `tests/test_move.py`, `tests/test_removed_snapshot.py`, `tests/test_moved.py`, `tests/test_moved_guards.py` | `README.md:52`, rendered `AGENTS.md:31-35,147-151` | `src/ogy/v3/mutations.py:20-35`, `docs/thoughts/rethink/design-v3.md:908` | C, F |
| D-B17 end a session | `skills/ogy-capture/SKILL.md:145-148,209-220,243-247` | rendered `AGENTS.md:37-41,158-163` | `skills/elicit/SKILL.md:208-218`, quickstart `:69-79` | (docs) |

Regenerate, never hand-edit: the `AGENTS.md` blocks above come from the blueprint templates and from `src/ogy/ontologies/software/agents.md`
(which goes with D-B1), so the switch removes that source and regenerates the rendered files in the same pull request.

## The four rows that needed a ruling (coordinator, 2026-12-16)

| Row | Status | Ruling or precondition |
|---|---|---|
| D-B3 | decided | `locks prune` stays CLI-only after the two entries become one. |
| D-B15 | decided | Delete only `examples/pet-shop/docs/kb/product/reservations/workflow/release-expired.yml`; every other pet-shop scenario stays until it is accounted for one by one. |
| D-B4 | decided | `src/ogy/kindexample.py` is reached only through `ops.run_kinds` (`ops.py:441`), the v1 `kinds` verb; not the board. Ruling: port the example. Built (ogy-dbmy5): v3 `show --view schema <kind>` ends with the fixture's entry of that kind from `tests/fixtures/v3/tool-library`, read through the one package link `src/ogy/reference/tool-library-v3` (`src/ogy/v3/kind_example.py`). `kindexample.py` therefore goes with the v1 `kinds` verb (wave C) with nothing to replace; the v1 link `src/ogy/reference/tool-library` and `tests/fixtures/tool-library` go with it (D-B4 files above). |
| D-B14 | pending (owner) | Dropping the repeat-safety obligation is a requirement change, the owner's call: decision `software/ontology/decision/v3-repeat-safety` (options `port`, `drop`; proposal `port`, because the owner kept the obligation on 2026-12-09). Precondition for the D-B14 row: the owner answers it in `just ogy review`. If `port`: a v3 check and its test come first (a rule entry needs an existing proof, so the rule is written with that change). If `drop`: the row deletes `case.yml`, `choice.yml` and `timeout.yml` with D-B1 and nothing replaces them. |

## What is not mechanical

