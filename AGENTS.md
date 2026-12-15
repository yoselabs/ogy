# Agent instructions

- Python 3.15+, `uv`, `just`. `just install`, `just check` and `just test` are the gates.
- No `subprocess` in `src/` or `tests/`; Git goes through shelf's `git-porcelain`. YAML goes through shelf's `any-yaml`;
  hashes, Markdown anchors, test reach and MCP tools through shelf too. the banned-api table in `pyproject.toml` bans the raw libraries.
- Caps: 400 source lines per source file, 80 per function, 800 per test file. Tests are pytest functions or classes.
- Ontology, skill and checker changes: read [README](README.md) "What goes where". Every change names its eval in
  [evals/records/ledger/](evals/records/ledger) or says it is untested. Every eval follows [evals/README.md](evals/README.md) and
  adds its ledger and metrics record files (one file per record, evals/README.md).
- Kind/field changes keep `tests/test_tool_library.py` (v1) and `tests/test_v3_fixture_coverage.py` (v3) green: their fixtures,
  written through ogy, exercise every kind and field, with findings and work written down, or list gaps in `UNEXERCISED` with why.
  A v1 rename or drop is declared in the kind file for `ogy migrate` (README, "Kind changes").
- Proposed decisions stay proposed until the owner decides. Do not commit, push or publish without the owner's word.
- Consult and capture sessions (v5, proposed; details in `skills/ogy-capture/SKILL.md`):
  - A proposal becomes a `decision` entry (or a new option of the one that asks that question) before it is acted on.
    "No", "not now" and "removed" are an option that sets the address to `null`; nothing is dropped silently.
  - A consult never ends with "open points". The session that receives it writes each proposal as a decision with a
    proposal before it reports; the owner is asked from `ogy review`, never from a pasted list.
  - Live capture: ogy stores no messages and no quotes. When the owner speaks, record the answer at once with a short
    paraphrase (`said`: one plain line in your words, fitted to the decision) and show it to the owner in the read-back:
    `ogy reply "<grammar line>" --said ... --where ...` for a review round, `ogy answer <decision> <option> --seen <fingerprint> --said ...
    --where ...` for a choice (`--seen`: the decision's fingerprint as `ogy show` printed it when you showed the owner) (one per decision when one sentence decides several). Never rebuild answers from a
    transcript later. Words that fit two options, or a bare `no`: ask at once.
  - With every answer, write the chosen option's `decided`: one line under 25 words fusing question and answer, worded as
    a professional writes it (`ogy answer ... --decided "..."`, or `ogy put` on `<decision>/option/<id>`); unwritten it is
    `unstated` work. Work items, `ogy show` and the board print it instead of the question.
  - Natural words that do not parse as the reply grammar ("Fine, go ahead, I suppose."): give your reading as the grammar
    line, `ogy reply "yes all" --said "<paraphrase>" --where ... --round <id> --note "<hedge, paraphrased>"`.
  - Search before proposing (`ogy find`, `ogy history`). Deleting a mechanism lists its jobs and where each one goes.
  - Before you draft a rule, decision or skill text of your own that adds a mechanism, load `elicit` and run its "Binding" section: rival readings, prior art opened, and the pre-send line.
  - Change an entry's area only with `ogy move <address> <area>`; remove-and-put loses its agreements. A move records
    nothing (Git keeps it) and rewrites every address in the same write; a migration never removes an entry
    (it takes out only a removed item for an entry the base never had, which no removal writes now).
  - Remove only when a requirement changes, with `ogy remove --why <decision or words>`; never edit a `removed.yml`,
    never reuse an id. Bringing something back is a proposal for the owner, not an edit.
  - Never edit an answer or answer for the owner. Questions and answers live in decision entries; a bead only mirrors.
  - Hand over: no error you may fix is left in `ogy check`; show the owner the waiting count (a term awaiting the owner's
    yes is not yours to clear) and what `ogy dropped` lists.
  - Session end: `ogy check`, `ogy dropped`, then the read-back opens with "Recorded today: N answers, M with a note",
    listing the answers recorded live with their paraphrases and any given for the owner under a delegation, so the owner
    can correct or veto one.
  - Write with `ogy put` (one batch for create and update; new, untested); a record for an existing address names `seen`, the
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

The requirements knowledge base is the folder `docs/kb/`: `constitution/`, `product/<area>/` and `software/<area>/`, nothing else
at its top. Each layer has the area `shared` (`product/shared/`): only the terms, actors and enums that two of its areas use live
there; everything else lives in the area that owns it. Change it only through ogy (CLI or MCP); never edit its YAML by hand.
- Run `just ogy glossary` first, before reading code or writing a sentence: it prints the constitution (the principles every decision is
  judged against; cite one with `because`), then the glossary: the shared terms, then each area's (`<layer>/<area>/glossary.yml`);
  `just ogy glossary <layer>/<area>` prints one area's terms with the shared ones it reads. Read both; use the words it prints. A term's
  fields are printed by `just ogy kinds term`; it needs no source. A word one area uses goes in that
  area's glossary, one that two areas use in the `shared` area of their layer. `just ogy status` shows where things
  stand; `just ogy find <words>` searches live and removed entries (search before you propose); `just ogy show <address>` reads one.
- Before you create an entry of a kind, read `just ogy kinds <kind>`: what it is, its guidance (when to use it rather than its
  neighbours: an actor, a lifecycle state or an attribute) and its fields and links, with the kinds each link may name; these facts
  live only in the kind files, so read them there and never from memory. `just ogy kinds --map` prints the whole ontology on one screen by its groups (why, data, flows, build, record), with its rules.
- The constitution is small and never only grows: a new principle comes as one decision whose options add it, replace a named
  principle, sharpen a named principle, or set it `null`. When two principles pull apart on a real decision, that decision cites
  both and proposes a sharper sentence for each.
- Add and change entries with ONE command, `just ogy put`: one or many records, JSON or YAML, as arguments, `--file` or standard input
  (`just ogy put '[{"address": "<layer>/<area>/<kind>/<id>", "says": "..."}]'`). An address that exists is changed (`"field": null` removes a
  field), a new one is added; the whole call is checked together (a decision may come with the entries its options set) and written whole
  or not at all. A record for an address that exists names `"seen": "<fingerprint>"`, the fingerprint `just ogy show <address>` printed
  when you read it (a decision's covers its options and what they set); a changed entry is refused: show it again. A choice goes in with `just ogy answer`, a reply to a review round with `just ogy reply "<grammar line>"`;
  `just ogy remove --why` always says why (a decision address, or plain words); remove only when a requirement changes,
  never to reorganise. To change an entry's area use `just ogy move <address> <area>` (`<layer>/<area>` to change the layer too): the id
  and the owner's agreements stay, every address follows in the same write, and nothing is recorded (Git keeps it); never remove
  and put again.
- A newer ogy may rename or drop a field of a kind, rename a kind, or move a kind out of a fixed folder (the kind file says
  `renamed: {old: new}`, `dropped: [...]`, `was: {kind: <old>}` or `moved_from: <folder>/<file>`); `just ogy check` then reports `needs-migration`. Run `just ogy migrate`, never a hand
  edit: it renames and moves in one write and keeps the owner's agreements and the built lines current; a dropped field that held a
  value is printed, and that entry comes back to the owner as changed. What it moved lands in `product/shared`: `just ogy move` each
  entry to the area that uses it.
- Reads see the worktree by default (`--rev .`); a gate script reads a commit with `just ogy --rev HEAD check`. The flags `--repo --rev --ontology`
  go before or after the command: `just ogy show <address> --rev HEAD`.
- Work goes in stages, one layer at a time: an agent writes its own layer, stops there and hands over with `just ogy work <its layer>`
  (what its layer still owes) and `just ogy work <next layer>` (what it leaves to the next). A row with no handler or interface yet is
  work the next layer owes, not a fault; the hazard pass never demands every dependency up front.
- Every write is checked; fix what it refuses. Run `just ogy check` before you hand over: every finding is an error, there are no
  warnings. Exit codes: 0 ok, 1 findings, 2 usage, 3 refused, 4 not found.
- Every area folder holds its `area.yml` (`says`: what the area covers; `unlike`: what belongs in a neighbouring area); a put
  into a new area brings it in the same call:
  `just ogy put '[{"address": "product/<area>/area/<area>", "says": "..."}]'`. The person who decides is
  `product/shared/actor/owner` and the agent is `product/shared/actor/agent`, which `just ogy init` starts with; link to them, never
  make a second actor for the same person.
- Every sentence the person says (an idea, a pain, a task, a complaint, a technology change) starts as a starter card: one
  decision that heard it, whose options are its readings, written into the inbox area of its layer: `product/inbox`, always for the first
  sentence; `software/inbox` for a later one about the software alone. Never guess the area, the reason or the kind first. Search first
  (`just ogy find <words>`): a decision that already asks the same question gets a new option instead. The readings are only those
  the person's words support, plus `relayed` and `task`: `pain` (what goes wrong, with the one goal that answers it), `relayed` (a result wanted with no pain
  named, or given to me: the reason not known; the heard line keeps the owner's wording), `task` (a plain task: every address `null`).
  A change to code that exists is no reading: ogy finds the code. Every option names the same addresses and gives each the
  same fields; the proposal picks one and `heard` paraphrases the sentence; what it sets is written in the same call. For
  "checkout is broken":
  `just ogy put '[{"address": "product/inbox/area/inbox", "says": "Starter cards: sentences the person said, before the owner says what each one is."},
  {"address": "product/inbox/decision/checkout-broken", "because": ["unknown"], "question": "What does the sentence checkout is broken ask for?", "options": {
  "pain": {"label": "A pain to relieve, with the goal that answers it", "decided": "Checkout is broken names a pain, buyers cannot finish checkout, and the goal that relieves it.", "sets": {"product/inbox/pain/checkout-fails": {"says": "Buyers cannot finish checkout."}, "product/inbox/goal/checkout-works": {"says": "Buyers finish checkout.", "because": ["product/inbox/pain/checkout-fails"]}}},
  "relayed": {"label": "Given to me; the reason is not known", "decided": "Checkout is broken is a goal given to me; its reason is not known yet.", "sets": {"product/inbox/pain/checkout-fails": null, "product/inbox/goal/checkout-works": {"says": "Buyers finish checkout.", "because": ["unknown"]}}},
  "task": {"label": "A plain task: nothing to keep", "decided": "Checkout is broken is a plain task; the knowledge base keeps nothing of it.", "sets": {"product/inbox/pain/checkout-fails": null, "product/inbox/goal/checkout-works": null}}},
  "proposal": {"chose": "pain", "why": "The words name what goes wrong.", "heard": "Checkout is broken"}},
  {"address": "product/inbox/pain/checkout-fails", "says": "Buyers cannot finish checkout."},
  {"address": "product/inbox/goal/checkout-works", "says": "Buyers finish checkout.", "because": ["product/inbox/pain/checkout-fails"]}]'`
  A decision names one or more reasons in `because`, and `put` refuses a new one without; a starter card that heard a sentence gives
  `because: ["unknown"]`, a side wait that stops nothing (rule software/ontology/rule/starter-card-reason): the sentence stays in
  `heard`, never in `because`, and the reason comes later from an option that sets it.
  Every option carries its `decided` line (one line under 25 words, the question and that answer fused), and an option that
  sets a goal gives its `because` in the same option: the pain for `pain`; `["unknown"]` for `relayed` (the
  reason is owed: it waits on the side line and stops nothing; when it comes, add an option that sets it and propose that,
  never guess it). A put without them is refused. The owner answers it in `just ogy review`; the answer writes or removes what
  the chosen option sets, the goal's reason with it. Last, `just ogy move` the card and each entry it set to
  their area (a new area brings its `area.yml` first); the inbox then holds no entry. A detail said in passing inside an
  agreed goal (the dog is called Kolbaska) is no card: write the entry it belongs to with a decision whose options set it or
  `null` and whose proposal carries `heard`; it stops nothing.
- ogy stores no messages and no quotes. When the owner speaks, record the answer at once with a short paraphrase:
  `just ogy answer <decision> <option> --seen <fingerprint> --said "<one plain line>" --where ai:<agent>/<session-id>` (`--seen`: the
  decision's fingerprint as `just ogy show <decision>` or the review card printed it, the one you showed the owner; `--note` for a hedge or condition), or
  `just ogy reply "<grammar line>" --said "..." --where ...` for a review round (only a person agrees; an agent's answer carries `--delegated`). Show each
  paraphrase to the owner in the read-back. A proposal that rests on what the owner said carries a paraphrase (`proposal.heard`),
  so the review reads "You said (paraphrased): .... Read as B." and one yes records the answer.
- Never answer for the owner. Only when the owner said "decide on my behalf" for a scope (an answer the person gave to a decision),
  answer with `just ogy answer ... --delegated <that decision>`; `just ogy dropped` lists those answers, and you list them to the
  owner at session end.
<!-- END OGY -->

<!-- BEGIN SHELF RESOLVER BLOCK — managed by shelf's onboarding; safe to re-run -->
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
  `just ogy glossary` (one canonical name per concept; each term has `says` and `avoid`; use these names in code, tests, beads
  and commits); decisions are `decision` entries (`just ogy find <words>`, `just ogy show <address>`); write with
  `just ogy put`, `answer`, `reply`; never edit the YAML by hand; `just ogy check` before handing over. Draft a decision as a
  proposal; only the owner answers.
- Layers (import-linter, `[tool.importlinter]` in `pyproject.toml`, `just arch`): entry (`ogy.__main__`, `ogy.entry`) -> adapter
  (`ogy.mcp_server` and `ogy.v3.mcp_server`, the only modules importing fastmcp, mcp, argparse_mcp) -> CLI (`ogy.cli`) -> commands (`ogy.commands`) ->
  operations and the other `ogy.*` modules (acyclic siblings). A new module is placed in the map on purpose; the v3 MCP contract is `tests/contracts/test_v3_tool_list.py`.
- Every command answers `--help` with its usage and changes nothing, and refuses an unknown flag (ADR 0025): `parse_args`, never
  `parse_known_args`; keep `add_help`. Each console script has a test running it with `--help`.
- bd in a git worktree resolves the main checkout's `.beads`, not the worktree's, unless `BEADS_DIR` is set
  (`BEADS_DIR=<worktree>/.beads bd ...`); check with `bd where` before the first write. `bd config set` edits the tracked
  `.beads/config.yaml`; a `git checkout` silently reverts it. Every bead still to be started needs acceptance criteria
  (`just beads-lint`); an idea without criteria is deferred (`bd defer`), not open.
- A shell script that must run on after a failure is excused by an `[[override]]` (`id = "stack.shell.strict-mode"`) in
  `.config/blueprint.toml`.

<!-- blueprint:begin -->
## Working agreement (managed by blueprint; do not edit between the markers)

Done = the bead's scenarios green and `just check` green. Never `--no-verify`. Commit only on the owner's yes.
Gate: `just check`, bare (no `|`, `>`). Run before `git push`; the hook then skips. Slow → background. Red → read its log, don't re-run. Never run parts alone.
Read a file below when its trigger applies, not before.

| file | read when |
|---|---|
| [docs/agents/constitution.md](docs/agents/constitution.md) | before changing anything: how work is done here |
| [docs/agents/working-with-agents.md](docs/agents/working-with-agents.md) | at session start and handoff: loop, rules, survey |
| [docs/agents/gate.md](docs/agents/gate.md) | when a check fails, or you add one or touch hooks |
| [docs/agents/testing.md](docs/agents/testing.md) | before writing or changing any test |
| [docs/agents/architecture.md](docs/agents/architecture.md) | before adding a module, dependency or layer |
| [docs/agents/health.md](docs/agents/health.md) | before planning a bead: the trends that say slicing is failing |
| [docs/agents/issue-tracker.md](docs/agents/issue-tracker.md) | before creating, claiming or closing work (`bd`) |
| [docs/agents/editing.md](docs/agents/editing.md) | before changing more than three sites at once |
| [docs/agents/domain.md](docs/agents/domain.md) | before naming a concept or recording a decision; index: `docs/adr/INDEX.md` |
| [docs/agents/writing-for-agents.md](docs/agents/writing-for-agents.md) | before writing text an agent reads: AGENTS.md, docs/agents, a skill, a prompt, a helper's brief |
| [docs/agents/python.md](docs/agents/python.md) | before writing or changing python code |
| [docs/agents/shell.md](docs/agents/shell.md) | before writing or changing shell code |
| [docs/agents/mcp.md](docs/agents/mcp.md) | before writing or changing mcp code |

Run `/blueprint` to audit this repo's setup; it changes nothing until the owner says yes.
<!-- blueprint:end -->
