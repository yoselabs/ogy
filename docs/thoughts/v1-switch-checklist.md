# The v3 console switch

For ogy-gysjm's switch-time half and ogy-4uvz. Pointers below refer to the
pre-switch tree inspected on 2026-12-15; recheck them before editing. This file
records the requested edits, not authority to switch. The retirement inventory
and its row A remain in `docs/thoughts/v1-retirement.md:304`.
The own-knowledge-base gate at `tests/test_convert_gate.py:114` is another
switch consumer; port or retire it with the phase 4 conversion in that inventory.

## ogy-4uvz: completed entry switch

- **Done — `ogy mcp`:** `src/ogy/entry.py` injects
  `ogy.v3.mcp_server.main` into the existing CLI dispatcher. The CLI imports
  no MCP framework. The v1 `build` remains until phase 5.
- **Done — launcher coverage:** `tests/test_mcp.py` checks the v3 starter;
  `tests/test_stdio_serves.py` starts `python -m ogy mcp`, verifies exactly
  `check`, `show`, `find`, `put`, `answer`, `review`, calls v3 tools and checks
  recovery after a bad call. The two module launchers still serve v3.
  The smoke test imports no v1 code and leaves the computed row A test list
  in `docs/thoughts/v1-retirement.md`; its launcher still needs the phase 4 edit below.
- **Done — init launcher:** `tests/test_init.py` starts the generated checkout
  configuration and calls a v3 tool. Existing published `ogy mcp` and checkout
  `python -I -m ogy mcp` arguments remain valid through the switched entry.
  The later six-verb console switch still needs the direct module arguments below.

## ogy-4uvz: the board and its /mcp/ mount retire with v1

The owner answered `software/ontology/decision/v3-retire-sync-board` as retire:
the board retires with v1, so nothing replaces its `/mcp/` mount and v3 gets no
board adapter. They go with row A, not before: `src/ogy/web/serve.py` mounts
the v1 `build` at `/mcp/` (about lines 50-53); the board-only tools `sketch`
and `spotlight` (`_sketch_tool`, `_spotlight_tool`, `SpotlightPort` in
`src/ogy/mcp_server.py`; state and stream in `src/ogy/web/spotlight.py`,
validation and impact in `src/ogy/web/sketch.py`) and the tests that call them
through `/mcp/`: `tests/test_web_sketch.py`, `tests/test_web_spotlight.py`
and the `/mcp/` parts of `tests/test_web.py` (about line 138). No HTTP
v3 `check` through the board is built; the `ogy-4uvz` HTTP-client criterion
falls with the board.

## At the switch

- **At the switch — console script:** `pyproject.toml:30-31`, change
  `ogy = "ogy.entry:main"` to `ogy = "ogy.v3.cli:main"`. Keep one console
  script, `ogy`; do not add `ogy3`. The existing target function is at
  `src/ogy/v3/cli.py:95` and already exits with the dispatcher's result.
- **At the switch — checkout recipes:** `justfile:21-29`, make `ogy *args`
  execute `uv run --frozen --no-sync python -I -m ogy.v3 "$@"`; delete the
  `ogy3` recipe and its read-only-checker comment; update the `ogy check` comment
  to include `<base>`. Keep `[positional-arguments]`
  on `ogy`. The module entry already calls the same CLI main at
  `src/ogy/v3/__main__.py:3-6`.
- **At the switch — stamp and hook consumers:** `justfile:49-69` calls the
  retired `ogy stamp`; retire that recipe with its built-line job, rather than
  passing it to the six-verb parser. `justfile:95-110` defines `kb` and wires it
  into `check-extra`; move the staged/landing check job to the v3 check adapter.
  Change both hook consumers in the same phase 4 PR:
  `.config/pre-commit-config.yaml:105-112` (`just ogy hook pre-commit`) and
  `.config/pre-commit-config.yaml:137-142` (the pre-push `just kb` entry).
  Preserve the staged and landing guarantees through the adapter; do not leave
  a hook calling a deleted verb. This is the order in
  `docs/thoughts/v1-retirement.md:270-274`.
- **At the switch — module launcher:** `src/ogy/__main__.py:1-7` must point
  at v3 in phase 4, alongside the console script, as assigned by
  `docs/thoughts/v1-retirement.md:245` and `:270-274`. It must stop importing
  `ogy.entry` before row A; its later row A deletion is a separate step below.
- **At the switch — public usage name:** `src/ogy/v3/cli.py:30`, change
  `prog="ogy3"` to `prog="ogy"`; `src/ogy/v3/mcp_server.py:118` currently
  names its server `ogy3`, so rename that display identity to `ogy` too.
  Update the usage-prefix assertion in `tests/test_mcp_v3.py:321` and
  the console program-name setup in `tests/test_v3.py:206` from `ogy3` to `ogy`.
  Regenerate
  both surfaces of `tests/contracts/ogy3.snapshot.json:1` with
  `OGY_UPDATE_SNAPSHOT=1 uv run --frozen --no-sync pytest tests/contracts/test_v3_tool_list.py`.
  Update mode deliberately fails: read the diff and rerun without the flag.
  Retain one v3 snapshot file and its one test implementation. The v3 contract
  is `tests/contracts/test_v3_tool_list.py`; reusable contract properties live
  in `tests/contracts/properties.py`, which imports no v1 modules.
  Also regenerate all eight `tests/golden/v3-help/*.txt` files (root,
  root-repository and the six verbs); their generator/assertions are
  `tests/test_v3_help_frozen.py:19-35`. Update the show usage assertions in
  `tests/test_v3_show_readback.py:99` and `:106`.
- **At the switch — import layers:** replace the contract at
  `pyproject.toml:430-433` named "Entry points sit above the command layer,
  which sits above the operations"; its layers name `ogy.__main__`, `ogy.entry`,
  `ogy.web`, `ogy.mcp_server`, `ogy.cli`, `ogy.commands` and `ogy.ops`.
  Keep the v3 adapter/dispatcher/verb/speaker layers at `pyproject.toml:435-438`
  as the implementation ordering, adding `ogy.v3.__main__` above the adapter.
  Remove the obsolete v1 ordering contract instead of leaving two versions of
  the CLI architecture. Keep the independent-v3 ban at `pyproject.toml:388-394`
  while v1 remains to be deleted; it proves v3 survives that deletion.
- **At the switch — agent command instructions:** `AGENTS.md:125-206` contains
  the generated OGY block for v1, including glossary/kinds/status, the old
  address/put format, reply rounds, move/remove/migrate, work and dropped.
  Replace that block with the converted base's v3 capture instructions: schema
  through `ogy show --view schema all <base>`, context through
  `ogy show --view context <base>`, batch `ogy put <base> --file <batch>`, and
  v3 review/answer. Preserve the owner's answer authority. Do not merely replace
  `ogy3` with `ogy` in a v1 example. Also replace the earlier v1 capture protocol
  at `AGENTS.md:15-42` and the duplicate domain-command directions at
  `AGENTS.md:241-245`. The v3 example input and directory requirements are in
  `docs/thoughts/v3-capture-quickstart.md:3-20`; change its `just ogy3` examples
  to `just ogy` when the recipe switches. The constitution/glossary-first job
  moves to the context view; kind discovery moves to the schema view; work and
  dropped handoff moves to v3 check/context/review, preserving live answer
  read-back. Do not retain commands the six-verb parser does not offer.
  Rewrite the owning `src/ogy/ontologies/software/agents.md` template in the
  same switch PR (it exists and holds the glossary-first/v1 command text).
  `.config/blueprint.toml:32-38` owns the generated command, scenario,
  glossary-path and hot-file references; update it before rendering agent docs.
- **At the switch — agent architecture text:** `AGENTS.md:246-248`, replace
  entry → v1 adapter → `ogy.cli` → `ogy.commands` → operations with
  `ogy.v3.__main__` → `ogy.v3.mcp_server` → `ogy.v3.cli` → the six verb modules
  → `ogy.v3.speaker`, matching the import contract. The only MCP adapter after
  row A is `ogy.v3.mcp_server`.
- **At the switch — README usage and MCP:** `README.md:17-62`, replace v1
  setup/configuration, command arguments and the command table with the six
  v3 verbs (`check`, `show`, `find`, `put`, `answer`, `review`) and their actual
  directory/batch forms (the command table is `README.md:38-62`).
  `README.md:64-73` advertises init installing `ogy mcp`;
  remove that v1 setup promise. `README.md:228-240`, replace `ogy mcp` and its
  JSON example with `python -I -m ogy.v3.mcp_server`; remove the board/`ogy serve`
  and HTTP `/mcp/` startup promise. The pinned `build_v3(repo)` API is retained,
  but it does not itself supply the removed board launcher. `README.md:320`,
  retain `just ogy <args>` as the checkout recipe, now documented as v3.
  Rewrite the live v1 writing, layout, migration and ontology instructions at
  `README.md:75-225` and `:244-307`, including field names, evidence, built
  lines, glossary storage and kind-file migrations. The board notice at
  `README.md:241-242` follows the owner's board disposition; remove it with a
  retired board, or rewrite it for the kept transport's actual guarantees.
- **At the switch — agent docs:** `docs/agents/testing.md:34` and
  `docs/agents/python.md:68`, replace `ogy.cli.run` with `ogy.v3.cli.run` and
  use the v3 temporary-base fixtures. `docs/agents/python.md:35`, give
  `just ogy check <base>` its required directory; at `:69`, replace
  `just ogy glossary` with `just ogy show --view context <base>` and point to
  the converted glossary layout. These are all current matches in
  `docs/agents/` for `just ogy`, `ogy.cli`, `ogy mcp`, `ogy.entry`.
  Update `.config/blueprint.toml:32-38` and the owning blueprint templates
  when rendering these docs; a render must not restore the old names. Generated
  `docs/agents/mcp.md` stays template-owned; the v3 contract pointer is here and
  in AGENTS.md's existing architecture/MCP bullet, not a hand edit to that file.
- **At the switch — skills:** `skills/ogy-capture/SKILL.md:9-27`, replace
  glossary/kinds discovery with schema/context; at `:57-87`, replace the v1
  starter-card JSON and move step with the reviewed v3 batch flow; at `:94-106`
  and `:121-148`, replace history/work/remove and old put fields with v3
  inspection, batch and context forms; at `:173-204`, replace v1
  reply rounds and fingerprint flags with the current v3 review/answer form;
  at `:245`, replace the saved-round owner-question procedure.
  Include `skills/ogy-capture/SKILL.md:210-221` (v1 review replies, check,
  dropped and session read-back) and `:228-241` (handoff sources, review holds,
  init-installed prompt/session hooks); preserve their jobs through v3 procedures.
  `skills/ogy-build/SKILL.md:21-44` and `:54-78`, replace v1 proof/built/work,
  stamp and dropped commands with the converted v3 proof and inspection flow.
  Include the store-adapter contract at `skills/ogy-capture/SKILL.md:92-106`:
  find/history/glossary/kinds/work and put/answer/reply must describe v3's
  actual views and writes. `skills/elicit/SKILL.md:44-45` and `:66-72` delegate
  discovery and writing to that adapter; preserve that separation and keep
  its pointer current. The build skill's store-facing loop and stamping at
  `skills/ogy-build/SKILL.md:33-65` must follow the surviving proof job rather
  than inventing a replacement stamp command.
  Search skills' examples as well: the four literal CLI/module search patterns
  have no hits under `skills/` today, but bare v1 `ogy` commands do occur there.
  These are procedure rewrites for ogy-4uvz, not a command-name substitution.
  Preserve the historical run observation at `skills/adversary/tests/scorecard.md:46`;
  its `ogy reply` mention describes an old result, not a live command recipe.
- **At the switch — local MCP configuration:** `.mcp.json:12-13`, replace
  the final `"ogy", "mcp"` arguments with just `"ogy.v3.mcp_server"`;
  keep `uv run --frozen --no-sync python -I -m` and the server key `ogy`.
  V3's six-verb CLI has no `mcp` subcommand (`src/ogy/v3/cli.py:26-39`).
  **Done in ogy-4uvz:** `tests/test_stdio_serves.py` now exercises v3 through
  `python -m ogy mcp`; when the console switches, point its launcher directly
  at the v3 server before deleting the legacy entry with row A.
  `tests/test_init.py:38-41` pins the generated glossary block and MCP default
  arguments; ogy-4uvz additionally proves the generated checkout launcher serves
  the six v3 tools. Update or retire those setup assertions with their v1 init job,
  rather than allowing a generator to recreate the old launcher.
  Include the checkout launcher assertions at `tests/test_init.py:164-166`
  and the `just ogy hook pre-commit` assertion at `tests/test_init.py:363`.
- **With row A deletion — tracker sync (ogy-byni6: retire):** the owner
  answered `software/ontology/decision/v3-retire-sync-board` as retire, which
  supersedes the 2026-12-04 sync answers and the coordinator's earlier "port"
  note; v3 gets no tracker feed (ogy-wx2yq closed as not needed). Delete, in
  one change on the v1-deletion branch (ogy-slr7m), with no PR before the
  switch: `tools/ogy_beads.py` (262 lines), `tests/test_ogy_beads.py` (455
  lines), the `tasks` recipe at `justfile:71-74`, the dev dependencies
  `any-tracker` and `beads-client` at `pyproject.toml:53-54`, their sources at
  `pyproject.toml:61-62`, the deptry ignore at `pyproject.toml:299-300`, and the
  two packages in `uv.lock` (regenerate with `uv lock`, never by hand). Then
  `src/ogy/tracker.py` (227 lines) with `ogy work --tracker`/`--held`
  (`src/ogy/cli.py:125-135`, `src/ogy/commands.py:20` and `:104-109`,
  `src/ogy/ops.py:48` and `:235-245`) and the tests that exist only for the
  task text: `tests/test_task_head.py`, `tests/test_brief.py`,
  `tests/test_done_brief.py`, `tests/test_recheck_task.py`,
  `tests/test_decision_reasons.py` (check each still has non-tracker cases
  before deleting a whole file; `src/ogy/briefchange.py`, `render.py`,
  `textwork.py`, `kindreasons.py` and `src/ogy/convert/tracker.py` also name
  the tracker: follow `docs/thoughts/v1-retirement.md` row 5 and the
  deletion-wave guard for their rows). README.md:47 documents `work --tracker`;
  drop that row; both survivors were re-homed by ogy-v3y08: deleting tools/ogy_beads.py and tests/test_ogy_beads.py needs no further edit.
  The KB entries
  that cite the runner (`product/inspection/interface/tasks-runner`, decisions
  `sync-log`, `task-identity`, `task-and-work-disagree`,
  `software/cli/decision/work-to-tracker`, and the `code:tools/ogy_beads.py`
  citations) change only through ogy, as a requirement change that names the
  owner's retire answer: never hand edit `docs/kb`. Do not route the old
  invocation into v3.
- **Documentation disposition:** `docs/guidance.md` and `examples/README.md`
  are live instructions, not historical mentions. Rewrite guidance for v3;
  rewrite the examples index for converted cases or drop it with retired
  examples. This follows `docs/thoughts/v1-retirement.md:219-225`, which keeps
  eval records and thoughts as history. Preserve historical observations and
  citations there; audit live command recipes separately from historical names.

## With row A deletion

- **With row A deletion — legacy entry modules:** remove
  `src/ogy/__main__.py:1-7`, after its phase 4 rerouting, and
  `src/ogy/entry.py:1-10`, which wires the v1 CLI, board and MCP.
  Keep `src/ogy/v3/__main__.py:1-6`; the switched recipe uses it directly.
  Remove the v1 CLI/adapter/board modules and their tests named in row A;
  do not keep a second dispatcher for `python -m ogy`.
- **With row A deletion — MCP exemptions:** `pyproject.toml:419`, remove
  `ogy.mcp_server -> fastmcp` and `ogy.mcp_server -> argparse_mcp`; keep the
  two `ogy.v3.mcp_server` exemptions. Remove the v1 HTTP-adapter contract at
  `pyproject.toml:422-428` once its `ogy.web` sources are gone. Converter
  exceptions at `pyproject.toml:396-404` belong to the earlier row 0 deletion,
  not to a new v3 exception.
- **With row A deletion — v1 contract:** delete
  `tests/contracts/test_tool_list.py:1` and `tests/contracts/ogy.snapshot.json:1`.
  Keep `tests/contracts/test_v3_tool_list.py:1` and its two-surface snapshot.
  The v1 `OGY_UPDATE_SNAPSHOT=1` path still writes and passes; remove that
  path with row A. The surviving v3 update path writes and fails by design.
  Update the owning MCP documentation template when dropping the v1 test's
  name; never hand edit the rendered `docs/agents/mcp.md`. Remove row A from the retirement table only with its
  listed module/test deletions; the new v3 test imports no v1 module and needs
  no deletion row.
- **With row A deletion — banned APIs:** inspect
  `pyproject.toml:227-243`. It names no v1 CLI/entry/MCP adapter, so there is
  no row A removal in this table. Its two messages naming `ogy.astgrep` at
  `pyproject.toml:232-233` belong to that module's later deletion, not row A;
  redirect those messages to the surviving symbol reader at that later wave.

After edits, rerun the four-pattern search over AGENTS.md, README.md and
docs/agents/, then audit bare commands throughout skills/. Run the v3 contract,
MCP, console-help and deletion-wave tests before the coordinator's full gate.
Only the completed ogy-4uvz entry switch above has been applied here; the
console switch and deletion edits remain assigned to their later phases.
