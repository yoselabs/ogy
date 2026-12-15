### ogy-2tydi One load, one entry image, one answer pairing (2026-12-15)

Question: can the locked answer path drop three duplicated steps with no
behaviour change? Primary metric: v3 and contract tests green, unchanged.
Adoption rule: the same tests pass before and after; no test edited.

Scenario: [1] D-A6 (ogy-2tydi): answer_batch loaded the working copy a second time
under the lock, right after the receipt check had loaded it; `reviewed_under_lock`
now yields the validated snapshot with the receipt, and `locked_review` (the
receipt-only form the tests use) wraps it. Save-time revalidation in the writer is
untouched. [2] D-A28 (ogy-7i77c): `fingerprints.entry_image` is the one "content
reference of an entry, or none" used by the answer event builder and five
protection checks; the event builder no longer hashes the same record twice.
[3] D-A29 (ogy-2fclv): `assignments.surviving_answers` is the one strict pairing of
effective answers with surviving prescriptions, used by four consumers.

Arms: original versus shared helpers. No cli, transitions, history or
storage_lock file touched.

Results: 4324 v3 and contract tests pass unchanged; Ruff and Pyrefly clean.

Verdict: adopt. Deterministic refactor, not a model-quality measurement.
Record: ogy-2tydi.
