# Broader v3 structural readiness and dependency explanations

Untested as an agent eval. These are deterministic checker regressions against the frozen T1 snapshot,
not a capture-quality comparison under the eval protocol. No model comparison or capture metric was measured.

`src/ogy/v3/reasons.py` implements C4a–C4c. `src/ogy/v3/data.py` implements C6a, C6c and the C6b hint.
They run in the same plain check used by base snapshots, option projections and readiness. Reason and
fact-supply searches reach a fixpoint; an ungrounded cycle supplies neither rationale nor data.
The read-only prototype recognizes foundational decisions in the existing `constitution` area and uses
the projected answer only; this does not authenticate an owner answer or implement approval history.

`src/ogy/v3/graph.py` retains qualified reference subjects while traversing the existing closure.
References remain bidirectional except membership in the owning area. Each readiness finding prints its
dependency chain on the same line. Call findings carry structured obligation and result fields, group
by call and obligation, and show the eventual completion after the calling step. No diagnostic text is parsed.
Plain output stays one finding per line without the readiness suffix. Hints and accepted gaps remain visible.

Validation: `tests/test_v3_checks.py` covers failing and clean reason, parameter and supply cases,
rooted and unrooted cycles, option projections, exact readiness text and nonblocking hints.
The existing v3 regressions retain their diagnostic assertions independently of the explanation suffix.
Delegate fixtures now declare grounded reasons; the unused duration has a separate pain so sharing
a reason does not accidentally bring it into a call's closure.

Fix-round regressions in `tests/test_v3_checks.py` cover an unanswered constitution decision whose
option is named `unknown`, schema-declared optional reason chains, nonfinite parameters, blank units,
and timers requiring finite positive durations in time units. Answered delegation conditions count
their reads and parameter uses in the same supply and consumer checks as steps.
Dependency explanations now walk fixpoint parent pointers over qualified containment, reference and
eventual-result edges. Sibling reads cannot invent an edge between facts. Every displayed readiness
chain edge is checked against the closure graph across the three complete fixtures, each gap-decision
fixture composed with its calling flows, and frozen T1. These remain deterministic regressions,
untested as an agent eval; no capture metric or model comparison changed.

## Frozen T1 comparison

`just ogy3 check evals/T1-capture/sol/entries` exits 1: the original twelve C5d and two C5f findings,
plus these 32 findings. Every added check/subject pair agrees with `check.md`:

| Check | Subjects (one finding each) | Paper agreement |
|---|---|---|
| C4a | `flow/launch`, `flow/inspect` | Yes |
| C4a | `decision/resume-eligibility`, `decision/live-access`, `decision/refresh-policy`, `decision/result-responsibility`, `decision/result-timing`, `decision/late-and-concurrent-results` | Yes |
| C4a | `parameter/worker-timeout`, `parameter/activity-cap`, `parameter/web-idle`, `parameter/page-poll`, `parameter/web-start-wait`, `parameter/follow-up-deadline` | Yes |
| C4b | `flow/launch`, `flow/inspect`, `flow/resume`, `flow/refresh` | Yes |
| C4b | `decision/resume-eligibility`, `decision/live-access`, `decision/refresh-policy`, `decision/result-responsibility`, `decision/result-timing`, `decision/late-and-concurrent-results` | Yes |
| C4b | `parameter/worker-timeout`, `parameter/activity-cap`, `parameter/web-idle`, `parameter/web-port`, `parameter/page-poll`, `parameter/web-start-wait`, `parameter/follow-up-deadline` | Yes |
| C6a | `parameter/follow-up-deadline` | Yes |

C4c, C6b and C6c add no findings on T1, also matching the paper. This supersedes the C4/C6 and
dependency-explanation omissions in `v3-slice1.md`. Plain-check exit policy, observation checks,
authority/history, independent approval/evidence columns and verification remain outside this change.

Follow-ups: `src/ogy/v3/snapshot.py` needs versioned format/constitution configuration and a history-backed
answer projection before claiming authenticated constitutional approval; `src/ogy/v3/cli.py` still reports
structural readiness only. The richer claim columns and plain handoff policy remain in
`docs/thoughts/rethink/design-v3.md`, sections 3–5.
