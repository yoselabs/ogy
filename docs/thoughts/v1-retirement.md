# v1 retirement inventory (proposal, bead ogy-9c1q)

Status: **proposed**. The owner agrees this list (phase 5 gate, [roadmap](roadmap.md)); nothing is deleted by this document.
Owner rule, 2026-12-14: one version of everything, and v1 fully gone after phase 5.

How to read it. Each row is one v1 thing. "Where the job goes" cites a row of [design-v3 §9](rethink/design-v3.md) (kinds and
commands), §3 (checks), §3 "Computed work" (work statuses) or says `dropped, because ...`. A row marked **(not in §9)** is not
covered by the §9 map and needs the owner's word before it goes. Sources of the lists: `src/ogy/commandnames.py` (commands),
`src/ogy/ontologies/software/kinds/` (kinds), `src/ogy/model.py` `Problem` (check codes), `src/ogy/receipts.py` `Status` (work
statuses), `skills/*/SKILL.md` (sections), `src/ogy/mcp_server.py` (MCP tools), `tools/`, `src/ogy/web`, `ui/`.

Order of removal is a separate proposal (see "Order" at the end); this file answers only "where does each job go".

## 1. Commands (26 verbs; v3 has 6: put, answer, review, show, find, check)

| v1 command | Where the job goes (design-v3 §9 "Commands") |
|---|---|
| agent-hook | Cut as a verb: a reminder adapter calling show/check. |
| anchors | Cut from ogy: a shared Markdown utility (shelf), no requirements command. |
| answer | Kept: v3 `answer`, single or batch choice and fill-in. |
| check | Kept: v3 `check`, explicit snapshot, built-check readiness, unbuilt checks disclosed. |
| diagram | Derived: a renderer over flows and states. |
| diff | Derived: `show` between snapshots for meaning; ordinary Git for textual diffs. |
| dropped | Derived: `show` disclosure and read-back of delegated answers, notes and removals. |
| find | Kept: v3 `find`, live and removed meanings. |
| glossary | Derived: `show` opens with the constitution, then the words. |
| history | Merged: `show`/`find` over stable identity and durable history, including uncommitted events. |
| hook | Cut as a verb: a gate adapter calling `check` on the intended snapshot. |
| impact | Derived: `show` reverse typed dependencies, reasons separated from impact. |
| init | Merged: a `put` bootstrap batch; integration installation stays explicit and outside core. |
| kinds | Derived: generated help through `show`/help, including nested records. |
| mcp | Cut as a verb: transport over the same six operations (bead ogy-4kq5: argparse-mcp over the six v3 parsers). HTTP pinning, tool annotations and error translation of `mcp_server.py` are rewritten for the six tools. |
| migrate | Merged: the converter produces a previewed ordinary `put` batch; no separate writer. |
| move | Merged: `put` relocation, id and meaning preserved. v1 `move` can also rename an identifier (`cli.py`); that capability is retired, because v3 identity is permanent. |
| put | Kept: one atomic candidate writer. |
| remove | Merged: `put` withdrawal/removal preview; approved removal through `answer`. |
| reply | Merged: `answer` with the display fingerprint and card selection (`review` stores nothing between commands; `answer` keeps the receipt after validation). |
| review | Kept: v3 `review`, exact content and effects before approval. |
| serve | Cut as a verb: local service/board transport with the same authority checks (see board, section 8). `serve --out` (the static HTML export, `ops.py`, `view.py`, `viewpage.py`) is a separate mechanism from the React board and is dropped unless the owner keeps it (section 8). |
| show | Kept: v3 `show`, opening context and focused computed views. |
| stamp | Cut: no universal build ledger; contracts are declarations, checks deferred (decisions `v3-proposed-sections`, `v3-ready-unbuilt-checks`). |
| status | Derived: `show` overview from the work model. |
| work | Derived: `check` findings and `show` work; no universal implementation-status claims. |

## 2. Kinds (31; v3 has 7: area, term, pain, decision, parameter, actor, flow)

| v1 kind | Where the job goes (design-v3 §9 "Kinds") |
|---|---|
| actor | Kept: actor, with a typed nature or unknown. |
| answer | Merged: tool-history answer event; the current answer is derived on the decision. |
| area | Kept: area; placement independent of identity. |
| attribute | Merged: term.facts and read/write links; the scalar storage schema stays in code. |
| capability | Merged: flow before its steps are designed. |
| case | Merged: automatic guarded outcome. |
| choice | Merged: person-selected guarded outcome. |
| decision | Kept: decision with sparse alternatives and an independent proposal. |
| dependency | Merged / cut: outside behaviour becomes an actor; package pins live in the manifest. |
| effect | Merged: outcome/step writes, moves and destinations; database transaction detail goes to code, consequential atomicity to policy. |
| end | Merged: explicit labelled completion destination and call outcome coverage. |
| entity | Merged: term with optional owned facts and states. |
| enum | Merged: parameter with a list value and a `one of` unit. |
| goal | Merged: pain.wanted; distinct remedy results may be policy decisions. |
| handler | Cut: code owns implementation; optional `verify` declares a contract whose check is deferred. |
| input | Merged: entry route plus fact writes; business absence rules become decisions. |
| interface | Merged: flow entries for starts and interactions; detailed screen composition goes to design/code. |
| option | Merged: decision.options. |
| pain | Kept: pain, optionally with wanted. |
| principle | Merged: a settled decision in the distinguished constitution area. |
| proposal | Merged: decision.proposal. |
| quantity | Kept, renamed parameter: exact value and unit. |
| rule | Merged: applicable policy decision; literal values become a parameter. |
| setting | Cut / merged: runtime binding to code; agreed default to a parameter; override permission to a decision. |
| state | Merged: term.states. |
| step | Merged: flow.steps with a stable key. |
| term | Kept: term, canonical word is its id. |
| timeout | Merged: timed outcome with `after` as a parameter. |
| transition | Merged: outcome-owned Move; reverse state exits derived. |
| workaround | Cut / merged: adapter detail to code; observable consequence to flow/decision/parameter. |
| workflow | Kept, renamed flow. |

Also v1 and not a kind: `src/ogy/ontologies/software/ontology.yml` (declared layers and common fields) is replaced by the v3
schema in code (`src/ogy/v3/schema.py`); `starts.yml` only seeds the owner and agent actors (no starter cards), which become a
`put` bootstrap batch; `src/ogy/ontologies/software/agents.md` (the template of the KB block `ogy init` writes into AGENTS.md)
is rewritten for the v3 verbs in phase 5. **(not in §9)** confirm all three.

## 3. Checks

v1 has 69 check codes (`Problem`); v3 has 17 claim checks, 6 hints and 3 refusal classes (design-v3 §3, §10). Every code, with the
v3 check or refusal that keeps its job, or the reason it is dropped. A code is dropped when v3 deliberately allows what it
refused: v3 saves incomplete candidates and refuses only R1 to R3 (design-v3 §3 "Refusals"; v1 `writes.py` refused any new finding).

| v1 code | Where the job goes |
|---|---|
| bad-yaml, bad-path, bad-shape, bad-name, unknown-kind, unknown-field, wrong-type, bad-key, bad-snapshot | R1: unreadable format, invalid shape, unknown field, wrong type (v3 reader and `transactions.py`). |
| missing-field | Split: mandatory shape and identity are R1; missing meaning (a reason, a value) is a structural finding (C4a, C6a), not a refusal, since a draft may omit it (design-v3 §3). |
| duplicate-id, id-reused | R1: identity collision or reuse. |
| two-homes | C9d: competing decisions that set the same fields or contradict on existence (`settle.py`); v3 narrows it to incompatible effective prescriptions without explicit supersession. It is not about file placement. |
| bad-layer, layer-direction, product-area | Dropped, because v3 has one entry shape and `area`, not layers (§2, design-v3 §1). |
| shared-by-one | Dropped: design-v3 §1 retires the shared area. |
| missing-entry | The layer-folder convention goes; resolving an owning area survives as C1a (missing target of a patch or create). |
| bad-link, link-kind, dangling-link, ambiguous-link, link-to-removed | C1a: missing, removed, wrong-kind or wrong-parent target. |
| link-cycle | Checks fields declared `acyclic` (`interface.includes` only); dropped with interface composition. C4b is a different check (rooted reasons; a cycle with an outside root passes). |
| dangling-address, named-bare, unknown-command | Prose and source-citation lints (`textrefs.py`): dropped, because v3 keeps meaning in typed fields and links rather than addresses and commands inside sentences. **(not in §9)** confirm. |
| unmet-requirement | Generic relational constraints from kind files (`requires.py`): each shipped requirement maps by behaviour to C1a, C5a to C5g or C6c, or is dropped with its kind. A per-requirement table is a phase 5 task. |
| missing-proof, bad-built, bad-src, missing-code, missing-doc | C1c and V1a/V1b (not built); built lines and evidence are cut with `stamp`. |
| no-evidence | `evidencecheck.py` asks whether an entry is grounded: the surviving obligations are the reason checks C4a to C4c. Source grounding is C1c (not built). |
| one-of | The exclusive `attribute.type`/`attribute.of` choice; goes with `attribute`, scalar storage schema in code. |
| one-part | A generic ontology constraint no shipped kind declares; dropped. |
| step-shape, unreachable, no-path-to-end, end-unreached, uncovered-end, never-started | C5a to C5g (flow shape, outcomes, destinations, call coverage, states). |
| unmatched-placeholder, too-long, term-too-long | Dropped: they police v1 text conventions. **(not in §9)** confirm. |
| outdated-decided | Dropped, with `decided_of`/`decided` stamps (decision text is derived in v3). |
| set-edited-no-answer | R3: an effective answer is never replaced directly; a pending change waits (C10a). |
| edited-append-only | R3: protected history. |
| stored-state | R1: an authored computed-status field is an unknown field (design-v3 "Computed work": no status is stored or accepted as YAML). |
| bad-delegation | R3: authority and delegation scope. |
| no-proposal | Dropped, because v3 permits an absent proposal. |
| not-in-force | C10a with the effective answer. |
| trial-answer | Dropped, with the v1 trial (`trial.py`): v3 saves incomplete candidates. |
| reason-twice | Duplicated reason ownership; dropped, since C4 does not enforce it. **(not in §9)** confirm. |
| equal-at | Dropped: explicit supersession, not timestamps, decides precedence (C9d). |
| uneven-options | Dropped: v3 deliberately allows sparse alternatives (design-v3 §9 "option", §5). |
| names-sibling-option, label-names-unset, typed-fact | Prose checks (`typedfacts.py`); dropped, because typed values are C6a and option names are ids. |
| word-clash, avoided-word | C2b, C3a hints (not built). |
| duplicate-says | Compares normalised sentences across entries (`lints.py`); dropped, or partly C2b (duplicate owners hint, not built): term identity does not stop identical text under different ids. |
| term-not-agreed, proposed-term, agreed-term-in-sets | Dropped: agreement of a term is a decision. |
| removed-unrecorded, bad-removed, removed-without-why | R3 and the durable history (`history_events.py`, `history_write.py`); `removed.yml` goes with `remove`. |
| needs-migration | Dropped: v3 converts through the converter (`migrate` row). |

### Work labels

`receipts.Status` has 20 members; `Work.status` also takes strings, and the producers give 47 distinct labels. All collapse to the five
computed statuses (hole, to ask, waiting, parked, settled; design-v3 "Computed work"), which are computed per work item and may
overlap. Groups:

| v1 labels | Where the job goes |
|---|---|
| unbuilt, changed, removed, code changed since captured, cited code gone, cited code moved, cited code names several places, document changed since captured, citation not recorded, receipt of an uncited place, answered since built, uncaptured, kind undeclared, recheck | Dropped: build ledger measures (`stamp` row); `recheck` follows reach (`reach.py`, `marks.py`), also cut. |
| changed by a later decision, cites a changed decision | Propagation of a changed decision to the decisions that cite it (`changed.py`): dropped, because C10a only compares a claimed meaning with the effective answer and does not reopen dependents. **(not in §9)** owner decides whether a v3 successor is wanted. |
| unoffered | An interface omitting a choice: no exact successor (C5c covers a missing outcome or destination, not interface-to-choice coverage). **(not in §9)** |
| links to an entry said no to | C1a (a link to a withdrawn target). |
| unstated, uncited | v1 documentation conventions (`decided`, citations); dropped. |
| no-reason | C4a to C4c. |
| unanswered | The pain producer (`pain.yml`): C7a, the unanswered-pain hint; a decision awaiting an answer is a separate "to ask" item. |
| unhandled | Implementation handlers are cut (design-v3 §9 handler); C5d covers declared call results, a different obligation. |
| unwritten | C6c (a consumed fact has a writer). |
| unread, unused term | C6b covers only parameters; unused facts and unused glossary terms have no successor: dropped. |
| unused | Split by kind: quantity and enum become parameters and keep C6b; the rest go with their kinds. |
| unserved | Human-interaction coverage partly survives as C5h (not built). |
| no-answer-path | Failure and silence handling of a call: C5d and C5f. The repeat-safety rule in `case.yml` has no v3 successor: dropped. **(not in §9)** |
| no-capability, no-workflow, unrealized | Go with their kinds (capability, workflow, interface): C5a to C5c where the flow keeps the obligation. |
| avoided word, bare word, dangling address, label names an unset entry, list in text, named bare, names a sibling option, number in text, typed fact, unknown command | Text checks (`textwork.py`, `textrefs.py`, `typedfacts.py`): dropped (see the prose rows above), except avoided word (C3a hint). |
| inbox-left, same effect, reason outside option, sets nothing, unscoped | Dropped with the inbox, option pairs and v1 scoping. |

### Refusals (v1 has 14 mechanisms, plus `optionput`'s own two; v3 has R1 to R3)

| v1 refusal | Where the job goes |
|---|---|
| seen (`seen.py`) | R2: stale inspected target or binding; fingerprint in `put`/`answer` (design-v3 §3 R2). |
| putneeds | R1 for shape; requirement-by-requirement needs are dropped (v3 saves incomplete candidates). |
| setsedit | R3 and C10a: changed chosen effects need a new answer or stay pending. |
| changeslater | Dropped: it checks timestamp order, which explicit supersession replaces (C9d). |
| decidedstamp | Dropped, with the generated `decided` stamp (see outdated-decided). |
| optionput (`optionput.py`) | Its refusals of a missing `decided` line and of missing reasons inside option effects: dropped (`decided` is derived; reasons inside effects are C4a). |
| kindtrial | Validates proposed kind-field declarations in memory and refuses newly introduced kind lint problems. Dropped with kind-file declarations; v3 has a fixed schema in code. |
| optionpairs | v1 duplicate-effect refusal is called by `optionput.gaps` independently of scratch trials. That duplicate comparison is retired; v3 still validates effects in preview, including R1 for anonymous steps inside effects (design-v3 §6). |
| astoday | Status-quo options must name their `keeps` evidence: dropped with `keeps`, or a C1c successor (not built). **(not in §9)** |
| delegation | R3: authority and delegation scope. |
| followup | Dropped: a promised follow-up is a pending decision in v3. **(not in §9)** |
| statement | Dropped with `stamp`. |
| removal | R3 plus withdrawal through `put` (design-v3 §6). |
| relocate | `put` relocation preserves identity (R1 on collision). |
| inbox | Dropped with the inbox (design-v3 §1). |

The save boundary itself changes: v1 refuses a write that introduces a finding and trials changed options (`writes.py`, `trial.py`);
v3 saves incomplete candidates and refuses only R1 to R3.

## 4. Skills (sections)

| Skill and heading | Where the job goes |
|---|---|
| `ogy-capture` §0 (load `elicit`), 1 glossary first, 2 capture | Rewritten for v3: glossary opens `show`; capture stays, with the gap rule (roadmap phase 5). |
| `ogy-capture` §1a starter cards, 1b adapter for `elicit` | Dropped: mandatory starter cards and the inbox are removed by design-v3 §1; the v1 store adapter is replaced by how v3 supplies search, preview and recording (`find`, `put` preview, `answer`). |
| `ogy-capture` §3 hazard pass | Stays as a capture step: roadmap names capture as the defence against undeclared calls; C-checks do not replace it. |
| `ogy-capture` §4 decisions, §5 live capture, §6 proposals/"no"/removals | Rewritten over `put`, `answer` (paraphrase and note), withdrawal through `put`. |
| `ogy-capture` §7 read back, §8 check/hand over, §9 hand-offs, Output, Judge critically | Kept in spirit; read-back is `show`, hand over is `check`; rewritten. |
| `elicit` Parameters, Entry, Binding, §1 to 10, Output | Trimmed to what v3 needs (roadmap phase 5): rival readings, the gate, the card, typed answers, read-back. |
| `elicit` §0 the store adapter | Retired or rewritten with `ogy-capture` §1b: v3 supplies search, preview and recording. |
| `ogy-build` §1 "built" means, §2 loop, §3 stamping, §4 when something is off, §5 what this skill does not do | §1, §3 and §5 dropped with the ledger; §2 and §4 (general implementation and discrepancy handling) may be kept as a short v3 section. **(not in §9)** owner decides. |

## 5. Tools and tracker sync

| v1 thing | Where the job goes |
|---|---|
| `tools/ogy_beads.py`, `just tasks`, `src/ogy/tracker.py`, `ogy work --tracker` | v3 work also covers unanswered questions, pending proposals, effective meanings and deferrals, so a tracker sync could be rebuilt on `show` work. Owner decided (`software/ontology/decision/v3-retire-sync-board`): retire; see `docs/thoughts/v1-switch-checklist.md`, ogy-byni6. ogy-v3y08 re-homed the repository-wide `allow_abbrev` guard in `tests/test_parser_abbreviations.py` and moved the `tip` cases from `tests/test_target.py` beside their retiring subject in `tests/test_ogy_beads.py`; deleting the runner and its tests needs no further edit. |
| `tests/test_ogy_beads.py`, `tests/test_task_head.py` | Go with the runner (the most expensive tests of the gate, ogy-ls25). |
| `just stamp`; `stamping.py`, `stampsrc.py`, `stampverb.py`, `junit.py`, `proofreceipt.py`, `restamp.py`, `built.py`, `buildparts.py`, `builtmigrate.py` | Cut with `stamp`: no universal build ledger. |
| `astgrep.py`, `citations.py`, `evidence.py`, `evidencecheck.py` | Cut with the ledger; C1c source inspection is the deferred successor. |
| `astoday.py` | Status-quo `keeps` evidence; see the refusal table. |
| `hooks.py`, `hookedit.py`, `hookowed.py`, `prek.py`, `just kb` | Gate adapters calling v3 `check`. |
| `agenthooks.py` | Four jobs, each its own decision: prompt logging, startup reminders, edit-time citation checks, stop-time checks; installation and `init --check` diagnostics too. Reminder adapter over `show`/`check` (`agent-hook` row). |
| `just ogy`, `just ogy3` | One `just ogy` for v3 once `ogy` points at v3 (phase 4). |

## 6. MCP tools

stdio exposes 21 tools (the verbs of section 1 minus mcp, init, hook, agent-hook, serve); the board adds `spotlight` and `sketch`
(23), only with a `SpotlightPort`. `ogy.mcp_server` owns the v1 pinning, annotations and error translation;
`ogy.v3.mcp_server.build_v3` owns the six v3 tools and their pinning and error translation. Run the v3 stdio server with
`python -m ogy.v3.mcp_server`; the v1 adapter imports the shared call guard and lock from it.

| v1 tool | Where the job goes |
|---|---|
| answer, check, find, put, review, show | The six v3 operations as tools over the six v3 parsers (bead ogy-4kq5); pinning, annotations and error translation carry over. |
| anchors, diagram, diff, dropped, glossary, history, impact, kinds, migrate, move, remove, reply, stamp, status, work | Gone with their verbs (section 1). |
| spotlight, sketch | Go with the board (section 8) unless kept. |

## 7. KB, fixtures and docs

| v1 thing | Where the job goes |
|---|---|
| `docs/kb/` (v1 YAML) | Converted by the v3 converter into one previewed `put` batch; the owner reviews the changed-meaning batch (phase 4). Roadmap C10 and C11 (42 rule/decision id pairs merge, removed ledgers become loss events, built lines are listed losses) and the pending owner choices O2 to O5 and O7 are part of it. |
| `tests/fixtures/tool-library`, `example-tool-library`, `example-ogy-kb`, `toy-ontology`, `before-interface`, `examples/pet-shop`, `examples/task-loop`, and the packaged symlink `src/ogy/reference/tool-library` with `kindexample.py` | v1 fixtures and examples: converted or dropped with the v1 tests that read them (removing the fixture also removes the `kinds` examples that installs show). `tests/fixtures/v3` stays. `tests/test_tool_library.py` and the AGENTS.md rule about it go with the v1 kinds. |
| `README.md`, `docs/guidance.md`, `examples/README.md` | Live v1 instructions (commands, kinds, stamping): rewritten for v3 in phase 5, or dropped with the example they describe. |
| `.config/blueprint.toml` (the `[agents]` template settings: v1 commands, glossary paths, CLI references) | Rewritten with the generated docs, in the same PR, so regenerating `AGENTS.md` and `docs/agents` cannot bring the v1 instructions back. |
| `ogy.yml`, generated AGENTS.md knowledge-base block and its template (`agents.md`), `docs/agents` | `ogy.yml` keys and generated integration settings are rewritten for v3; the AGENTS.md paragraphs on `ogy reply`, `ogy put` and removals name v1 commands. |
| `evals/` | Kept as record (it holds executable scripts such as `evals/blind.py` and `evals/T1-capture/revised/capture.py`; historical retention rule to be stated). `docs/thoughts/*` kept. |

## 8. The board and the HTML export

`src/ogy/web/` (api, answers, cache, reach, serve, sketch, spotlight, standing, zero, `static/`) and the `ui/` React app with its `ui::*`
gate steps; `ogy serve`, `docs/board-data.md`, `docs/serve-hardening.md`. Separate from it: the static HTML export (`serve --out`,
`ops.py`, `view.py`, `viewpage.py`). Disposition per design-v3 §9 `serve`: cut as a verb; "local service/board transport with the
same authority checks". Roadmap phase 5: "The board, later and only if still wanted." Proposal: retire both in phase 5 unless the
owner keeps one; a kept board is rebuilt over the six v3 operations, since it reads v1 documents (`web/cache.py` and `web/sketch.py`
import v1 core modules). The largest single removal: a TypeScript app, its gate steps and nine Python modules with tests.
**(not in §9)** the owner decides before any core module the board imports is deleted.

## 9. Every top-level v1 module (`src/ogy/*.py`), by group

Each group dies with the verb, kind or mechanism it serves. Where a job survives, v3 today has: `check`, `show`, `put` registered
(`v3/cli.py` and `cli_check.py`, `cli_show.py`, `cli_put.py`), `review_cards.py`, `approvals.py`, `choices.py`, `inspections.py`,
`path_inspection.py`, `history*.py`; `answer`, `review`, `find` are not built yet, so the targets below are the design, not today's code.

| Group (files) | Where the job goes |
|---|---|
| Entry, config, transport: `__init__.py`, `__main__.py`, `entry.py`, `config.py`, `ops.py`, `target.py`, `verdict.py`, `wire.py`, `jsondoc.py`, `inspection_values.py`, `cli.py`, `commands.py`, `commandnames.py`, `mcp_server.py`, `serve_options.py` | `ogy.v3.cli*` (being split per verb) and the phase 5 MCP adapter; `entry.py` imports the v1 CLI, MCP server and board, and nothing imports it once phase 4 points the console entry point in `pyproject.toml` and `__main__.py` at v3, so it goes in the first core row (A of "Deletion waves"); the import-linter contracts change in each PR that removes a module. |
| Storage and migration: `base.py`, `gitdirectory.py`, `ledgers.py`, `migrate.py`, `retype.py`, `scratch.py`, `init.py`, `layout.py`, `source.py`, `snapshot.py`, `model.py`, `paths.py` | `ogy.v3.snapshot`, `git_reader`, `storage*`, `records`, `schema`; `migrate` and `retype` become the converter; `init` a `put` bootstrap. `snapshot.py` imports `built.Parts`: remove together with the ledger. |
| Ontology and kinds: `ontology.py`, `kinds.py`, `kind*.py`, `declared.py`, `fieldtypes.py`, `fieldwords.py`, `placeholders.py`, `coverage.py`, `sharedusers.py`, `lints.py`, `requires.py`, `links.py`, `prose.py`, `typedfacts.py` | Replaced by the v3 schema in code; per-requirement dispositions in section 3. |
| Writes: `put.py`, `writes.py`, `edit.py`, `moves.py`, `relocate.py`, `removal*.py`, `removed*.py`, `optionput.py`, `trial*.py`, `setsedit.py`, `putneeds.py`, `writenext.py`, `seen.py` | `ogy.v3.writer`, `transactions`, `mutations`, `candidates`; refusals per section 3. |
| Answers and review: `reply.py`, `review.py`, `rounds.py`, `optioncard.py`, `optionpairs.py`, `optionreach.py`, `settle.py`, `asked.py`, `delegation.py`, `held.py`, `decidedstamp.py`, `levels.py`, `meaning.py`, `pages.py`, `related.py` | `ogy.v3.review_cards`, `approvals`, `choices`; saved rounds and the build-dependent review hold (`held.py`) are retired (`review` stores nothing between commands). |
| Checks and work: `check.py`, `flowcheck.py`, `reasons.py`, `done.py`, `donow.py`, `nextwork.py`, `workcause.py`, `proposalwork.py`, `owing.py`, `movedwork.py`, `textwork.py`, `textrefs.py` | `ogy.v3.checks`, `flows`, `reasons`, `work`; text checks dropped. |
| Views: `show.py`, `view.py`, `viewpage.py`, `render.py`, `overview.py`, `status.py`, `brief*.py`, `graph.py`, `diagram.py`, `semdiff.py`, `inspect.py`, `since.py`, `find.py`, `history.py`, `oldtext.py` | `show`/`find` over `ogy.v3.inspections`, `graph`, `cli_show`; `diagram`, semantic diff and impact are design items not built. |
| Reach, readers and change detection: `reach.py`, `marks.py`, `affected.py`, `changed.py`, `changeslater.py`, `cause.py`, `near.py`, `hops.py`, `readers.py`, `kindtracked.py` | Mixed, by file: `affected.py` selects files for hooks (hook adapter), `changeslater.py` is timestamp ordering (dropped: explicit supersession replaces it), `cause.py` explains renewed questions (C10a), `near.py` suggests names (dropped), `hops.py` defines link traversal (`v3/graph.py`), `readers.py` implements `kinds --readers` (dropped), `reach.py`/`marks.py`/`kindtracked.py` decide rechecks (dropped with the ledger). |
| Capture helpers: `capture.py`, `inbox.py`, `followup.py`, `confirm.py`, `confirmed.py`, `constitution.py`, `terms.py`, `termuse.py`, `namedforce.py`, `ownerwords.py` | Constitution and terms become entries; `inbox.py` is removed (design-v3 §1); `followup.py` promised follow-ups, `ownerwords.py` attribution hints and `confirm*.py` citation confirmation each need their own decision. **(not in §9)** |
| Build ledger family: `astgrep.py`, `astoday.py`, `built.py`, `buildparts.py`, `builtmigrate.py`, `citations.py`, `evidence.py`, `evidencecheck.py`, `junit.py`, `proofreceipt.py`, `restamp.py`, `statement.py`, `moved.py`, `captured.py`, `stamping.py`, `stampsrc.py`, `stampverb.py`, `receipts.py`, `tracker.py` | Cut (section 5). |
| Hooks and agents: `agenthooks.py`, `hookedit.py`, `hookowed.py`, `hooks.py`, `prek.py` | Adapters over v3 `check` (section 5). |
| Kind tooling: `kindmap.py`, `kindexample.py`, `kindtext.py`, `kindinput.py`, `kindlint*.py`, `kindreasons.py`, `kindchange.py` | Go with `kinds` (generated help from the v3 schema). |
| `brief.py`, `briefchange.py` | design-v3 §9 `work` and `show`: computed work and focused views replace build-change briefs; build-ledger details are cut with §9 `stamp`. |
| `kindlint.py`, `kindlint_change.py` | design-v3 §9 `kinds` and `migrate`: generated help from the schema and converter batches replace kind-file declarations and migration lints. |
| `kindtrial.py` | Validates proposed kind-field declarations in memory and refuses newly introduced kind lint problems (`kindtrial.py:68`). Dropped with kind-file declarations; design-v3 §9 `kinds` replaces them with the schema in code. |
| `trial.py`, `trialleak.py` | design-v3 §9 `put`: `trial.py:87` applies changed option effects in scratch repositories and refuses new findings. Scratch option-effect trials and leaked-trial-answer detection are dropped, because v3 saves incomplete candidates. **(not in §9)** the trial checks themselves have no explicit §9 row. |
| `removal.py` | design-v3 §9 `remove`, `review` and `answer`: withdrawal preview and approved removal replace direct removal. |
| `removalcost.py` | Computes surviving backlinks for proposed null effects before approval (`removalcost.py:42-59`), excluding entries removed by the same option. **(not in §9)** retaining this backlink disclosure needs the owner's confirmation: §9 requires exact content and effects before approval, but names no backlink disclosure successor; `v3/review_cards.py` renders option effects, not surviving backlinks. |
| `removed.py`, `removed_moves.py` | design-v3 §9 `history` and `move`: durable history over stable identity replaces removed ledgers and their address rewrites. **(not in §9)** the ledger rewrite mechanism has no explicit §9 row. |

## Order (proposal, for the owner to change)

Each step is one PR in which a dependency and its consumers go together, so `just check` stays green. The order of phase 5 is the
computed one in "Deletion waves" below; this list fixes what comes before it and what each PR also carries.

1. Phase 4: `ogy` points at v3 (the tests that still read the repository's v1 data, `tests/test_astgrep.py`, `tests/test_task_head.py`, `tests/test_kind_reasons.py`, `tests/test_inspect.py`, `tests/test_web.py` and `tests/test_web_standing.py`, move to the converted KB or go in this PR; so do `[project.scripts]` in `pyproject.toml` and `src/ogy/__main__.py`, which both route through the v1 `entry.py`: the switch itself is a phase 4 change) and the converter converts ogy's own KB; v1 is then read only through the converter. The same PR
   moves the adapters that call the retired `hook` verb (`justfile` `kb` recipe, `.config/pre-commit-config.yaml`) onto v3 `check`, and the other live
   consumers of v1 verbs: `.mcp.json` (launches `python -m ogy mcp`, exercised by `tests/test_stdio_serves.py`; the six-verb v3 parser has no `mcp` command, so the
   adapter of bead ogy-4kq5 comes first), the `justfile` `stamp` recipe (calls `ogy stamp`, which v3 cuts) and `tests/test_convert_gate.py` (runs the converter against the repository's own `docs/kb`, which this step converts).
   Importer targets: `ogy.entry`, `ogy.__main__`.
2. Phase 5. Before the first deletion PR: (a) skills rewritten; (b) the MCP adapter on six verbs beside the v1 adapter; (c) the owner's
   decision on the board and the HTML export; (d) the owner accepts the converted KB. Then the rows of "Deletion waves" below, in order 0 to G,
   one PR each: leaves first, a dependency and its consumers together, so `just check` stays green. Each PR also updates the import-linter
   contracts and `[project.scripts]` for the modules it removes and rewires the other consumers it finds (`tests/v1_fixtures.py`, `review.py` and
   `optionput.py` import ledger code).
   Importer targets: `ogy.entry`, `ogy.cli`, `ogy.commands`, `ogy.ops`, `ogy.tracker`, `ogy.built`, `ogy.ontology`, `ogy.web`.
3. In each PR, delete the matching `COMMANDS` names, kind files, fixtures, test files and AGENTS.md lines, so no step leaves two
   versions of one thing.
   Importer targets: `ogy.commandnames`, `ogy.kinds`.

## Deletion waves (computed from the imports)

Each row is one pull request, in this order, and the table is the work still to do: a deletion PR removes its own row. A row deletes only
modules whose importers are already gone or go in the same row (leaves first); no module imports an earlier row. Importing a submodule
counts as importing its package, since the package initializer runs first. `ogy.v3` imports no v1 module (the arch contract keeps it so).
The rows group the layers of the import graph of the 185 v1 Python modules (151 top-level under `src/ogy`, 10 in `ogy.web`, 24 in
`ogy.convert`): layer 1 is every module nothing else imports, and each next layer is what only the layers before it import. Row 0 is the
converter: it imports the v1 core, so it goes first once the owner accepts the converted KB. A test or tool goes in the row of the earliest
v1 module it needs, directly or through another file in `tests/` or `tools/` (a file that needs several rows is rewired onto v3 before then,
or deleted with that row); a test that reaches v1 only through a pytest fixture (for example the v1 CLI helpers in `tests/v1_fixtures.py`) is
invisible to the import scan, so the whole suite runs in each PR. Each row is gated by a bare `just check` and by `just v1-importers` on
its modules, and also deletes the matching `COMMANDS` names, kind files, fixtures, docs, skills lines, import-linter contract entries and
AGENTS.md rules (Order, step 3), and drops its modules from the `Importer targets` of Order step 2. `tests/test_v1_deletion_waves.py`
recomputes the graph and fails when a module is listed twice, missing or already gone, imported from a later row, or a test or tool is not
in the row of the first module it needs. It checks that the order is valid, not that a row could not go earlier.

| Row | Modules (under `ogy.`) | Tests and tools that go with them | Also in this row |
|---|---|---|---|
| 0 | convert, convert.__main__, convert.answer_proof, convert.answer_report, convert.base, convert.answer_targets, convert.answer_types, convert.answers, convert.build, convert.coerce, convert.common, convert.decisions, convert.entities, convert.flows, convert.githistory, convert.interfaces, convert.lend, convert.links, convert.model, convert.plan, convert.reader, convert.removed, convert.report, convert.restore, convert.rows, convert.run, convert.sentinels, convert.simple, convert.sweep, convert.track, convert.tracker, convert.validation | tests/convert_inventory.py, tests/test_convert.py, tests/test_convert_answers.py, tests/test_convert_base.py, tests/test_convert_merge.py, tests/test_convert_githistory.py, tests/test_convert_exact.py, tests/test_convert_gate.py, tests/test_convert_inputs.py, tests/test_convert_review.py, tests/test_convert_sweep.py | Only after the owner accepts the converted KB (phase 4 gate). The converter imports `ogy.cli`, `ogy.ops`, `ogy.kinds`, `ogy.ontology`, `ogy.layout`, `ogy.target`, `ogy.verdict` and `ogy.fieldtypes`, so it must go before them. |
| A | __main__, cli, entry, mcp_server, web.answers, web.api, web.serve, web.sketch, web.spotlight | tests/contracts/test_tool_list.py, tests/test_agent_hooks.py, tests/test_astgrep.py, tests/test_astoday.py, tests/test_base.py, tests/test_brief.py, tests/test_build_hash_order.py, tests/test_built_migrate.py, tests/test_capture.py, tests/test_changes_link.py, tests/test_citations.py, tests/test_commands.py, tests/test_confirm.py, tests/test_constitution.py, tests/test_decided.py, tests/test_decision_reasons.py, tests/test_delegation.py, tests/test_do_now.py, tests/test_done.py, tests/test_done_brief.py, tests/test_drop_used.py, tests/test_evidence.py, tests/test_examples.py, tests/test_followup.py, tests/test_gaps.py, tests/test_gitdirectory.py, tests/test_goal_reason.py, tests/test_held.py, tests/test_hooks.py, tests/test_inbox.py, tests/test_init.py, tests/test_kind_reasons.py, tests/test_kind_trial.py, tests/test_kindmap.py, tests/test_land_base.py, tests/test_mcp.py, tests/test_meaning.py, tests/test_merge.py, tests/test_migrate.py, tests/test_move.py, tests/test_moved.py, tests/test_moved_guards.py, tests/test_ogy_beads.py, tests/test_ops.py, tests/test_option_reach.py, tests/test_optionpairs.py, tests/test_owing.py, tests/test_pain.py, tests/test_placeholders.py, tests/test_put_tries_changed.py, tests/test_reach.py, tests/test_readers.py, tests/test_recheck_task.py, tests/test_removal_cost.py, tests/test_removed_snapshot.py, tests/test_reply.py, tests/test_requires.py, tests/test_retype.py, tests/test_review_levels.py, tests/test_review_pages.py, tests/test_sets_edited.py, tests/test_settle.py, tests/test_shared.py, tests/test_source.py, tests/test_stamping.py, tests/test_starter_card.py, tests/test_stdio_serves.py, tests/test_structure.py, tests/test_surface.py, tests/test_task_head.py, tests/test_terms.py, tests/test_termuse.py, tests/test_textwork.py, tests/test_tool_library.py, tests/test_toy_ontology.py, tests/test_tracked.py, tests/test_trial_scratch.py, tests/test_typedfacts.py, tests/test_ui_fixtures.py, tests/test_v5_check.py, tests/test_v5_kinds.py, tests/test_v5_layout.py, tests/test_verdicts.py, tests/test_view.py, tests/test_web.py, tests/test_web_answer.py, tests/test_web_app.py, tests/test_web_cache.py, tests/test_web_serve.py, tests/test_web_sketch.py, tests/test_web_spotlight.py, tests/test_web_standing.py, tests/test_word_limits.py, tests/test_work_types.py, tests/test_writenext.py, tests/test_writes.py, tests/v1_fixtures.py, tools/ogy_beads.py | Transports and entry: the v1 MCP adapter (section 6; `build_v3` already lives in `ogy.v3.mcp_server`; `python -m ogy.mcp_server` serves it until `ogy` points at v3), the board and HTML export (section 8, by the owner's decision) and the `ogy.cli` shell. `tools/ogy_beads.py` imports `ogy.cli`, `ogy.jsondoc` and `ogy.tracker`: it moves onto v3 or goes here, and `tests/v1_fixtures.py` supplies the v1 fixtures and CLI helpers; its imports run only when a helper is used. |
| B | asked, commands, confirm, hookedit, hookowed, inspect, nextwork, ops, ownerwords, serve_options, stampverb, web, web.cache, web.reach, web.standing, web.zero, wire, writenext | tests/test_hookedit.py, tests/test_inspect.py, tests/test_serve_options.py | The command layer over the verbs: verb wiring, the `ogy.web` package and `ogy.ops` with the helpers only they use. The tracker itself goes in row C. |
| C | affected, agenthooks, builtmigrate, capture, constitution, diagram, hooks, init, kindexample, kindmap, kindtext, migrate, oldtext, prek, readers, relocate, render, reply, restamp, since, tracker, view, viewpage | tests/test_target.py | Verb implementations (section 1: `init`, `migrate`, `reply`, `capture`, `view`, `diagram`, the hooks) and the tracker sync (section 5); the skills sections of section 4 that name these verbs. |
| D | brief, briefchange, done, donow, find, held, history, junit, moved, movedwork, overview, pages, put, reasons, receipts, review, rounds, semdiff, show, stamping, stampsrc, statement, workcause | tests/test_junit.py, tests/test_v1_retirement_inventory.py, tests/test_xdist_group.py | The read side: `show`, `find`, `history`, `overview`, work and the stamp ledger readers (sections 1 and 2; `work` statuses in section 3). |
| E | astoday, captured, changed, changeslater, check, confirmed, delegation, followup, gitdirectory, graph, inbox, marks, optionpairs, optionput, proofreceipt, proposalwork, putneeds, scratch, target, termuse, textwork, trial, typedfacts, writes | none | The write side: `put`, option writing, trials and the inbox, with the refusals of section 3 ("Refusals"). |
| F | astgrep, base, cause, citations, commandnames, config, coverage, decidedstamp, edit, evidence, evidencecheck, fieldtypes, fieldwords, flowcheck, kindchange, kindreasons, kindtrial, ledgers, levels, lints, moves, namedforce, near, optioncard, optionreach, placeholders, prose, related, removal, removalcost, removed, removed_moves, requires, seen, setsedit, sharedusers, status, terms, textrefs, trialleak | tests/test_edit.py, tests/test_removed.py | The v1 checks: lints, requires, evidence and kind lints (section 3). `ogy.commandnames` (the `COMMANDS` table) and the `Problem` codes go with their modules. |
| G | buildparts, built, declared, hops, inspection_values, jsondoc, kindinput, kindlint, kindlint_change, kinds, kindtracked, layout, links, meaning, model, ontology, owing, paths, reach, retype, settle, snapshot, source, verdict | tests/test_built.py | The core model: `ogy.kinds`, `ogy.ontology`, `ogy.model`, the build ledger, `src/ogy/ontologies/software/` (kind files, `ontology.yml`, `starts.yml`, `agents.md`), fixtures and the AGENTS.md rules (section 7). |

## Keeping this list true

`tests/test_v1_retirement_inventory.py` checks every command, `Problem` and `Status` value, kind filename and top-level Python
module against complete comma-separated names in its own inventory section's table first column (modules only in section 9).
Only column-0 tables with a header, separator and complete rows outside HTML comments, indented code and fences count;
wildcards, destination columns and prose substrings cannot cover a name. Discovery errors and empty source inventories fail the test.
It runs in the normal pytest gate under `just check`.

Run `just v1-importers ogy.cli` before removing a module, or `just v1-importers 2` for the named Importer targets of Order step 2.
Step targets are the named boundaries above, not a transitive dependency closure; check each additional module before deleting it.
The stdlib-only `tools/v1_importers.py` scans Python imports in `src/`, `tests/` and `tools/`, including relative and lazy imports.
It prints sorted unique file paths and exits 0; add `--none-ok` to fail with exit 1 while importers remain.
`--root` selects a different repository and must be a directory containing at least one of `src/`, `tests/` or `tools/`.
The Order section and numbered step must each occur exactly once, with exactly one Importer targets declaration:
one complete backticked, comma-separated list on one line. Declaration-like lines with different case or spacing are refused.
Direct targets must be Python module names with identifier segments and an existing source module or package under `src/`.
Ambiguous or malformed declarations, invalid roots and directory enumeration or entry-classification errors exit 2.
Symlinked files and directories are not source here: the scanner explicitly skips them without following them,
including the packaged `src/ogy/reference/tool-library` link. A leading `src.` in an import names the same module;
an explicit `.__init__` target names its package. Imports under `tests` and `tools` retain their own module names.
A file that does not parse fails the scan rather than being skipped; AST parsing does not validate compilation. Imports inside strings and dynamic
imports are outside the AST import scan; `from` names are conservatively treated as possible submodules as well as attributes.
`tests/test_v1_importers.py` exercises `main()` in process on fabricated trees and the real checkout,
including help and removal-gate exit codes, in `just check`.

## Tests retained through v1 retirement

| File | Retirement disposition |
|---|---|
| `tests/test_v3_publication_journal.py` | v3 publication journal codec and conditional recovery; retain through v1 retirement (ogy-d5grl). |
| `tests/test_v3_publication_layout.py` | v3 entries publication preserves unrelated siblings, history bytes and recovery boundaries; retain through v1 retirement (ogy-hn7vi, ogy-psjy7). |
| `tests/test_v3_single_layout.py` | v3 base/document-root aliases, legacy refusal, reserved names and old DIRECT undo protection; retain through v1 retirement (ogy-psjy7). |
| `tests/test_v3_revision_layout.py` | v3 revision aliases, legacy DIRECT refusal, nonregular-document refusal and recovery ownership; retain through v1 retirement (ogy-psjy7). |

## What this list does not decide

- Every row marked **(not in §9)**: the tracker sync, `starts.yml` and `agents.md`, the prose and text checks, `reason-twice`, the
  `ogy-build` skill sections, the `astoday`/`followup` refusals, the capture helper modules, the `removalcost.py` backlink disclosure and the board and HTML export.
- Whether any v1 module is reused inside v3 (a reuse is one copy, moved, not kept beside the original).
- The per-requirement mapping of `unmet-requirement` and the historical retention rule for `evals/`.
