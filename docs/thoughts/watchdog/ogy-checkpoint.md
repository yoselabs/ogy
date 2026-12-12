# Watchdog checkpoint: ogy

Loop: cron job `0207d4f4`, every 30 minutes at :07 and :37, session-only. Owner set it up on 2026-12-12.

- **Backlog:** v3 roadmap only. These are the beads labelled `v3`. v1 beads stay frozen.
- **Approval:** bd memory `standing-approval-ogy`, owner 2026-12-12. Covers push, PR and merge with a merge commit after a green
  `just check`, and shelf tags. Never force-push, delete branches or data, or change CI or permissions.
- **Workers:** Codex Sol builds; Astra 6.3 analyses. Every brief ends with WHAT ELSE, and each item becomes a bd item.
- **Owner asked:** fetch main often.

## Run 1, 2026-12-12 ~21:50

| Step | Result |
|---|---|
| Preflight | Branch `claude/complexity-requirements-reflection-b1b017`, 1 ahead of `origin/main`, 0 behind. Tree: `docs/thoughts/roadmap.md` (mine) and `evals/T1-capture/` (mine). bd resolves to the main checkout's `.beads`. |
| Beads created | ogy-g9h2 (commit roadmap and T1), ogy-dc4o (a2kay journal, after reset), ogy-w7kd (T1 Opus arm, after reset), ogy-8czu (fold T1 findings, after w7kd), ogy-rhpn (thin checker, deferred: needs owner go-ahead, over 2 hours). |
| Workers | None running from this loop. |
| ogy-g9h2 | T1's delegate 0.58.0 copy moved out of the repo, with its source noted in `evals/T1-capture/input/SOURCE.md`. Full gate running. |
| Blocked | ogy-w7kd and ogy-dc4o need Claude, which is past the 85% stop (88%) until the reset at 2026-12-13 14:00 UTC. |

## Run 1, continued, ~22:10

| Step | Result |
|---|---|
| ogy-g9h2 | Done. `just check` green (local, and again in pre-push). Commit e982be0d pushed; PR yoselabs/ogy#14 merged with a merge commit as 61d29d27. Review: self (docs only, no CI checks configured). Bead closed. |
| Delegate | Health check passed: a Sol scout answered correctly. |
| ogy-rhpn | Owner go-ahead 2026-12-12. Slice 1 dispatched to Sol: worker 34653c1f, brief at scratchpad/v3-slice1.md. Pending verification. |
| Attempts | ogy-rhpn slice 1: 0 failures so far. |

## Run 2, ~22:40: verify ogy-rhpn slice 1

| Step | Result |
|---|---|
| Diff | `src/ogy/v3/` (9 files, max 199 lines), `tests/test_v3.py`, 3 fixtures, `ogy3` recipe, an import-linter forbidden contract (v3 imports no v1 module), and ledger and metrics rows marked untested. Matches the brief. |
| Gate | `just check` exit 0: "gate ok, 2 ok, 17 skipped" (cached receipts from the worker's run on the same tree). The worker reports 1,285 Python tests, including 41 v3 tests. The pre-push hook re-gates the commit. |
| Probe | On T1: 14 C5d/C5f findings on both spawn steps, with C5f on launch and resume. `--ready flow/launch` lists failure, report and silence. The handled fixture is clean, exit 0. Unknown flag exits 2. |
| WHAT ELSE | Became beads: slice 2 P5 accepted-gap; broader readiness and presentation. |

## Run 2, continued: review of PR yoselabs/ogy#15

Astra (worker ae2104eb) verdict: **fix first**. It found 4 high and 3 medium defects: circular starts pass C5a; a delayed ack passes; option
sets do not see their own creations and `proposal.chose` is unchecked; invalid durations pass C5f; unrelated C1 findings veto readiness;
`typo: null` is not refused; the unknown-flag test passes for the wrong reason. The import contract was verified to catch v1 imports.
PR 15 is not merged. The fix round went to Sol (brief at scratchpad/v3-slice1-fix.md). Attempts on ogy-rhpn: 1 (the review found
defects; not a worker failure).
Fix round (Sol 438d726e): 7 regression tests added. `just check` green (1,303 tests). The T1 probe still finds 14 spawn findings, and
`--rea` exits 2. Committed, pushed and merged under standing-approval-ogy.

## Run 3, ~22:45: ogy-w4pr slice 2 (P5)

Sol (8f71c139) built P5. My gate is green and the T1 probe gives 14. Astra review (869948f8): **fix first**, with 2 high and 3 medium
findings plus 1 from WHAT ELSE:
- the granting decision is outside the readiness closure;
- a recipient-less call can be accepted;
- one acceptance clears two obligations;
- the tests assert counts only;
- a same-named step in another flow inherits the exceptions;
- nonsense obligation combinations are not refused.

The fix round went to Sol (scratchpad/v3-slice2-fix.md). WHAT ELSE from slice 2: history-backed answers (model.py) are owned by the
future history adapter, already in the roadmap phase 3; broader claims are ogy-uirf.
Fix round 1 (Sol 24d1436a): gate green, 1,327 tests. Astra re-review (7c958b00): all 6 items fixed and confirmed by mutation, but 2 new
high bypasses of granting-decision integrity (traversal stops at the decision; option `sets` findings are filtered out). Fix round 2
sent to Sol with a property test (readiness ⊆ plain check across the grant's closure). Attempts on ogy-w4pr: 2 review rejections. If
round 2 fails re-review, park it for the owner.

## Run 3, end: ogy-w4pr parked

Fix round 2 (Sol 239afb9c): gate green, 1,357 tests; both bypasses fixed, and the property test is confirmed by mutation (18 and 3
failures with the fixes disabled). Astra re-review (fd9d5355): **fix first** again, with 2 new high bypasses: nested grants (grant
discovery does not iterate to a fixpoint, cli.py:63-66) and an invalid cross-flow start that hides C5a on a granted flow
(graph.py:61-67).

Third review rejection, so the bead is **parked for the owner**. The pattern: each round patches the closure and a reviewer finds
another way around it. The likely real fix is structural: compute readiness as plain `check` findings filtered to a closure computed to
a fixpoint, which needs a design call. The work is kept on PR 16, not merged. main is untouched.
