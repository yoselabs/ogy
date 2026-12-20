# Gaps found applying Blueprint 0.33.0 to ogy (2026-12-04)

For the owner to pass back to the shelf's blueprint. Each row: where it bit, what happened, what ogy did, what the shelf could change.
ogy ran Blueprint 0.33.0 at `any-tracker-v0.1.2` already, so "apply the newest" was: re-judge every waiver and override against
the same 0.33.0, remove what a better fix makes unnecessary, keep what only the shelf can fix.

## Outcome

| was | now |
|---|---|
| 3 `[[override]]` for `stack.shell.strict-mode` (eval scripts) | removed: the scripts use `set -euo pipefail` and name each tolerated failure (`|| status=$?`, `|| true`) |
| waiver `stack.python-uv.pyrefly-errors` (`explicit-any`, 38 sites) | removed: `explicit-any = "error"`; the open JSON shapes are written once in `src/ogy/jsondoc.py` (two suppressed lines), the rest typed for real |
| waiver `layout.root-files-in-config` | removed: `typos.toml`, `pre-commit-config.yaml`, `mise.toml`, `mise.lock` moved to `.config/`; ruff and coverage caches in `.cache/` |
| waiver `layout.stacks-in-own-folders` | kept: the move to `backend/` and `frontend/` is the owner's call (see G6) |
| waiver `framework.mcp.surface-integrity` | removed: every tool is declared with `verbs` (G7 closed by verbs 0.7.0 and verb-cli 0.10.0) |
| waiver `stack.shelf-sources` | kept, reason rewritten: `verbs`, `verb-cli` and `a2effect` carry their own release tags beside the blueprint tag |
| waiver `gate.just-fmt` | kept: a renderer defect only the shelf can fix (G2) |

## Gaps

| # | where | what happened | what could change in Blueprint |
|---|---|---|---|
| G1 | `stack.shelf-sources` remediation | It says "write every shelf source at `blueprint-v0.33.0`". That tag is 134 commits older than the pin `any-tracker-v0.1.2`, which holds the `any-tracker` fixes ogy needs (close reasons). Following the remediation would downgrade every other package. The shelf tags per package, so "the blueprint tag" is not "the newest of everything". | Name the newest tag that contains the blueprint version, or cut one repo-wide tag per release. Say which of the two the row means. |
| G2 | `gate.just-fmt` | Blueprint renders `.config/blueprint/shell.just` with no final newline, so `just --fmt --check` fails on a file the renderer owns and `render --check` forbids editing. A consumer can only waive. | Fix the renderer (one `\n`). A rendered file failing the repo's own gate is the shelf's bug, not a waiver. Add a shelf test that runs `just --fmt --check` over every rendered part. |
| G3 | `explicit-any` in the strict preset | The row says "add `explicit-any = "error"`" and stops. 38 sites needed a decision: no shared JSON type exists (`any-json-doc` is a file store, not a type), so every consumer invents `Json`. Typing the values `object` is worse (hundreds of casts; tried and reverted). | Ship the preset's answer with the row: a one-line alias module as the recommended pattern, or a shelf `Json` type. Say that one reasoned `# pyrefly: ignore[explicit-any]` at the alias is the accepted form. |
| G4 | pyrefly preset, `search-path = [".", "tests"]` | The same file is `src.ogy.settle` (project path) and `ogy.settle` (installed). A class used by a module that is imported back by the class's own module gets two identities: `list[src.ogy.status.Card]` is not assignable to `list[ogy.status.Card]`. Three false errors forced a move of code between modules. | Document the trap in the preset, or make the preset's search-path not double-resolve a `src/` layout. |
| G5 | ruff `--fix --unsafe-fixes` on Python 3.15 | The `typing-only-*-import` fixes for `lazy import` wrote a stray bare `lazy` line into a test file, which then failed to parse as a name. Found only because pyrefly flagged `lazy`. Not Blueprint's code, but Blueprint's `ruff` pin and preset are what trigger the rule. | Pin a ruff with the fix corrected, or leave `TC` rules' unsafe fixes off in the preset until then. Add "never run `--unsafe-fixes` over `lazy import`" to `python.md`. |
| G6 | `layout.stacks-in-own-folders` | Moving to `backend/` and `frontend/` rewrites every path in the justfile, hooks, docs, tests, `ogy.yml` and skills. The row is graded "owner" and the remediation is two `git mv` lines plus "fix each path the move breaks". | A `blueprint migrate layout` command that does the move and rewrites the paths it renders, and lists the ones it cannot (docs, tests). Or a row variant "python at root is allowed when the repo has one Python code base and a `ui/`" if the move is not wanted. |
| G7 | `framework.mcp.surface-integrity` | A **provisional** row ("written, not yet proven in a second repo") fails a consumer that cannot satisfy it. The shelf's own `docs/missions/verbs/probe-ogy.md` lists six blockers: a sync verb answers `internal_error` on MCP, variadic positionals (`find a b c`) cannot be declared, global flags before the command, `Result{exit_code, output}` is lost, importing `verbs` pulls FastMCP into the CLI, `argparse-mcp` itself is removed. The row still says "owner". | Mark a row whose own probe lists blockers as `waivable-by-default` until the blockers close, or link the probe from the row so the owner sees why it cannot be done today. |
| G8 | `layout.root-files-in-config` | (a) The git hooks live in the shared `.git/hooks`: after the move every other worktree and clone on a branch without `.config/pre-commit-config.yaml` fails every commit until it merges, and every clone must run `prek install -c .config/pre-commit-config.yaml`. The remediation names the install but not this window. (b) `typos` is called by a hand-written recipe and a hook; no row notices that they now need `--config ../.config/typos.toml` (typos does not search `.config/`), so the spelling gate would silently use no domain words. (c) ogy's own `ogy init` knew only a root `.pre-commit-config.yaml`; a blueprint repo is now always `.config/`. | (a) Say it in the remediation, and add a `hooks` row that fails when the installed shim names a config that does not exist in this checkout. (b) Add a row that greps recipes and hooks for a bare `typos` beside `.config/typos.toml`. (c) Tell tools that own a hook entry (ogy, any-knowledge) the path, in `docs/agents/gate.md`. |
| G9 | `stack.shell.strict-mode` | The remediation offers an override first. Three scripts needed no override: `set -euo pipefail` plus an explicit `|| status=$?` for each call whose failure is data. The override took more words than the fix. | Put the idiom in the row's remediation and require the override's reason to say why the idiom does not fit. |
| G10 | Two exception mechanisms | A shell-script exception is `[[override]]` in `.config/blueprint.toml`; every other exception is `[[tool.blueprint.waivers]]` in `pyproject.toml`, with different fields (`decided_by`, `expires` against `since`, `until`). The checker comment in `concerns/shell.py` still names `docs/blueprint/blueprint.toml`, a path the layout rows now forbid. | One mechanism, one file; fix the comment. |
| G11 | preset kinds ogy leaves off | `implicit-bool` (1396 hits) and `unused-call-result` (732 hits) are off in ogy; the check passes, so the preset does not require them, but nothing says whether "strict" means them. | Say in the preset which kinds are optional, so a consumer does not have to try them to find out. |
| G12 | `git-porcelain` | A test that wraps `RealRepo.try_run` has to restate its keyword options as a `TypedDict` (`pin`, `stdin`, `env`, `timeout`); the package exports none, and `Done` is only importable from `git_porcelain.real`. | Export `Done` and a `TryRunOptions` TypedDict from the package root. |

## How this was applied

1. Read `.config/blueprint.toml`, `[tool.blueprint.waivers]`, `[tool.shelf-preset]` and the pyrefly overrides; found no newer Blueprint than 0.33.0
   (latest tag `blueprint-v0.33.0`; main is two commits past `any-tracker-v0.1.2`, still 0.33.0).
2. Per exception: tried the real fix first; kept it only where the fix is the shelf's or the owner's.
3. Gate: `just check` (result in the hand-over message).
