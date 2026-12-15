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
| check | Kept: v3 `check`, explicit snapshot, unbuilt checks disclosed. |
| diagram | Derived: a renderer over flows and states. |
| diff | Derived: `show` between snapshots for meaning; ordinary Git for textual diffs. |
| dropped | Derived: `show` disclosure and read-back of delegated answers, notes and removals. |
| find | Kept: v3 `find`, live and removed meanings. |
| glossary | Derived: `show` opens with the constitution, then the words. |
| history | Merged: `show`/`find` over stable identity and durable history. |
| hook | Cut as a verb: a gate adapter calling `check` on the intended snapshot. |
| impact | Derived: `show` reverse typed dependencies, reasons separated from impact. |
| init | Merged: a `put` bootstrap batch; integration installation stays explicit and outside core. |
| kinds | Derived: generated help through `show`/help, including nested records. |
| mcp | Cut as a verb: transport over the same six operations (bead ogy-4kq5: argparse-mcp over the six v3 parsers). |
| migrate | Merged: the converter produces a previewed ordinary `put` batch; no separate writer. |
| move | Merged: `put` relocation, id and meaning preserved. |
| put | Kept: one atomic candidate writer. |
| remove | Merged: `put` withdrawal/removal preview; approved removal through `answer`. |
| reply | Merged: `answer` with the displayed receipt and card selection. |
| review | Kept: v3 `review`, exact content and effects before approval. |
| serve | Cut as a verb: local service/board transport with the same authority checks (see board, section 8). |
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
| attribute | Merged: term.facts and read/write links. |
| capability | Merged: flow before its steps are designed. |
| case | Merged: automatic guarded outcome. |
| choice | Merged: person-selected guarded outcome. |
| decision | Kept: decision with sparse alternatives and an independent proposal. |
| dependency | Merged / cut: outside behaviour becomes an actor; package pins live in the manifest. |
| effect | Merged: outcome/step writes, moves and destinations. |
| end | Merged: explicit labelled completion destination and call outcome coverage. |
| entity | Merged: term with optional owned facts and states. |
| enum | Merged: parameter with a list value and a `one of` unit. |
| goal | Merged: pain.wanted. |
| handler | Cut: code owns implementation; optional `verify` declares a contract whose check is deferred. |
| input | Merged: entry route plus fact writes. |
| interface | Merged: flow entries for starts and interactions. |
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

Also v1 and not a kind: `src/ogy/ontologies/software/ontology.yml` and `starts.yml` (the declared layers, common fields and the
starter cards `ogy init` writes). Disposition: replaced by the v3 schema in code (`src/ogy/v3/schema.py`); the starter cards go
with `init` (a `put` bootstrap batch). **(not in §9)**: confirm `starts.yml` has no v3 home.

## 3. Checks

v1 has 69 check codes (`Problem`), v3 has 17 claim checks plus 6 hints and 3 refusal classes (design-v3 §3, §10). The v1 codes by
family, each family with the v3 check or refusal that keeps its job, or the reason it is dropped:

| v1 codes | Where the job goes |
|---|---|
| bad-yaml, bad-path, bad-shape, bad-name, unknown-kind, unknown-field, missing-field, wrong-type, bad-key, bad-snapshot | R1 refusal (unreadable format, invalid shape, unknown field, wrong type): the v3 reader and `transactions.py`. |
| duplicate-id, id-reused, two-homes | R1 (identity collision or reuse); placement is independent of identity in v3, so `two-homes` has no v3 form: dropped, because v3 ids are not paths. |
| bad-layer, layer-direction, product-area, shared-by-one, missing-entry | Dropped, because v3 has one entry shape and `area`, not layers or a shared area (§2). **(not in §9)** confirm `shared-by-one` has no v3 equivalent. |
| bad-link, link-kind, dangling-link, ambiguous-link, link-cycle, link-to-removed, dangling-address, named-bare | C1a (any typed link, wrong-kind or wrong-parent target); cycles in reasons are C4b. |
| missing-proof, no-evidence, bad-built, bad-src, missing-code, missing-doc, unmet-requirement | C1c (not built) and V1a/V1b (not built); v1 evidence and built lines are cut with `stamp`. Dropped for now, because the checks are deferred. |
| one-of, one-part, step-shape, unreachable, no-path-to-end, end-unreached, uncovered-end, never-started | C5a to C5g (flow shape, outcomes, destinations, call coverage, states). |
| unmatched-placeholder, too-long | Dropped, because they police v1 text conventions; v3 stores facts in typed fields. **(not in §9)** confirm. |
| outdated-decided, set-edited-no-answer, edited-append-only, stored-state, bad-delegation, no-proposal, not-in-force, trial-answer, reason-twice, equal-at | R3 and C10a (approval, protected history) plus C4a/C4b (reasons); answers move to the tool history. |
| uneven-options, names-sibling-option, label-names-unset, typed-fact | C9d (conflicting assignments) and C6a (typed values); option effect shape is R1. |
| word-clash, avoided-word, term-too-long, term-not-agreed, proposed-term, agreed-term-in-sets, duplicate-says | C2b / C3a hints (not built); the rest dropped, because term agreement is a decision in v3, not a check. |
| unknown-command | Dropped: the v3 CLI refuses unknown flags and verbs itself. |
| removed-unrecorded, bad-removed, removed-without-why | R3 and the durable history (`history_events.py`, `history_write.py`); the v1 `removed.yml` ledger goes with `remove`. |
| needs-migration | Dropped, because v3 converts through the converter, not a per-kind migration field (`migrate` row, section 1). |

The 44 v1 work statuses (`Status`, shown by `ogy work` and `ogy status`) collapse to the five computed work statuses of design-v3
§3 "Computed work": hole, to ask, waiting, parked, settled. The build-ledger statuses (unbuilt, changed, removed, code changed
since captured, cited code gone/moved/names several places, document changed since captured, citation not recorded, receipt of an
uncited place, answered since built, changed by a later decision, cites a changed decision, uncaptured, kind undeclared) are
dropped, because they all measure a build ledger that v3 does not keep (`stamp` row). The decision statuses (unstated, unoffered,
uncited, links to an entry said no to) map to to ask / waiting.

## 4. Skills (sections)

| Skill and section | Where the job goes |
|---|---|
| `skills/ogy-capture`, all 9 numbered sections plus 1a and 1b | Rewritten for v3 (roadmap phase 5): "does the starter wait?", the gap rule, read-back. Section 1a (starter cards) and 5 (live capture) move to the answer receipt; 3 (hazard pass) maps to the C-checks; 6 (proposals, "no" and removals) to put withdrawal plus answer; 8 (check, hand over) to `check`/`show`. |
| `skills/elicit` sections 0 to 10 | Trimmed to what v3 still needs (roadmap phase 5): rival readings, the gate, the card, typed answers, read-back. Section 0 (the store adapter) goes with the v1 store. |
| `skills/ogy-build` (all five sections) | Dropped, because it teaches building against the stamped ledger, which v3 does not keep (`stamp` row); contracts are declarations. **(not in §9)** confirm. |

## 5. Tools and tracker sync

| v1 thing | Where the job goes |
|---|---|
| `tools/ogy_beads.py` (the tracker runner), `just tasks` | The v3 work model (`ogy.v3.work`) is the source of the work list; syncing it to bd is **(not in §9)**: either a v3 adapter over `show`/`check` work or dropped, because the work items in v3 are findings, not tracker rows. Needs the owner's word. |
| `src/ogy/tracker.py`, `ogy work --tracker` JSON, tests `tests/test_ogy_beads.py`, `tests/test_task_head.py` | Go with the runner (the most expensive tests of the gate; see ogy-ls25). |
| `just stamp` and `src/ogy/stamping.py`, `stampsrc.py`, `stampverb.py`, `junit.py`, `proofreceipt.py`, `restamp.py`, `built.py`, `buildparts.py`, `builtmigrate.py` | Cut with `stamp`: no universal build ledger. |
| `src/ogy/astgrep.py`, `astoday.py`, `citations.py`, `evidence.py`, `evidencecheck.py` | Cut with the build ledger and evidence checks; C1c source inspection is the deferred successor. |
| `src/ogy/hooks.py`, `hookedit.py`, `hookowed.py`, `prek.py`, `agenthooks.py`, `just kb` | Gate and agent adapters calling v3 `check` (`hook` and `agent-hook` rows). |
| `just ogy`, `just ogy3` | One `just ogy` for v3 once `ogy` points at v3 (roadmap phase 4). |

## 6. MCP tools

`ogy.mcp_server` builds one tool per v1 subcommand through argparse-mcp, except mcp, init, hook, agent-hook and serve
(`NO_TOOL`), so the v1 tools are the 21 verbs of section 1 less those, plus two board tools.

| v1 tool | Where the job goes |
|---|---|
| answer, check, find, put, review, show | The six v3 operations, as tools over the six v3 parsers (bead ogy-4kq5). |
| anchors, diagram, diff, dropped, glossary, history, impact, kinds, migrate, move, remove, reply, stamp, status, work | Gone with their verbs (section 1): `show`/`find`/`check` views, `put`, `answer`, or cut. |
| spotlight, sketch (board tools, `SpotlightPort`) | Go with the board (section 8) unless the board is kept. |

## 7. KB, fixtures and docs

| v1 thing | Where the job goes |
|---|---|
| `docs/kb/` (ogy's own requirements, v1 YAML) | Converted by the v3 converter into one previewed `put` batch; the owner reviews the changed-meaning batch (roadmap phase 4). |
| `tests/fixtures/tool-library`, `example-tool-library`, `example-ogy-kb`, `toy-ontology`, `before-interface`, `examples/pet-shop`, `examples/task-loop` | v1 fixtures and examples: converted or dropped with the v1 tests that read them; `tests/fixtures/v3` stays. `tests/test_tool_library.py` and the AGENTS.md rule about it go with the v1 kinds. |
| `ogy.yml`, `docs/agents`, AGENTS.md "Consult and capture" paragraphs | Rewritten in phase 5 for the v3 verbs; the paragraphs about `ogy reply`, `ogy put` and removals name v1 commands. |
| `evals/` and `docs/thoughts/*` | Kept as record; not code. |

## 8. The board (`src/ogy/web`, `ui/`)

Module group: `src/ogy/web/` (api, answers, cache, reach, serve, sketch, spotlight, standing, zero, static) and the `ui/` React
app with its build step in the gate (`ui::*` steps), plus `ogy serve` and `docs/board-data.md`, `docs/serve-hardening.md`.
Disposition per design-v3 §9 `serve`: cut as a verb; "local service/board transport with the same authority checks".
Roadmap phase 5: "The board, later and only if still wanted." Proposal: retire the board in phase 5 with the rest of v1 unless the
owner says to keep it; if kept, rebuild it over the six v3 operations, since it reads v1 documents today. This is the largest single
removal (a TypeScript app, its gate steps and about a dozen Python modules with their tests). **(not in §9)** needs the owner's
yes either way.

## 9. Core v1 modules not covered by one row above

Grouped by name; each group dies with the verb or kind it serves, and where a job survives it lives in `src/ogy/v3` already:

| Group (v1 modules) | Where the job goes |
|---|---|
| Entry reading and layout: `layout.py`, `source.py`, `snapshot.py`, `model.py`, `ontology.py`, `kinds.py`, `kind*.py`, `declared.py`, `fieldtypes.py` | `ogy.v3.snapshot`, `records`, `schema`, `git_reader`. |
| Writes: `put.py`, `writes.py`, `edit.py`, `moves.py`, `relocate.py`, `removal*.py`, `removed*.py`, `optionput.py`, `trial*.py`, `setsedit.py` | `ogy.v3.writer`, `transactions`, `mutations`, `candidates`. |
| Answers and review: (`reply.py`, `review.py`, `rounds.py`, `optioncard.py`, `optionpairs.py`, `optionreach.py`, `settle.py`, `asked.py`, `delegation.py`, `held.py`) | `ogy.v3.approvals`, `choices`, `history`, `readiness`. |
| Checks and work: `check.py`, `flowcheck.py`, `reasons.py`, `done.py`, `donow.py`, `nextwork.py`, `workcause.py`, `proposalwork.py`, `owing.py`, `movedwork.py`, `textwork.py`, `textrefs.py` | `ogy.v3.checks`, `flows`, `reasons`, `work`. |
| Views: `show.py`, `view.py`, `viewpage.py`, `render.py`, `overview.py`, `status.py`, `brief*.py`, `graph.py`, `reach.py`, `marks.py`, `diagram.py`, `semdiff.py`, `inspect.py`, `since.py` | `ogy.v3.inspections`, `graph`, `path_inspection` (show); the rest dropped with their commands. |
| Change detection: `affected.py`, `changed.py`, `changeslater.py`, `cause.py`, `near.py`, `hops.py`, `readers.py`, `kindtracked.py` | Dropped with the build ledger, because they decide what to rebuild after a change. |
| Capture helpers: `capture.py`, `captured.py`, `inbox.py`, `followup.py`, `confirm*.py`, `constitution.py`, `terms.py`, `termuse.py`, `namedforce.py`, `ownerwords.py` | Constitution and terms become entries; inbox/starter cards are replaced by decision proposals and the capture skill rewrite. **(not in §9)** `inbox.py` has no named v3 home. |
| CLI and adapters: `cli.py`, `commands.py`, `commandnames.py`, `__main__.py`, `mcp_server.py`, `serve_options.py` | `ogy.v3.cli` (being split per verb) and the phase 5 MCP adapter. |

## Order (proposal, for the owner to change)

1. Phase 4: `ogy` points at v3 and the converter converts ogy's own KB; v1 is then read only through the converter.
2. Phase 5, in this order, each its own PR with `just check` green: (a) skills rewritten, (b) MCP adapter on six verbs, (c) tracker
   runner and its tests, (d) build ledger family (`stamp`, evidence, change detection), (e) v1 kinds and fixtures, (f) v1 commands
   and `ogy.cli`, (g) the board, if the owner retires it.
3. After each removal, delete the matching `COMMANDS` names, kind files, fixtures, test files and AGENTS.md lines in the same PR,
   so no step leaves two versions of one thing.

## What this list does not decide

- Anything marked **(not in §9)**: the tracker sync, `starts.yml`, `shared-by-one`, `too-long`/`unmatched-placeholder`, `inbox.py`,
  the `ogy-build` skill and the board.
- Whether any v1 module is reused inside v3 (a reuse would be one copy, moved, not kept beside the original).
