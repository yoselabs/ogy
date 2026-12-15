# The v3 console switch

For ogy-gysjm's switch-time half and ogy-4uvz. Pointers below refer to the
pre-switch tree inspected on 2026-12-15; recheck them before editing. This file
records the requested edits, not authority to switch. The retirement inventory
and its row A remain in `docs/thoughts/v1-retirement.md:304`.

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
- **At the switch — public usage name:** `src/ogy/v3/cli.py:30`, change
  `prog="ogy3"` to `prog="ogy"`; `src/ogy/v3/mcp_server.py:118` currently
  names its server `ogy3`, so rename that display identity to `ogy` too.
  Update the usage-prefix assertion in `tests/test_mcp_v3.py:321` and regenerate
  both surfaces of `tests/contracts/ogy3.snapshot.json:1` with
  `OGY_UPDATE_SNAPSHOT=1 uv run --frozen --no-sync pytest tests/contracts/test_v3_tool_list.py`.
  Review the diff; retain one v3 snapshot file and its one test implementation.
- **At the switch — import layers:** replace the contract at
  `pyproject.toml:430-433` named "Entry points sit above the command layer,
  which sits above the operations"; its layers name `ogy.__main__`, `ogy.entry`,
  `ogy.web`, `ogy.mcp_server`, `ogy.cli`, `ogy.commands` and `ogy.ops`.
  Keep the v3 adapter/dispatcher/verb/speaker layers at `pyproject.toml:435-438`
  as the implementation ordering, adding `ogy.v3.__main__` above the adapter.
  Remove the obsolete v1 ordering contract instead of leaving two versions of
  the CLI architecture. Keep the independent-v3 ban at `pyproject.toml:388-394`
  while v1 remains to be deleted; it proves v3 survives that deletion.
- **At the switch — agent command instructions:** `AGENTS.md:131-205` contains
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
- **At the switch — agent architecture text:** `AGENTS.md:246-248`, replace
  entry → v1 adapter → `ogy.cli` → `ogy.commands` → operations with
  `ogy.v3.__main__` → `ogy.v3.mcp_server` → `ogy.v3.cli` → the six verb modules
  → `ogy.v3.speaker`, matching the import contract. The only MCP adapter after
  row A is `ogy.v3.mcp_server`.
- **At the switch — README usage and MCP:** `README.md:17-59`, replace v1
  setup/configuration, command arguments and the command table with the six
  v3 verbs (`check`, `show`, `find`, `put`, `answer`, `review`) and their actual
  directory/batch forms. `README.md:68` advertises init installing `ogy mcp`;
  remove that v1 setup promise. `README.md:228-240`, replace `ogy mcp` and its
  JSON example with `python -I -m ogy.v3.mcp_server`; remove the board/`ogy serve`
  and HTTP `/mcp/` startup promise. The pinned `build_v3(repo)` API is retained,
  but it does not itself supply the removed board launcher. `README.md:320`,
  retain `just ogy <args>` as the checkout recipe, now documented as v3.
- **At the switch — agent docs:** `docs/agents/testing.md:34` and
  `docs/agents/python.md:68`, replace `ogy.cli.run` with `ogy.v3.cli.run` and
  use the v3 temporary-base fixtures. `docs/agents/python.md:35`, give
  `just ogy check <base>` its required directory; at `:69`, replace
  `just ogy glossary` with `just ogy show --view context <base>` and point to
  the converted glossary layout. These are all current matches in
  `docs/agents/` for `just ogy`, `ogy.cli`, `ogy mcp`, `ogy.entry`.
  Update the owning blueprint templates when rendering these docs; a render
  must not restore the old names.
- **At the switch — skills:** `skills/ogy-capture/SKILL.md:9-27`, replace
  glossary/kinds discovery with schema/context; at `:57-87`, replace the v1
  starter-card JSON and move step with the reviewed v3 batch flow; at `:94-106`
  and `:121-148`, replace history/work/remove and old put fields with v3
  inspection, batch and context forms; at `:173-204` and `:245`, replace v1
  reply rounds and fingerprint flags with the current v3 review/answer form.
  `skills/ogy-build/SKILL.md:21-44` and `:54-78`, replace v1 proof/built/work,
  stamp and dropped commands with the converted v3 proof and inspection flow.
  Search skills' examples as well: the four literal CLI/module search patterns
  have no hits under `skills/` today, but bare v1 `ogy` commands do occur there.
  These are procedure rewrites for ogy-4uvz, not a command-name substitution.
  Preserve the historical run observation at `skills/adversary/tests/scorecard.md:46`;
  its `ogy reply` mention describes an old result, not a live command recipe.
- **At the switch — local MCP configuration:** `.mcp.json:12-13`, replace
  the final `"ogy", "mcp"` arguments with just `"ogy.v3.mcp_server"`;
  keep `uv run --frozen --no-sync python -I -m` and the server key `ogy`.
  V3's six-verb CLI has no `mcp` subcommand (`src/ogy/v3/cli.py:26-39`).

## With row A deletion

- **With row A deletion — legacy entry modules:** remove
  `src/ogy/__main__.py:1-7`, which imports `ogy.entry`, and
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
  In `docs/agents/mcp.md:55`, drop the deleted test's name, retaining the v3
  contract sentence. Remove row A from the retirement table only with its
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
This pre-switch change performs none of the switch or deletion edits above.
