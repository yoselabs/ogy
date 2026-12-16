# Roadmap: ogy v3

Updated 2026-12-15 (status and remaining work); first written 2026-12-12 at `792dd693`. This replaces the 2026-12-10 roadmap
(Git keeps it). That roadmap polished v1. The owner has since settled v3 by necessity: [design-v3.md](rethink/design-v3.md),
[cut-sheet.md](rethink/cut-sheet.md).

There are no calendar dates: each phase is gated on an owner answer. Every phase states its wall-clock estimate first. Any phase over
2 hours stops for the owner before it starts (lesson from E15).

## Where we stand

| Line | Now |
|---|---|
| v3 design | Settled, with the T1 fold applied 2026-12-14. |
| v3 proof | T1 passed on both arms. |
| Phase 3 | Slices 1–18 merged (18 as yoselabs/ogy#82). Bounded slice 26 implemented; coordinator gate and Astra replay pending. Remaining slices tracked below. |
| Spec review | Decision `software/ontology/decision/v3-proposed-sections` answered: six struck, two cut down in ogy-dqfo, nine agreed. |
| v1 | Running. 34 decisions wait and 25 are held. The holding-rule builds are half done. |
| Evals | Stopped by the owner on 2026-12-12 until cutting was done. Cutting is done; G2 allows T1 only, at most 2 hours. |
| Research journal | Drafts in `evals/journal-drafts/` (program worktree). Written into a2kay after the Claude reset, 2026-12-13 14:00 UTC. |

## Gate 0: owner answers (answered 2026-12-12: all four recommended, "Yes, all four")

| # | Question | Options | Recommended |
|---|---|---|---|
| G1 | What happens to v1 work in flight? | (a) Freeze v1: fixes only, no new rules or kinds. (b) Finish the holding-rule builds first. (c) Keep both going. | **a.** Every v1 build is a kind or check that v3 merges or cuts. |
| G2 | May evals resume for T1? | (a) Yes, T1 only, at most 2 hours. (b) Not yet. | **a.** T1 is the cheapest test of the one claim left standing. |
| G3 | Where does v3 live? | (a) A new tree beside v1 in this repo (`ogy.v3`), switched over at phase 4. (b) Rewrite v1 in place. (c) A new repo. | **a.** v1 keeps working while v3 grows, and one repo keeps the shelf pins and gates. |
| G4 | Python now, Rust later? | (a) Build v3 in Python; Rust after phase 5. (b) Build v3 straight in Rust. | **a.** The Rust rewrite is already planned for later; proving v3 first is cheaper in Python. |

## Phase 0: housekeeping (no owner gate)

- Write the research journal into a2kay after the reset: observations, verdicts, synthesis, the journal for 2026-12-12, and a
  "Redesign by necessity" doc pointing at v3. Program session.
- Commit the program worktree's ledger and metrics rows and the journal drafts, on the owner's word.
- Turn this roadmap's phases into beads with acceptance criteria (`just beads-lint`). Defer the v1 beads that G1(a) freezes.

Estimate: about 1 hour of Claude after the reset.

## Phase 1: T1 on paper (gate: G2)

Test the claim before any code exists.

- **Input:** the real `iorlas-delegate` skill description and code, with no hint about the detached boundary.
- **Who:** a fresh agent with only design-v3.md and the capture rule "does the starter wait for it?".
- **Output:** v3 entries written by hand as YAML following the spec, plus the findings the agent says `check` would print.
- **Pass:**
  - the agent finds the detached call unprompted;
  - it records "returned an id" apart from the eventual result (P1);
  - it lists the missing success, failure and silence handling, and the missing silence timeout (C5d, C5f);
  - it asks the owner who acts if nothing arrives.
- **Fail:** a prose-only launch, or a transfer that looks complete.
- **Second case:** the pet-shop hold changed from five days to three. The pending proposal leaves five in force.
- **Run:** two models (Opus, and Codex Sol), because E15 showed they draw the ask line differently.

Estimate: under 1 hour. If it fails, v3's capture rules change before anything is built.

## Phase 2: a thin checker (gate: phase 1 passes)

The smallest code that runs T1 mechanically.

- **Scope:** the v3 schema for the 7 kinds (read-only); `check` with C1 (structure) and C5 (flows); `show`. No `put`, `answer` or history
  yet: entries are written as files.
- **Pass:** T1's entries load, and `check` prints the same holes the paper run predicted. Adding a worker result on the worker side reopens
  the caller's coverage (P4). An accepted exception excuses only the obligations it names (P5).
- **Build:** Sonnet builds, Fable reviews. Each slice holds the caps: 400 lines per file, 80 per function.

Estimate: 2 to 4 Sonnet sessions, so it stops for the owner first.

## Phase 3: v3 core (gate: phase 2 passes)

- 14 built checks, plus 3 built hints. The agreed C1c, V1a, V1b, C2b, C3a and C5h rows are not built (decision `software/ontology/decision/v3-proposed-sections`).
- The 3 refusals.
- The 5 computed statuses.
- The three barriers: save, hand over, readiness claim.
- `put`, `answer`, `review`, `find`.
- Storage race `ogy-5188b`: unmarked scopes compose base then registration locking
  through first save and recovery; marked unrelated bases retain concurrency.
  Both layouts cover validation-to-replacement/restoration pauses and surviving 417;
  deterministic validation is recorded in `evals/ledger.md`, coordinator gate pending.
- Mutable recovery `ogy-d5grl`: changed-only journals, conditional byte restoration,
  readable independent values kept and reported on CLI/MCP, unreadable paths retried.
  Stage 2 validation is recorded in `evals/ogy-d5grl-recovery/README.md`; coordinator review pending.
  WHAT ELSE: `ogy-31086` adds mutable ownership evidence for identical independent
  after-bytes; `ogy-sqlcp` provides inspected owner reconciliation of old or unresolved journals.
- Authority: the review receipt, the gap rule (decision 2), delegation, and the 24 history members.
- Bounded slice 26 (`ogy-vdhc`): one `authority` function rejects agent grants, owner-answer
  replacement and delegation without a live effective owner grant; review and activation
  share it. The grant decision and unchanged chosen option must still exist; effective
  owner answers exclude agent grants from review. Earlier receipts survive revocation.
  Astra round 2 (`ogy-clfxq`, `ogy-xbjqv`): covering targets must still resolve to their
  named kind and be unretired; compare granting options with retained fills. Both layouts cover area
  removal/withdrawal, absent decision targets, wrong-kind areas, independent explicit
  targets and later option/Grant changes. Retirement excludes sources and targets even
  if a file remains; pending removal keeps live authority. Seven process-local mutations detected.
  Deterministic checks recorded in `evals/ledger.md`; coordinator gate/review pending.
  Area freeze (`ogy-31e11`): sealed answer-time `area_members` bounds each area grant;
  current membership and liveness can narrow it. Later creations and moves into the
  area require renewed owner approval; explicit decision targets are unchanged.
  Both layouts and T1 cover exclusion, renewal, moves, legacy denial and seal/history
  damage. CLI renewal uses slice 25's reviewed switch between options granting the same area.
  WHAT ELSE after the switch: replay (`ogy-l1uxh`), complete subdelegation boundaries
  (`ogy-86o8g`), legacy area membership renewal diagnostics (`ogy-q9yzy`). Owner replacement of
  agent answers is permitted by authority and exposed through slice 25's reviewed switch transaction.
  Retained receipts referencing a missing grant event: `ogy-nafq9`.
  Interrupted-removal crash/recovery replay: `ogy-doxzc` (authority guards implemented;
  publication and snapshot-opening integration stays with that lane).
- ogy-vnxu / ogy-3h4h: shared answer speaker seam: absent `--by` records agent and hints `--by owner`;
  CLI and generated MCP share the rule. `locked_review` requires `by`; show lists each answer's recorded speaker (local trust is weak by the owner's decision).
  The production answer command uses this seam; reply is merged into answer in slice 23.
- `check` with an explicit scope for "is X ready?".

Pass: T1 runs end to end on v3: capture, partial save, review, stale-answer refusal, a valid answer, and builder handoff. The pet-shop
case passes too.

Estimate: several sessions, so it stops for the owner first, with a slice list.

### Left until v3 is the one version (2026-12-15)

The target: `ogy` runs on v3, ogy's own KB is converted, and v1 is retired (the owner's "only 1 version of everything").

| Stage | Status | Left | Owner needed |
|---|---|---|---|
| Phase 3, storage | **Done.** Slices 17 (#80) and 18 (#82) | none | |
| Phase 3, storage hardening | **Implemented; ogy-d5grl coordinator gate/review pending.** #78, #79, #81, #83–#87: one path classifier; ogy-d5grl journals changed mutable files with after digests, restores matching after-bytes, and preserves/reports independent values. ogy-oarel merged (#152): private test lock namespaces and validated OGY_V3_LOCK_HOME; supersedes ogy-nemga. ogy-bcmm7 replaces ogy-lha9's reader slots with shared flock on the original writer inode, excluding pre-upgrade writers without a reader cap; coordinator gate/review pending. | ogy-rh55; ogy-jaewa: safe reclamation of production lock metadata; ogy-sjk4v: promote shared acquisition, identity verification and reclamation into shelf process-lock, then remove ogy's local adapters; ogy-3nfy0: avoid metadata recreation by concurrent pruners; ogy-ujz27: concurrent pytest temporary-directory cleanup race; ogy-jqc5l: external override ancestry protection | |
| Phase 3, history and review | Slice 19 in a narrow last fix; 20 being built; 21–22 next | 1–2 days | |
| Phase 3, answers and authority | Slices 23–27; bounded 26 implemented | 2–3 days | O6 implemented; conversion decisions below block 4b |
| Phase 3, read side and proof | Slices 28–30 | 1 day | Reads the T1 result |
| Phase 4 | 4a dry run now; 4b agreements; 4c switch-over | 2–3 days | O2–O5 before 4b; the changed-meaning batch |
| Phase 5 | Retirement list, MCP on the 6 commands, capture skill, deletion | 2–3 days | O7: agrees the retirement list |

Total: about 8–12 working days of loop time, if no owner decision stalls a lane. The critical path stays serial (19 → 20 → 21 → 23 → 24 → 25 → 30). The lanes below take everything else off it. Review and gate time limit the pace, not building: write-path slices have needed 4 review rounds each.

### Lanes (Fable's plan, 2026-12-15; the owner asked for full parallel work)

Each lane works in its own worktree and branch, cut from `origin/main`. Only the coordinator merges, under the standing approval.

| Lane | Order | Starts | Runs in |
|---|---|---|---|
| A. Answer spine | 19 → 20 → 21 → 23 → 24 → 25 | now (20 is stacked on 19) | Coordinator, Codex Sol builds and Astra reviews |
| B. Authority and side beads | Bounded 26 implemented (grant validators and activation recheck); coordinator gate/replay pending → 27 | now | Coordinator, Codex |
| C. Read side | CLI seam (one module per verb) → 28a → 29a → 22 → 28b → 29b | now | Claude Sonnet session |
| D. Converter | 4a (v1 reader, identity map, dry run and loss report) → ogy-h4zr → 4b → 4c | now | Claude Sonnet session |
| E. Gate and retirement | ogy-ls25 (faster gate) → v1 retirement inventory (ogy-9c1q) → MCP skeleton → skill draft → slice 30 harness → deletion | now | Claude Sonnet session |
| Triage | Defer the 291 `kb` mirror beads; close the superseded v1 and architecture-review beads, each naming its successor | now | Claude Sonnet session |

Files lanes share, kept small and append-only: `src/ogy/v3/rules.py`, `history_events.py`, `work.py`, `design-v3.md`, `evals/ledger.md`, `evals/metrics.md`, `pyproject.toml`. Each slice adds new modules and test files. `docs/kb` has one writer, the coordinator.

Review depth (coordinator decision): a full Astra replay for the write path (slices 21, 23–26 and phase 4b). For the read side (20, 22, 28, 29), one Astra round plus a Fable review.

### Decisions taken by the coordinator with Fable (2026-12-15; the owner delegated ticket-level decisions)

| # | Decision | Where recorded |
|---|---|---|
| C8 | No receipt is stored between commands. `review` prints a fingerprint of the display; `answer` re-renders it under the writer lock, refuses a mismatch, and keeps the display with the event. | ogy-c0oh, ogy-m8j4 |
| C9 | The converter is a new package that reads raw v1 YAML and imports only `ogy.v3`, with its own import contract. | ogy-h4zr |
| C10 | The 42 rule and decision pairs that share an id merge into one decision each; any other clash is refused and listed. | ogy-h4zr |
| C11 | `removed.yml` ledgers become loss events; built lines are a listed loss. | ogy-h4zr |
| C12 | A superseded pending answer leaves work and stays visible in `find` and read-back. | ogy-ihzq |
| C13 | The rule version slice 27 binds is the fingerprint of the constitution-area decision that carries the default grant. | ogy-jij3, ogy-pl65 |
| C14 | The phase 5 MCP adapter uses argparse-mcp over the six parsers now, and moves to shelf verbs later. | ogy-4kq5 |

### Owner decisions on the conversion (answered 2026-12-15; the table follows the recorded answers)

| # | Question | Answered |
|---|---|---|
| O2 | How do v1 owner answers enter v3, when v3 forbids synthetic receipts? | `software/ontology/decision/v3-convert-v1-answers` = fable-reviews: Fable re-reviews the converted answers on the owner's behalf and carries them over; only an answer the new knowledge base shows needs revising comes back to the owner. |
| O3 | What is the batch grain of that review? | `v3-convert-review-grain` = per-row-area: one card per design-v3 §9 disposition row and area. |
| O4 | v1 holds agent answers that changed an owner answer (for example `actor-layers`). | `v3-convert-agent-changes` = owner-wins: the owner's answer converts as effective; the agent's change becomes a pending proposal. |
| O5 | v3 has no layers, but the constitution holds `layers-split-business-from-technical`. | `v3-layers-principle` = reword: the idea stays, worded without layers (what is decided is recorded apart from how it is built). |
| O7 | The tracker sync, the board, and the decisions now waiting in v1. | `v3-retire-sync-board`: retire the sync and the board with v1; convert waiting decisions as unanswered. |

Still waiting on the owner: the id clash of an entity and a term, or a principle and a decision (`software/ontology/decision/v3-convert-id-clash-kinds`, proposed, class A of the rehearsal).

O1 (may lanes run beside the approved slice order?) is answered by the owner's "full throttle in parallel", 2026-12-15.
O6 (answer speaker) is implemented: absent `--by` means agent, `--by owner` is explicit,
and agent answers require `--delegated`. `show` prints "local trust: weak".

## Phase 4: conversion and switch-over (gate: phase 3 passes)

- A version-specific reader maps v1 addresses to v3 identities (decision 11).
- Old content stays recoverable.
- Changed meaning comes back to the owner for batch review.
- First target: ogy's own `docs/kb`.
- Then `ogy` points at v3, and v1 is read only through the converter.

Pass: ogy's own KB converts. The owner reviews the changed-meaning batch in one or two sittings. `just check` is green on v3.

## Phase 5: skills and extras

- The capture skill rewritten for v3:
  - the "does the starter wait?" question;
  - the gap rule;
  - read-back.
- The elicit skill trimmed to what v3 still needs.
- The MCP adapter on the 6 commands.
- The board, later and only if still wanted.
- Retire v1's commands, kinds and skill sections. Each one is listed with where its job went, from the map in design-v3.md.

## Phase 6: measure the claim (gate: owner)

- **The one claim left standing:** ogy as a design checker makes holes visible and forces a decision at each one.
- **Test:** two real designs captured with and without v3, counting holes found before building and the owner's minutes.
- **Not this:** builder memory. E14 and E15 found no effect there.

## Hardening backlog (no owner gate)

Every session ends a task by naming what it would also do if we weren't being lazy. Each item becomes a bead, labelled v3, and a
line here (owner, 2026-12-13). The watchdog loop works through them with Codex workers and merges under the standing approval.

- ogy-pf6w: canonical YAML replacement (any-yaml), then migrate the fixture writes.
- ogy-rumi: plain YAML value reader that rejects cyclic aliases, non-text keys and odd scalars at a named path.
- ogy-ujtl: hook operations bound to one Git index.
- ogy-cdhf: typed commit lookup, and checkout guards that refuse parent-link escapes.
- ogy-sr30: durable reservations for retired ids.
- ogy-fmjr: mark preview snapshots so that no writer can save them.
- ogy-ciho: `--repo` flag for v3.
- ogy-fwke: git-porcelain regular-file accessor for historical trees.
- ogy-pl65: versioned constitution config and history-backed answers. It may wait on the phase 3 fold decisions.
- ogy-yq5i: retain reproducible, process-local receipt validator and binding mutation proofs from round 3.
- ogy-dc4o: research journal into a2kay.
- ogy-yxi0: shelf process-lock opt-out of parent creation, after a stray `/tmp/.git` on 2026-12-13.
- ogy-t6it: shelf `unsafe_repo_path` caps the whole path at 255 bytes; Git allows longer.

- ogy-xy7h: shelf subprocess cleanup warnings in passing test runs.
- ogy-6q46: test the Git directory being removed between validation and lock.
- ogy-mqf6: drop the shelf source overrides once ogy's pins align.

- ogy-yeh8: long-path regression on macOS.
- ogy-x59i: Unicode path segments at 255 and 256 bytes.

- ogy-cz1n: property tests for any-yaml's plain reader.

- ogy-2x55: one command for the v3 fixture parity comparison against main.

- ogy-w0u9: remaining quiet Git probes (upstream, staged HEAD).
- ogy-fk5q: checkout reads that resist a symlink swap.

- ogy-84p6: pre-push hook with mixed multi-ref input.

- ogy-7vl7: index_from_env with symlink and .. paths, and linked worktrees.
- ogy-5p69: lossless file-name decoding across git-porcelain.

- ogy-dsah: ogy.v3 --repo with linked worktrees and ambient Git overrides.

- ogy-8v9u: v3 path containment on case-insensitive and Windows filesystems.

- ogy-mdr5: benchmark pre-commit changed-path detection on a large KB.

- ogy-rgrz: guarded batch reads for v3 snapshot loading.
- ogy-20p8: FakeRepo models every tree-entry mode.

- ogy-rh55: an import retains content for a value that is live again (slice 19 review).
- ogy-h4zr: phase 4 conversion of legacy `removed.yml` ledgers and slice 17 qualified-loss puts.
- Slices 22 and 28 carry a note: removing inline answers hid recorded choices from `show`; they bring it back from history.

- git-porcelain: strict ls-files framing in the remaining parsers (capture, history, read and files); write-feeding ones first.
- v3 historical reads: cut the 7 extra Git calls (reuse validated tree metadata); competing-refusal and missing-blob regressions; keep the comparison harness.
### Panel and role skills (Claude runs; not the Codex loop)

These are the not-lazy list from the expert-skills session, 2026-12-13. The skills are in iorlas-wip/skills, uncommitted. The beads
are in ogy's tracker, labelled `panel-skills`.

- ogy-ficv: filled example in panel/SKILL.md from PN-01.
- ogy-e63m: one panel case with the synthesiser on Fable.
- ogy-venl: rerun PN-04 and AD-09 after the fixes.
- ogy-14t0: AD-02a, IE-11 and PN-06 on Claude.
- ogy-aj4z: the synthesis check as a script.
- ogy-m5v8: a reviewer objection names the attack the guard stopped.
- ogy-1jlj: narrow intent-engineer routing; it takes about 284 of A9's items instead of 65.
- ogy-ibtv: fix-round regressions on Sonnet.
- ogy-5q49: no-skill baselines on Sonnet.
- ogy-lcj6: commit and release the seven skills (the owner's word).

## On purpose later

- The Rust rewrite.
- Executable contracts beyond the selected money, time and permission policies.
- The board.
- Capture from existing code.

## Risks

- **T1 can pass on paper and fail in code.** Phase 2 exists to catch that early.
- **Capture is the weak point.** No checker sees a call nobody wrote down. The capture skill is the only defence.
- **78 fields is still a lot.** Phase 3 should count which fields T1 and the pet shop actually needed. Low use alone never decides a
  cut, but it shows where to look again.
- **Freezing v1 (G1a) leaves 34 decisions unanswered.** Most become moot under v3. The converter shows which ones still matter.

## Answer speaker audit follow-up

[Answer speaker audit](answer-speaker-audit.md), `ogy-vnxu`: v1 stays frozen. The following v3-labelled beads carry
retirement or switch-over acceptance, not v1 patches: `ogy-rg75` (answer), `ogy-txng` (bulk reply), `ogy-rvz9`
(individual reply), `ogy-alrc` (review trust), `ogy-14s1` (put exclusions), `ogy-rnb8` (agreement-bearing option patches),
`ogy-7fyt` (raw answers), `ogy-du8r` (raw agreements), `ogy-4edj` (agreement carry-forward), `ogy-w2ag` (delegation roots), `ogy-3zp4` (MCP answer),
`ogy-dcb2` (MCP reply), `ogy-ki2i` and `ogy-yrwb` (board POST retirement, O7), `ogy-nzc5` (capture examples).
Slices 23/24 must attach real answer/reply verbs to the shared v3 speaker adapter. Separate bead `ogy-zaqw` owes the
independent AD-09 W12/W13/W14 agent review with a frozen scenario and per-row outcomes in the eval ledger and metrics.
