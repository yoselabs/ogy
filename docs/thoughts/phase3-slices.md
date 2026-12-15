# Phase 3 slice plan (Astra, 2026-12-13)

Written by Astra (delegate worker 46ca981d) during the owner's unattended window ("Go unattended for next 18 hours"). The watchdog works through it in order. The owner approved slices 15–30, in order, on 2026-12-14; slices 1–14 are merged.

## Phase 3 · v3 core

**30 PRs, approximately 30 Codex hours.** PRs 1–14 can start before the T1 spec fold. PRs 15–30 follow it.

Every PR stays within `ogy.v3`, adds independent pytest coverage and passes `just check`. Preserve the full plain check, recursive option projections, fixpoint dependency closure, structured finding identities and P5 regressions throughout.

Slice 12 preserves approved meaning through R3 only. Real receipts, answer transactions and authority wait for slices 21, 23 and 26 against design-v3 §5.

| # | PR title and spec scope | Depends on | Acceptance tests and case probe | T1 fold |
|---|---|---|---|---|
| 1 | **Snapshot context** — §§2, 6. Versioned format, constitution selector, explicit snapshot reads. First half of `ogy-pl65`. | Phase 2 | Reject unavailable revisions and unsupported formats. Changing the designated constitution changes grounding. Load T1’s `base.yml`. | No |
| 2 | **Structured claim findings** — §§3–4. Add claim category, snapshot, responsible party and next action to findings. | 1 | Preserve identities, option differences and explanation edges. T1 retains its 14 call and 32 reason/data findings. | No |
| 3 | **C1c observations** — §3. Inspect source locations and anchors at immutable revisions through shelf. Removed by decision `software/ontology/decision/v3-proposed-sections`. | 1–2 | Not built; every readiness claim names all six agreed checks instead of claiming they ran. | No |
| 4 | **C9d conflicting assignments** — §§3, 5. Compare effective field prescriptions and explicit supersession. | 2 | Equal assignments pass, incompatible overlaps fail, partial supersession stays bounded. Shop’s pending three days creates no conflict. | No |
| 5 | **C10a approved meaning** — §§3, 5. Compare claimed meaning with effective answer snapshots. | 2, 4 | Missing approval and changed meaning fail. Shop’s five days remains approved while three is pending. | No |
| 6 | **V1a evidence freshness** — §§3, 6. Bind recorded results to host, inputs, runner and code snapshot. Removed by decision `software/ontology/decision/v3-proposed-sections`. | 1–2 | Not built; every readiness claim names all six agreed checks instead of claiming they ran. | No |
| 7 | **V1b selected execution** — §§3, 6. Explicit trusted contract execution and result reporting. Removed by decision `software/ontology/decision/v3-proposed-sections`. | 6 | Not built; every readiness claim names all six agreed checks instead of claiming they ran. | No |
| 8 | **Definition and route hints** — §3 C2b, C3a, C5h. Add duplicate and avoided-word detection, complete existing route checks. Removed by decision `software/ontology/decision/v3-proposed-sections`. | 2 | Not built; every readiness claim names all six agreed checks instead of claiming they ran. | No |
| 9 | **Coverage and choice hints** — §3 C6b, C7a, C8a. Retain consumer detection, unanswered pains, `{fill: name}` and the single-option hint; no duplicate-option detector. | 2 | Keep named deferrals because the work display reads `defers`. Test typed fill-in exemption. T1 flags its five single-option decisions. | No |
| 10 | **R1 transaction integrity** — §§2–3. Extend existing shape validation to batches, reserved identities, patch and fill-in types. | 1–2 | Invalid member rejects the entire batch. Unknowns and unresolved references survive. T1’s incomplete launch remains saveable. | No |
| 11 | **R2 stale inspection** — §§3, 5. Pure validators for inspected targets, absence assertions and displayed bindings. | 10 | Changed targets, colliding creates and altered bindings fail. Unrelated edits pass. Change shop hold after inspection. | No |
| 12 | **R3 protected meaning** — §§3, 5. Refuse direct replacement of approved meaning; no in-memory authority, grant or receipt model. | 4–5, 10–11 | Direct replacement, raw answer edits and chosen-option rewrites fail. Shop’s proposed or pending three days preserves five. Real receipts, answers and authority wait for 21, 23 and 26. | No |
| 13 | **Five computed statuses** — §3 Computed work, F2. Derive hole, to ask, waiting, parked and settled from findings and decision facts. | 2, 5, 9, 12 | Check precedence, overlapping counts, exclusive settlement and visible parked holes. T1’s unknown reasons stay research work. | No |
| 14 | **Three barriers and readiness display** — §§4, 6, P4. Save eligibility, integrity-only handoff, scoped claims and `ogy-ldge`. | 2, 4–5, 9–13 | Exact-text approval per obligation; all six unbuilt checks are always named. T1 plain check exits zero with holes, readiness fails. Shop separates structure and approval; verification is not built. | No |
| **Gate** | **Fold T1 findings into the spec** — §§2, 5. Establish the business/config boundary and default grant for cheap, defensible gaps. | Owner’s spec decisions | Classify shop hold, delegate deadline, model defaults and report ordering. Preserve frozen T1 for comparison. | **Gate** |
| 15 | **Candidate batches and identities** — §§2, 6 `put`. Bootstrap, allocate stable ids, apply sparse patches and preview complete batches. | 10–14, fold | Reordering preserves ids, same-batch creations resolve, omitted fields survive. Capture T1 under the revised parameter boundary. | Yes |
| 16 | **Atomic candidate writer** — §§4–6. Writer lock, inspected baselines, validation, publication and rollback. | 15 | Concurrent edits and injected failures leave one intact base. Save and reload T1 with its handling holes. | Yes |
| 17 | **Durable event records** — §5 Durable tool records, §10. Implement 15 event members and immutable before/after content. | 16 | Round-trip operation-specific records, reject malformed imports, recover successive pre-commit snapshots. Retain shop’s five-day baseline. | Yes |
| 18 | **Moves, withdrawals and conversions** — §§2, 5–6. Complete `put` operations, record losses and reserve removed identities. | 17 | Moves preserve meaning, withdrawals require reasons, removed ids cannot return. Withdraw a T1 draft and recover its content. | Yes |
| 19 | **Effective history projection** — §§5, 7 P5. Derive effective choices, prescriptions, deferrals and exceptions from reviewed history. Complete `ogy-pl65` with PR 21. | 4–5, 17–18 | Edited candidate options cannot change effective answers. T1’s accepted gap remains bounded to the reviewed call and results. | Yes |
| 20 | **Review consequences** — §§5–7, P1, P3. Ordered cards, current meaning, sparse effects, alternatives and typed fill-in previews. | 15, 19 | Golden displays distinguish immediate id from eventual report and common from branch effects. Compare T1 poll, notify and exception. | Yes |
| 21 | **Tool-bound receipts** — §5 Review and activation, §10; coordinator decisions C8/C15 (2026-12-15). Eligibility is displayed and fingerprinted; the speaker stays on the event. Derive position-free card fingerprints and one display fingerprint. Re-render under the answer lock; retain five members plus the display inline with the answer event. Store nothing between review and answer. | 11, 17, 20 | Refuse fingerprint mismatches, altered order, missing targets and stale authority. Review shop’s three-day change against five. Validate historical receipts without re-rendering; use one builder for live review and answer fixtures. | Yes |
| 22 | **Review and focused show** — §§5–6; C8. Display fingerprints, reopened cards and changed meanings through both commands. | 20–21 | Help and unknown flags are read-only. Store nothing between review and answer; display creates no assent. T1 review binds exactly the displayed questions. | Yes |
| 23 | **Owner answer transaction** — §§5–6. Single and batch choices, bound fill-ins, live paraphrases and atomic activation. | 12, 16–17, 21–22 | One stale card rejects everything. A fresh T1 notification choice and deadline publish together. Reject ambiguous replies. | Yes |
| 24 | **Pending answers and corrections** — §5 Review and activation, steps 3 and 6. Notes, hedges, rejection and append-only clarification. | 23 | A conditional answer remains waiting. A rejection changes no policy. Shop retains five until unconditional clarification. | Yes |
| 25 | **Switches and approved removals** — §5 Review and activation, steps 3–5. Reconstruct reviewed baselines, reversals and named supersession. | 4, 18, 23–24 | Preserve disclosed independent edits, reject hidden displacement, exercise null field and target. Switch shop from five to three. | Yes |
| 26 | **Authority and explicit delegation** — §5 Who answers a gap. Trusted identity, bounded grants, conditions and activation-time revalidation. | 12, 19, 21, 23 | Reject self-grants, subdelegation, future members, replay and owner replacement. T1 grant excludes an added decision. | Yes |
| 27 | **Default grant and gap rule** — §5, decision 2, F2. Apply the folded default grant and record agent decisions with reasons and veto paths. | 13, 26 | Agent decides defensible report order. Unknown silence duration, permissions and doubtful choices reach the owner. T1 avoids unnecessary questions. | Yes |
| 28 | **Builder show and read-back** — §§5–6. Constitution, glossary, work, schemas, effective and proposed views, history, differences and reverse impact. | 13–14, 19, 24–27 | Exact displays separate reasons from impact. T1 discloses agent choices, notes, removals and accepted limitations after reopening. | Yes |
| 29 | **Find across history** — §6 `find`. Search words and stable identities across live, removed, superseded and rejected meanings. | 17–19, 25 | Search shop’s five-day answer after switching to three. Recover rejected choices and removed T1 drafts. Verify all six command help contracts. | Yes |
| 30 | **End-to-end T1 and pet-shop pass** — Roadmap Phase 3, §§7–8, 11. Fresh capture through builder handoff. | Remaining slices 1–29 | Discover detached call unprompted, partial save, review, stale refusal, valid answer, handoff. Compare notification and bounded exception, concurrent runs, late and new results. Verify five→pending three→effective three and explicit disclosure that source inspection and verification are not built. Record eval, ledger and metrics. | Yes |

Slice 12 retains R3 baseline protection only. Slices 19, 21, 23, 25 and 26 retain
their real approval, history, receipt and authority work against design-v3 §5. They do not implement source inspection, evidence freshness or selected execution.
Cut-sheet answer 9 is deferred, not reversed. Slice 30 tests disclosure of those missing
checks under decision `software/ontology/decision/v3-ready-unbuilt-checks`.

### Risks

- **Authority depends on trustworthy snapshots.** Keep synthetic history fixtures isolated until receipt validation and effective projection are integrated.
- **Readiness regressions are easy to introduce.** The existing CLI returns failure for ordinary holes. PR 14 deliberately changes that contract while preserving diagnostic coverage and scoped blocking.
- **The parameter fold changes expected capture volume.** Preserve the original 54-entry T1 baseline and measure the revised capture separately.
- **Atomic storage, receipts and switching carry the greatest estimation uncertainty.** The hour-per-PR estimate assumes reusable shelf facilities.
- Both requested bead descriptions and acceptance criteria were recovered from the passive Beads backup. No tracker commands, repository changes or tests were run.

WHAT ELSE
