# Agent instructions

- Python 3.15+, `uv`, `just`. `just install`, `just check` and `just test` are the gates.
- No `subprocess` in `src/` or `tests/`; Git goes through shelf's `git-porcelain`. YAML goes through shelf's `any-yaml`;
  hashes, Markdown anchors, test reach and MCP tools through shelf too. the banned-api table in `pyproject.toml` bans the raw libraries.
- Caps: 400 source lines per source file, 80 per function, 800 per test file. Tests are pytest functions or classes.
- Ontology, skill and checker changes: read [README](README.md) "What goes where". Every change names its eval in
  [evals/records/ledger/](evals/records/ledger) or says it is untested. Every eval follows [evals/README.md](evals/README.md),
  records included.
- Kind/field changes keep `tests/entries/test_v3_fixture_coverage.py` green: its fixtures, written through ogy, exercise every kind and field,
  with findings and work written down, or list gaps in `UNEXERCISED` with why.
- Proposed decisions stay proposed until the owner decides. Do not commit, push or publish without the owner's word.
- Consult and capture sessions (details in `skills/ogy-capture/SKILL.md`; a worked capture in `docs/thoughts/v3-capture-quickstart.md`):
  - A proposal becomes a `decision` entry (or a new option of the one that asks that question) before it is acted on.
    "No", "not now" and "removed" are an option that sets nothing; nothing is dropped silently.
  - A consult never ends with "open points". The session that receives it writes each proposal as a decision with a
    proposal before it reports; the owner is asked from `ogy review`, never from a pasted list.
  - Live capture: ogy stores no messages and no quotes. When the owner speaks, record the answer at once with a short
    paraphrase in your words: `ogy answer <base> <decision> <option> --seen <Display fingerprint> --said "<one plain line>" --where <session>`
    (`--seen`: the fingerprint `ogy review` printed for the card you showed the owner; `--until <date or time>` to postpone, at most two days ahead, the option only if they lean to one; `--note` for a hedge).
    Show each paraphrase in the read-back (`ogy show --view readback`). Never rebuild answers from a transcript later.
    Words that fit two options, or a bare `no`: ask at once.
  - Search before proposing (`ogy find`). Deleting a mechanism lists its jobs and where each one goes.
  - Before you draft a rule, decision or skill text of your own that adds a mechanism, load `elicit` and run its "Binding" section: rival readings, prior art opened, and the pre-send line.
  - Move or withdraw an entry only with a `put` batch member (`move`, `withdraw` with its `reason`); remove-and-create loses its agreements.
    Withdraw only when a requirement changes; never reuse an id. Bringing something back is a proposal for the owner, not an edit.
  - Never edit an answer or answer for the owner. Questions and answers live in decision entries; a bead only mirrors. Only under a grant
    the owner gave (a decision that delegates this one) may you answer with `--delegated <event>`; the read-back lists those answers.
  - Hand over: no repair you may fix is left in `ogy check`; show the owner the waiting count (a term awaiting the owner's yes is not yours to clear).
  - Session end: `ogy check`, `ogy show --view readback`, then the read-back opens with "Recorded today: N answers, M with a note",
    listing the answers recorded live with their paraphrases and any given for the owner under a delegation, so the owner
    can correct or veto one.
  - Write with `ogy put` (one batch for create and update); a record for an existing address names `seen`, the
    fingerprint `ogy show` printed when you read it, and is refused when the entry changed since. Never write kb YAML by hand.
- AGENTS.md is the only instructions file; there is no CLAUDE.md (owner, 2026-11-20).

<!-- BEGIN BEADS INTEGRATION v:1 profile:minimal hash:1105d646 -->
## Beads Issue Tracker

This project uses **bd (beads)** for issue tracking. Run `bd prime` to see full workflow context and commands.

### Quick Reference

```bash
bd ready              # Find available work
bd show <id>          # View issue details
bd update <id> --claim  # Claim work
bd close <id>         # Complete work
```

### Rules

- Use `bd` for ALL task tracking — do NOT use TodoWrite, TaskCreate, or markdown TODO lists
- Run `bd prime` for detailed command reference and session close protocol
- Use `bd remember` for persistent knowledge — do NOT use MEMORY.md files

**Architecture in one line:** issues live in a local Dolt DB; sync uses `refs/dolt/data` on your git remote; `.beads/issues.jsonl` is a passive export. See https://github.com/gastownhall/beads/blob/main/docs/core-concepts/sync-concepts.md for details and anti-patterns.

## Agent Context Profiles

The managed Beads block is task-tracking guidance, not permission to override repository, user, or orchestrator instructions.

- **Conservative (default)**: Use `bd` for task tracking. Do not run git commits, git pushes, or Dolt remote sync unless explicitly asked. At handoff, report changed files, validation, and suggested next commands.
- **Minimal**: Keep tool instruction files as pointers to `bd prime`; use the same conservative git policy unless active instructions say otherwise.
- **Team-maintainer**: Only when the repository explicitly opts in, agents may close beads, run quality gates, commit, and push as part of session close. A current "do not commit" or "do not push" instruction still wins.

## Session Completion

This protocol applies when ending a Beads implementation workflow. It is subordinate to explicit user, repository, and orchestrator instructions.

1. **File issues for remaining work** - Create beads for anything that needs follow-up
2. **Run quality gates** (if code changed) - Tests, linters, builds
3. **Update issue status** - Close finished work, update in-progress items
4. **Handle git/sync by active profile**:
   ```bash
   # Conservative/minimal/default: report status and proposed commands; wait for approval.
   git status

   # Team-maintainer opt-in only, unless current instructions forbid it:
   git pull --rebase
   git push
   git status
   ```
5. **Hand off** - Summarize changes, validation, issue status, and any blocked sync/commit/push step

**Critical rules:**
- Explicit user or orchestrator instructions override this Beads block.
- Do not commit or push without clear authority from the active profile or the current user request.
- If a required sync or push is blocked, stop and report the exact command and error.
<!-- END BEADS INTEGRATION -->

<!-- BEGIN BEADS CODEX SETUP: generated by bd setup codex -->
## Beads Issue Tracker

Use Beads (`bd`) for durable task tracking in repositories that include it. Use the `beads` skill at `.agents/skills/beads/SKILL.md` (project install) or `~/.agents/skills/beads/SKILL.md` (global install) for Beads workflow guidance, then use the `bd` CLI for issue operations.

### Quick Reference

```bash
bd ready                # Find available work
bd show <id>            # View issue details
bd update <id> --claim  # Claim work
bd close <id>           # Complete work
bd prime                # Refresh Beads context
```

### Rules

- Use `bd` for all task tracking; do not create markdown TODO lists.
- Run `bd prime` when Beads context is missing or stale. Codex 0.129.0+ can load Beads context automatically through native hooks; use `/hooks` to inspect or toggle them.
- Keep persistent project memory in Beads via `bd remember`; do not create ad hoc memory files.

**Architecture in one line:** issues live in a local Dolt DB; sync uses `refs/dolt/data` on your git remote; `.beads/issues.jsonl` is a passive export. See https://github.com/gastownhall/beads/blob/main/docs/core-concepts/sync-concepts.md for details and anti-patterns.
<!-- END BEADS CODEX SETUP -->

<!-- BEGIN OGY -->
## Knowledge base (ogy)

The requirements knowledge base is the folder `docs/kb/`: `base.yml` beside `entries/<kind>/<id>.yml` and `entries/history/`
(the answer events). Change it only through ogy (CLI or MCP); never edit its YAML by hand.
- Run `just ogy show --view context docs/kb` first, before reading code or writing a sentence: it prints the constitution
  (the principles every decision is judged against; cite one with `because`), the glossary and the work counts. Use the words it prints.
  `just ogy check docs/kb` shows where things stand; `just ogy find docs/kb <words>` searches (search before you propose);
  `just ogy show <address> docs/kb` reads one entry.
- Before you create an entry of a kind, read `just ogy show --view schema <kind> docs/kb` (`all` for every kind): its fields, links and one
  real entry. These facts live only in the kind definitions, so read them there and never from memory.
- The constitution is small and never only grows: a new principle comes as one decision whose options add it, replace a named
  principle, sharpen a named principle, or set it `null`. When two principles pull apart on a real decision, that decision cites
  both and proposes a sharper sentence for each.
- Add and change entries with ONE command, `just ogy put docs/kb --file batch.json`: a batch of create, patch, move and withdraw members,
  checked together and written whole or not at all (`--preview` shows it first). A patch for an address that exists names
  `seen`, the fingerprint `just ogy show` printed when you read it; a changed entry is refused: show it again. A choice goes in with `just ogy answer`.
- Reads see the worktree by default; a gate script reads a commit with `--rev HEAD`.
- Every write is checked; fix what it refuses. Run `just ogy check docs/kb` before you hand over. Its holes and waiting are work
  left, not errors; a malformed base or a repair is an error. Exit codes: 0 ok, 1 findings, 2 usage.
- Every sentence the person says (an idea, a pain, a task, a complaint, a technology change) is a decision that heard it, with its readings
  as options and a `proposal.heard` paraphrase; search first (`just ogy find`): a decision that already asks the same question gets a new
  option instead. The starter-card mechanism of v1 is decided in `decision/v3-starter-card`.
- Only the owner answers a decision. Never answer for the owner; an answer under a grant carries `--delegated <event>` and the read-back lists it.

### The shelf — shared micro-software you consume

This project consumes **the shelf** (`github.com/yoselabs/shelf`) — shared, ownable,
contract-guaranteed software pieces, pinned in `pyproject.toml` by git tag. Reach for it before
hand-rolling substrate; adopt only if **DEEP · STABLE · WINS**; contribute back by *promotion*.

**Three things fire the loop**, not one: substrate glue you are about to write; a bug whose root
cause was a *dependency's* behaviour; and — the quiet one — a dependency that worked fine and was
merely **verbose**, where you wrote an expression and thought "why isn't this a method?". "Stop
caring about X" includes how much you must type to use X. Promote the **thing** a domain has (a type
the consumer holds), name it `any-<domain>`, never `<lib>-extra`.

**Full behaviour = the shelf loop.** Resolve it **once per session, lazily** — the first time you
consider adopting or promoting substrate, never at startup:

1. Find the local clone: `$SHELF_HOME` → `../shelf` → `~/Workspaces/shelf`.
2. If absent (greenfield), clone it once: `git clone https://github.com/yoselabs/shelf ~/Workspaces/shelf`.
3. Read `<shelf>/docs/agent-loop.md` and follow it. Load once; cache for the session.

Never hit GitHub to start a session or to write code — only to clone (once) or during an actual
adopt/promote (a lazy `git pull` at that checkpoint). Never commit a local `path=`/editable shelf
source (the commit guard blocks it).
<!-- END SHELF RESOLVER BLOCK -->

## Repo rules that moved out of docs/agents

The blueprint renders `docs/agents/` whole from the any-knowledge templates; the text below was ogy's own in the old files.

- In ogy the knowledge base (`docs/kb/`) replaces `CONTEXT.md` and `docs/adr/`: there is no CONTEXT.md and no ADR folder here, and
  terms and decisions are KB entries written through `ogy`. This overrides what the rendered `docs/agents/domain.md`,
  `architecture.md` and `working-with-agents.md` say about CONTEXT.md and ADRs.

- Domain language and decisions live in the knowledge base (`docs/kb/`), written and checked by `ogy`: the glossary is
  `just ogy show --view context docs/kb` (one canonical name per concept; each term has `says` and `avoid`; use these names in code, tests, beads
  and commits); decisions are `decision` entries (`just ogy find docs/kb <words>`, `just ogy show <address> docs/kb`); write with
  `just ogy put` and `answer`; never edit the YAML by hand; `just ogy check docs/kb` before handing over. Draft a decision as a
  proposal; only the owner answers.
- Layers (import-linter, `[tool.importlinter]` in `pyproject.toml`, `just arch`): entry (`ogy.__main__`, `ogy.entry`) -> `adapters` (`ogy.adapters.mcp_server`, the only module importing fastmcp, mcp; then `ogy.adapters.cli`, one `verbs.App` read by the CLI and by MCP; then the verb modules `ogy.adapters.cli_*`, each verb declared once with `verbs.read` or `verbs.write`) -> the feature folders `write` (put, answer) -> `review` | `show` (independent) -> `check` -> the core, which imports no feature: `effective` (what is in force) -> `storage` (the base on disk and in Git) -> `events` (durable history) -> `entries` (records, values, identities). No cycles between folders or between modules. A new module goes in one of these folders; `tests/<folder>/` mirrors them (`tests/repo/` tests the repository itself). The MCP contract is `tests/contracts/test_v3_tool_list.py`.
- bd in a git worktree resolves the main checkout's `.beads`, not the worktree's, unless `BEADS_DIR` is set
  (`BEADS_DIR=<worktree>/.beads bd ...`); check with `bd where` before the first write. `bd config set` edits the tracked
  `.beads/config.yaml`; a `git checkout` silently reverts it. Every bead still to be started needs acceptance criteria
  (`just beads-lint`); an idea without criteria is deferred (`bd defer`), not open.
- Scratch: `just scratch <lane>` creates and prints your own folder under the session scratch root and refuses one that exists; keep every temporary file there, never in a folder another lane uses. (`docs/agents/working-with-agents.md` is rendered from the blueprint template, so the line lives here.)
- A shell script that must run on after a failure is excused by an `[[override]]` (`id = "stack.shell.strict-mode"`) in
  `.config/blueprint.toml`.

<!-- blueprint:begin -->
## Working agreement (managed by blueprint; do not edit between the markers)

Done = the bead's scenarios green and `just check` green. Never `--no-verify`. Code commit/push only on the owner's yes.
Task sync is always allowed, including under "don't push"; keep auto-push enabled.
Gate: `just check`, bare (no `|`, `>`). Run before `git push`; the hook then skips. One run per tree: never again on an unchanged tree. `just preflight` (about a minute) after writing the first implementation file and again before reporting: the quick steps and the whole-repo rules the gate shows last. Slow → background. Red → read its log, don't re-run. While fixing a red step, rerun only it with `just <step>`, then the whole preflight once at the end; otherwise never run parts alone. Verify with the repo's `just` recipes, never the tools raw (`uv run ruff`, `pyrefly`, `pytest`): a raw call skips the gate's receipts and its flags drift from the gate's.
Search with `rg`, never `grep` or `find`. No `head` or `tail` on gate or test output without need.
Read a file below when its trigger applies, not before.

| file | read when |
|---|---|
| [docs/agents/constitution.md](docs/agents/constitution.md) | before changing anything: how work is done here |
| [docs/agents/working-with-agents.md](docs/agents/working-with-agents.md) | at session start and handoff: loop, rules, survey |
| [docs/agents/gate.md](docs/agents/gate.md) | when a check fails, or you add one or touch hooks |
| [docs/agents/testing.md](docs/agents/testing.md) | before writing or changing any test |
| [docs/agents/architecture.md](docs/agents/architecture.md) | before adding a module, dependency or layer |
| [docs/agents/issue-tracker.md](docs/agents/issue-tracker.md) | before creating, claiming or closing work (`bd`) |
| [docs/agents/editing.md](docs/agents/editing.md) | before changing more than three sites at once |
| [docs/agents/domain.md](docs/agents/domain.md) | before naming a concept or recording a decision; index: `docs/adr/INDEX.md` |
| [docs/agents/agent-briefs.md](docs/agents/agent-briefs.md) | before briefing an in-session coding agent, and before merging its branch |
| [docs/agents/writing-for-agents.md](docs/agents/writing-for-agents.md) | before writing text an agent reads: AGENTS.md, docs/agents, a skill, a prompt, a helper's brief |
| [docs/agents/python.md](docs/agents/python.md) | before writing or changing python code |
| [docs/agents/shell.md](docs/agents/shell.md) | before writing or changing shell code |

Run `/blueprint` to audit this repo's setup; it changes nothing until the owner says yes.
<!-- blueprint:end -->
