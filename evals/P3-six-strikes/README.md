# Six v3 strikes: deterministic acceptance record

Latest correction: CLI readiness refusals now use the same unconditional six-line
function as the normal readiness renderer. All three new CLI regressions failed
before repair because disclosure was absent; exit codes were already correct.
Bare `just check` passes 2,681 Python tests and 38 shell scenarios;
`just ogy check` passes. This remains untested as an agent eval.

A1 reproduces on HEAD and now lives in ogy-sr4b; its two regression cases are removed from this change, and the blocked validation below is historical.

Current conclusion: every readiness claim unconditionally names all six unbuilt
checks in a fixed order. Applicability detection and its shared-traversal changes
have been removed. The round-5 A1 identity repro also fails on HEAD in both answer
orders (exit 0 instead of 3); its structural repair is pending authorization.
Bare `just check` is blocked only by those two cases: 2,678 pass, two fail.
Lint, types, architecture and caps pass. Untested as an agent eval.

2026-12-14; ogy-ss29. **Untested as an agent eval.**

Decisions: `software/ontology/decision/v3-proposed-sections` (`merged`) and
`software/ontology/decision/v3-ready-unbuilt-checks` (`names-gaps`). Their KB files
are unchanged. Because earned-on-a-real-case, remove the six pure strikes;
because error-first, disclose agreed but unbuilt checks.

Question: can the six pure strikes remove their implementations while readiness
truthfully names every agreed but unbuilt check without recreating its analysis?
Primary deterministic metric: acceptance failures. Adoption requires zero plus
`just check` and `just ogy check` exit 0. Frozen scenarios: T1 and pet-shop,
unchanged. No agent arms, prompts, runs, scorers, question budget, blinding or
capture-quality measurement; no agent-effect claim.

## Readiness before and after

All six original readiness scenarios are in `tests/test_v3_readiness.py`.
Before values were checked with read-only probes before implementation.
The new acceptance tests retain declarations and projections; evidence records,
success requests, source-inspection selection and execution no longer exist.
Their absence is disclosed, never interpreted as passing verification.

| Scenario | Before | After |
|---|---|---|
| Projected parameter verification | V1a blocks; exit 1 | All six not built; exit 0 |
| Reordered inline patch, cached and uncached | V1a blocks; exit 1 | All six not built; exit 0 |
| Independent approval and verification | C10a and V1a block; exit 1 | C10a blocks; all six not built; exit 1 |
| Unknown source revision with observations requested | C1c blocks; exit 1 | C1c, All six not built; exit 0 |
| Explicit execution selection | V1b blocks; exit 1 | All six not built; exit 0 |
| Fresh failed evidence with success requested | V1b blocks; exit 1 | All six not built; exit 0 |

Every scenario asserts the same exact six-line list from the barrier display in
`design-v3.md`, including ordering and absence of duplicate disclosures. Scope,
source and contract declarations, and integrity faults do not change the list.
The independent approval case still exits 1 for C10a. T1 still exits 1:
14 C5d/C5f findings, 32 C4/C6 findings and five C8a hints remain. Removed flags
remain usage errors. `test_every_readiness_claim_names_the_same_unbuilt_checks`
also exercises two scopes without source or contract declarations, with and
without integrity corruption.

## Jobs removed or retained

| Removed mechanism | Where its jobs go |
|---|---|
| C1c inspection and `--observations` | Source declarations remain; readiness names inspection as not built. Snapshot Git reading remains. |
| V1a evidence claims and freshness | Contract declarations remain; readiness names freshness as not built. No evidence result types or storage is added. |
| V1b execution, `--run` and trusted runners | Contract declarations remain; readiness names selected execution as not built. Unused direct execution dependencies are removed; transitive shelf pins remain. |
| C2b, C3a, C5h hints | Term, avoidance, route and participant declarations remain; all three hints are always named unbuilt. C6b, C7a and C8a stay built. |
| Unknown area placement | Loading and preview require a known area id. Collisions, reservations and refusal of identity fills remain. |
| Mandatory `status:` prefix | Existing work labels and section names render directly. Waiting, deferral, responsibility, counts and readiness obligation labels remain. |

The nine kept sections are marked agreed. The six owner-agreed check rows remain,
marked not built. Cut-sheet answer 9 is deferred, not reversed. The two cut-downs
(#10 and #14) stay proposed for ogy-dqfo; their substance is unchanged.
Approval/history/receipt/authority slices 12, 19, 21, 23, 25 and 26 remain.

## Slice rows: exact before and after

### Row 3

Before:

```text
| 3 | **C1c observations** — §3. Inspect source locations and anchors at immutable revisions through shelf. | 1–2 | Missing, unknown and unavailable sources block observation alone. T1’s 45 unknown source revisions surface individually. | No |
```

After:

```text
| 3 | **C1c observations** — §3. Inspect source locations and anchors at immutable revisions through shelf. Removed by decision `software/ontology/decision/v3-proposed-sections`. | 1–2 | Not built; every readiness claim names all six agreed checks instead of claiming they ran. | No |
```

### Row 6

Before:

```text
| 6 | **V1a evidence freshness** — §§3, 6. Bind recorded results to host, inputs, runner and code snapshot. | 1–2 | Mutate each binding independently. Five-day expiry evidence cannot certify three days. | No |
```

After:

```text
| 6 | **V1a evidence freshness** — §§3, 6. Bind recorded results to host, inputs, runner and code snapshot. Removed by decision `software/ontology/decision/v3-proposed-sections`. | 1–2 | Not built; every readiness claim names all six agreed checks instead of claiming they ran. | No |
```

### Row 7

Before:

```text
| 7 | **V1b selected execution** — §§3, 6. Explicit trusted contract execution and result reporting. | 6 | Pass, fail, unavailable and not-run cases. Plain check never executes. Exercise shop’s `expiry-boundary` adapter. | No |
```

After:

```text
| 7 | **V1b selected execution** — §§3, 6. Explicit trusted contract execution and result reporting. Removed by decision `software/ontology/decision/v3-proposed-sections`. | 6 | Not built; every readiness claim names all six agreed checks instead of claiming they ran. | No |
```

### Row 8

Before:

```text
| 8 | **Definition and route hints** — §3 C2b, C3a, C5h. Add duplicate and avoided-word detection, complete existing route checks. | 2 | Positive and negative cases never block. Shop flags *stock*, competing animal definitions and a mismatched clerk route. | No |
```

After:

```text
| 8 | **Definition and route hints** — §3 C2b, C3a, C5h. Add duplicate and avoided-word detection, complete existing route checks. Removed by decision `software/ontology/decision/v3-proposed-sections`. | 2 | Not built; every readiness claim names all six agreed checks instead of claiming they ran. | No |
```

### Row 14

Before:

```text
| 14 | **Three barriers and readiness display** — §§4, 6, P4. Save eligibility, integrity-only handoff, scoped claims and `ogy-ldge`. | 3–13 | Exact-text approval and evidence per obligation. T1 plain check exits zero with holes, readiness fails. Shop separates structure, approval and verification. | No |
```

After:

```text
| 14 | **Three barriers and readiness display** — §§4, 6, P4. Save eligibility, integrity-only handoff, scoped claims and `ogy-ldge`. | 2, 4–5, 9–13 | Exact-text approval per obligation; all six unbuilt checks are always named. T1 plain check exits zero with holes, readiness fails. Shop separates structure and approval; verification is not built. | No |
```

### Row 30

Before:

```text
| 30 | **End-to-end T1 and pet-shop pass** — Roadmap Phase 3, §§7–8, 11. Fresh capture through builder handoff. | 1–29 | Discover detached call unprompted, partial save, review, stale refusal, valid answer, handoff. Compare notification and bounded exception, concurrent runs, late and new results. Verify five→pending three→effective three and stale evidence. Record eval, ledger and metrics. | Yes |
```

After:

```text
| 30 | **End-to-end T1 and pet-shop pass** — Roadmap Phase 3, §§7–8, 11. Fresh capture through builder handoff. | Remaining slices 1–29 | Discover detached call unprompted, partial save, review, stale refusal, valid answer, handoff. Compare notification and bounded exception, concurrent runs, late and new results. Verify five→pending three→effective three and explicit disclosure that source inspection and verification are not built. Record eval, ledger and metrics. | Yes |
```

## Validation

The six acceptance scenarios failed against the old implementation before the
code change. `just install`, `just ogy check` and bare `just check` exit 0.
The pre-review Python suite passed all 2,663 cases; lint, types, dependencies,
architecture and size checks passed. That acceptance set omitted A1/A2 and is
superseded by the expanded review validation below.

## Line counts

Counts compare session-start content to final content; replacement lines count
as one removal and one addition. They exclude the two pre-existing KB files.

| Scope | Removed | Added | Net |
|---|---:|---:|---:|
| Source | 675 | 31 | -644 |
| Tests | 1672 | 224 | -1448 |
| Design documents | 187 | 75 | -112 |

The four deleted source modules account for 439 removed lines; the four deleted
test files account for 1,495. The unused direct dependency declarations remove
two pyproject lines and four generated lockfile lines; transitive dependencies
and shelf source pins remain. Ledger, metrics and this new acceptance record are
additions, excluded from the design-document row above.

## FIX-FIRST review corrections (A1, A2, D1, D2)

The applicability repairs from the first four review rounds are withdrawn.
`unbuilt.py` and the projection, supersession, sibling, step-bound, matching and
paired applicability tests are deleted. They recreated analysis of struck checks.
D1 stays: the raw-choice architectural guard in `test_v3_model.py`, real Git
replacement-object checks in `test_v3_git_reader.py`, and blank/missing contract
runner validation in `test_v3_transactions.py`. D2 stays: contracts are declarations
and their checks are deferred in the spec; #10 and #14 remain proposed and unchanged.

## Replay corrections (A, B1, B2)

Historical scoped-applicability conclusions are superseded by unconditional disclosure.

## Third replay corrections (A, B)

Historical scoped-applicability conclusions are superseded by unconditional disclosure.

## Fourth replay corrections (B1, B2)

Historical scoped-applicability conclusions are superseded by unconditional disclosure.

## Unconditional disclosure and round-5 structural repro

The owner directed a fixed list under the existing names-gaps decision. This is
**untested as an agent eval**. The primary metric remains acceptance failures;
adoption requires zero and both gates green. No model comparison or agent metric
is measured.

`assignments.py`, `candidates.py` and `inspections.py` are restored byte-for-byte
to HEAD. The `links.py` traversal is restored too; its only retained removal hunk
drops references to the deleted V1a and contract-success rules in responsibility.
Readiness's six literal lines are its sole disclosure mechanism; its built-check
exit-code policy remains unchanged. The six original acceptance cases assert the
fixed list, including the C10a approval failure.

`test_reviewed_nested_identity_collision_still_refuses_readiness` covers Astra's
round-5 A1 in both answer orders: a surviving reviewed term creation, superseded
flow prescription, and a waiting option that creates an actor of the same id and
introduces a changed nested term creation equal to the surviving prescription.
The collision must give R1 and exit 3. The corrected reproduction fails on the
pre-restoration worktree and on a read-only export of all HEAD Python sources:
both orders return 0. The initial test fixture omitted the supersession field
selector and was corrected to `((),)` (the whole target) before this comparison.
No branch, checkout, index or tracker state changed for the HEAD run.

Final validation: bare `just check` exits 1 solely for the two A1 answer-order
cases; 2,678 Python tests pass. Lint, types, dependencies, architecture and caps
pass. The six acceptance scenarios and independent D1 guards pass. Shell scenarios
do not run after the Python gate fails. `just ogy check` exits 0. The required
three-file diff is empty. Structural repair awaits the owner's response to the
scope clarification: HEAD also fails, while this task requires restoring its
shared traversal. No fix is hidden in another module and the regression is neither
weakened nor marked expected-to-fail. Previous acceptance conclusions were incomplete.


## Retained hunks outside the pure removals

| File or hunk | Reason retained |
|---|---|
| `readiness.py`: fixed `unbuilt_checks` list and its insertion in `render` | Explicit instruction to print the same six lines for every readiness claim without changing its exit code. |
| `test_v3_readiness.py`: six acceptance cases and fixed-list helper; unconditional-list test | Explicit acceptance coverage for the fixed disclosure, C10a independence, scopes and corrupt bases. |
| `test_v3_model.py`: raw-choice architectural guard | D1: moving a still-needed independent guard out of a deleted module. |
| `test_v3_git_reader.py`: replacement-object tests | D1: preserve immutable explicit-snapshot coverage after removing observations. |
| `test_v3_transactions.py`: blank/missing runner validation | D1: contract declarations still require valid runner fields under R1. |
| `test_v3_patches.py`: round-5 A1, both answer orders | Explicit new structural regression; reproduces on HEAD as well as this worktree. |
| `design-v3.md`: D2 declaration/deferred-check wording and unconditional barrier list | Explicit spec corrections and the names-gaps decision. |
| Slice rows, roadmap, strike-list pointer, acceptance record, ledger and metrics | Explicit documentation and untested-agent-eval record requested for the removal. |

No other production hunk outside removal and the fixed disclosure is retained.
In particular the three shared files have no diff, and `links.py` has only the
removal of responsibility branches for deleted verification rules.


## CLI readiness early-return disclosure

Question: does every parsed `--ready` path print the same six-line list exactly
once while preserving its exit code? Primary metric: acceptance failures;
adoption requires zero and both gates green. **Untested as an agent eval**;
no model comparison or agent metric is measured.

`test_cli_early_readiness_refusals_disclose_all_unbuilt_checks` uses the public CLI
and a copied pet-shop fixture. Its three cases were observed failing before the
fix: an unrelated malformed actor gives exit 3, `flow/missing` gives exit 1,
and `actor/clerk` gives exit 1. Every case reaches its expected diagnostic and
exit before failing on the missing six lines. Each now asserts the complete list
in its stable order, catching duplicates as well as omissions.

`readiness.unbuilt_checks()` is the single function holding and rendering the
six lines. `Readiness.render()` uses it for normal and corrupt-base claims; the
CLI uses it before loader refusals and invalid-target returns. Repository/load
exceptions also disclose it when a parsed readiness claim exists, preserving
the existing usage/integrity exit code. Other commands do not acquire disclosure.
No applicability detection or structural traversal changes are introduced.
Final validation: bare `just check` exits 0 with 2,681 Python tests and 38 shell
scenarios; `just ogy check` exits 0. All three CLI cases were seen red before
repair and now pass. Acceptance failures: zero. The invalid-target diagnostic
remains last, preserving the existing independent metadata test unchanged.
Lint, types, dependencies, architecture and caps pass. A1 remains in ogy-sr4b.
