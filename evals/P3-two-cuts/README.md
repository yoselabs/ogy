# Two v3 cut-downs: acceptance record (ogy-dqfo)

Untested as an agent eval. This implements the owner's merged answer to
`software/ontology/decision/v3-proposed-sections`, because
`constitution/principle/earned-on-a-real-case`. No agent runs or metrics are claimed.

## Removed jobs and their destinations

- Synthetic `ProtectedBatch` answer events, claims and receipt, `Authority`, `Grant`,
  `Receipt`, `AnswerEvent` and `review_binding` are removed, including the now-empty
  wrapper and records module. Real receipts go to slice 21, answer activation and
  claim validation to 23, identity and bounded grants to 26, against design-v3 §5.
- Receipt equality, display tampering, owner/delegate attribution, event replay,
  pending-event activation and combined event validation tests go with that model.
  Existing raw-write, history, typed-value, removed-id and direct-replacement tests stay.
- Duplicate-option comparison, its pair findings and comparison-only test cases go.
  Single-option and fill-marker tests stay. C6b and C7a remain unchanged.
- The effects accessor also compares a proposal with its effective answer for the
  work display. It moves to `work.py`; removing that comparison would incorrectly
  mark changed proposals as settled. Its existing work regressions stay.
- `defers` stays: `computed_work` in `src/ogy/v3/work.py` collects effective
  option targets and uses `names_work` to park only named work, while leaving
  holes visible. Existing work tests cover pending, unrelated and candidate-edited
  deferrals. `check_choices` also uses it for linked pain responses.

## Readiness inventory (class A)

The initial cut's claim that no readiness blocker was removed was wrong. Astra's
review found that ordinary batch safeguards were removed with the synthetic
authority model. These safeguards are restored independently of that model:

| Removed behaviour | Readiness today | After the cut |
|---|---|---|
| Duplicate effects (base and recursively projected options; typed/null/deferral/whole-sets comparisons) | C8a hint, never a blocker (`blocking` excludes hints) | Hint disappears; no blocked claim becomes ready |
| Receipt authenticity, cards/order/meaning/targets/effects/authority/speaker validation | Batch preview only; never called by `check` or `Readiness` | No public receipt or answer-event input; envelope metadata is refused by R1 |
| Owner/delegate grants, scope, conditions, replay and subdelegation | Batch preview only; no CLI readiness path | Deferred to real authority and answer transactions, no synthetic activation surface |
| Pending/unresolved events, claims, selected effects and combined answer validation | Batch preview only; no readiness path | No event/claim input; raw answer edits and dangling-answer activation still refused |
| Surviving prescription fingerprint checks | Ordinary batch preview must refuse any changed approved fingerprint | Restored independently of events; finite-float comparison uses the same canonical JSON encoding as the fingerprint |
| Materialized inline answers | Preview-to-Readiness must keep C10a when a projected short option rewrites long to three days | Answers are fixed from the base before projection, including explicit empty tuples; C10a blocks with exit 1 |

`Readiness.exit_code` still blocks every integrity finding globally, and in-scope
structure and approval findings (including C9d conflicts and C10a missing/changed
approval). Unknown/fill parameters and destinations still block via C6a/C5c.
Pending prescriptions remain ineffective. Direct writes over five days still fail
R3, including typed replacements and null removal; raw assent and historical
option rewrites still fail. Base loading retains its existing provisional trust
and its explicit “not receipt-verified” display.

The self-approving replacement regression affects preview-to-Readiness; Astra
found no change to standalone CLI readiness. Both paths retain their blockers
after repair. The six-line not-checked list and its exact
ordered-list tests are unchanged. Phase 3 stays at 14 built checks and 3 built
hint families (C6b, C7a, C8a); removing a C8a variant does not remove a family.

## Slice rows before and after

Only rows 9 and 12 name the removed work. Future rows 21, 23 and 26 keep their
real receipt, answer and authority work. The synthetic-snapshot introduction and
the paragraph grouping slice 12 with that future work are corrected too.

### Row 9: before

| # | PR title and spec scope | Depends on | Acceptance tests and case probe | T1 fold |
|---|---|---|---|---|
| 9 | **Coverage and choice hints** — §3 C6b, C7a, C8a. Retain existing consumer detection, add unanswered pains and weak alternatives. | 2 | Cover deferrals, duplicate choices and fill-in exemption. T1 flags its five single-option decisions. | No |

After:

| # | PR title and spec scope | Depends on | Acceptance tests and case probe | T1 fold |
|---|---|---|---|---|
| 9 | **Coverage and choice hints** — §3 C6b, C7a, C8a. Retain consumer detection, unanswered pains, `{fill: name}` and the single-option hint; no duplicate-option detector. | 2 | Keep named deferrals because the work display reads `defers`. Test typed fill-in exemption. T1 flags its five single-option decisions. | No |

### Row 12: before

| # | PR title and spec scope | Depends on | Acceptance tests and case probe | T1 fold |
|---|---|---|---|---|
| 12 | **R3 protected meaning** — §§3, 5. Validate protected history, effective baselines, pending conditions and supplied authority. | 4–5, 10–11 | Reject fabricated assent, direct replacement and unauthorized activation. Shop’s proposed three days preserves five. | No |

After:

| # | PR title and spec scope | Depends on | Acceptance tests and case probe | T1 fold |
|---|---|---|---|---|
| 12 | **R3 protected meaning** — §§3, 5. Refuse direct replacement of approved meaning; no in-memory authority, grant or receipt model. | 4–5, 10–11 | Direct replacement, raw answer edits and chosen-option rewrites fail. Shop’s proposed or pending three days preserves five. Real receipts, answers and authority wait for 21, 23 and 26. | No |

## Validation

`just install` passed. `just ogy check` returned `ok`. Bare `just check`
passed: 2,627 Python tests and 38 shell scenarios. Lint, types, architecture,
dependencies and caps passed; unchanged gate steps used their existing receipts.
Those initial results preceded Astra's FIX-FIRST review; they did not prove the
missing ordinary-batch safeguards. The effects accessor still belongs to work.
The redundant identity map in `fault` is now removed. The finding-registry test
traces a forwarded variant to its call arguments rather than requiring an
identity map; registration and ambiguous-emitter checks remain intact.
No source or test cap was relaxed.

## FIX-FIRST review repair

The bare pre-fix `just check` ran 2,634 tests: five failed and 2,629 passed.
Both signed-zero rewrites and the inline self-approving projection failed at
their intended assertions; two additional scalar/nested literal comparisons
also failed. Explicit and explicitly empty answer sources were control cases.
Regressions live in `test_fingerprint_changing_chosen_option_is_refused`,
`test_projected_option_cannot_approve_its_own_replacement` and the existing
literal comparison matrix. All run under the required bare `just check`.
This remains untested as an agent eval.

Comparison audit: chosen-option history uses `Record.__eq__`, which delegates
to `same_literal`; raw-answer comparison uses that same comparator. Its finite
float branch now uses shelf's `canonical_json`, the encoding behind fingerprints,
so scalar and nested signed zero cannot compare equal. Protected prescriptions
are also compared by fingerprint as before the cut. Existing ordered cache keys
already distinguish signed zero. Fingerprint output itself is unchanged.

Fixing answers from the base makes the generic post-projection answer-equality
branch unreachable, so it is removed. The second `check_removed` scan is also
removed: ordinary batches cannot introduce new effective answers, and R1 checks
every identity in the complete projected candidate, including reservations.
The direct `transactions.py` precheck stays. Existing transaction tests cover
reserved/colliding projected creates in effective, superseded and unanswered
states. Snapshot answer and approval-claim inputs remain; only ordinary batch
inputs lost the removed event model. No authority or receipt model is restored.

No answers recorded, no Git commands or tracker writes. The KB reports 30
decisions waiting on the owner without stopping work. `ogy dropped` lists 124
existing items: 26 removals with plain reasons, 66 noted answers, 29 delegated
answers and 3 clearances without a moved test. None were added by this task.
