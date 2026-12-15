### ogy-xnsw0 Leaf reconstruction preserves independent absence (2026-12-15)

Question: can the existing switch reconstruction preserve independently edited
leaves and absences across predecessor chains? Primary engineering metric:
incorrect card or activation leaf values. Adoption requires zero across both
layouts, batch/CLI answers, full v3, coordinator replay and the bare gate.
**Deterministic regression only; untested as an agent eval.** Original code:
40 failures / 44 cases, with four passing literal-edit controls (27.07 seconds).
Fixed code: 130 / 130 focused switch cases pass, including all 44 new cases
(70.23 seconds). Full v3: **3,932 passed** (304.90 seconds, four workers);
eval-record tests: **28 passed**. Ruff check/format, pyrefly and KB check pass.
Verdict: deterministic scenarios adopted; coordinator gate/replay remain.
The metric includes reload/sealed-image
equality, correct card values, shown-card receipt binding, placement preservation
and no reservation of retained created identities. No model-performance claim.
WHAT ELSE: coordinator gate/replay must preserve all reported leaf values and
absences; ogy-3qnkq still owes correct incoming-ancestor deletion attribution.
Record: ogy-xnsw0.
