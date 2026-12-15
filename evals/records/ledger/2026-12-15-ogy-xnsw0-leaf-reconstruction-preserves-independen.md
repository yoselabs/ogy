### ogy-xnsw0 Leaf reconstruction preserves independent absence (2026-12-15)

Deterministic regression only; **untested as an agent eval**. Question: do
independent leaf edits and deletions survive answer switches through older
absent after-images and ancestor deletions? Primary engineering metric:
incorrect reviewed or published leaf values. Adoption requires zero across both
layouts and answer surfaces, the full v3 suite, coordinator replay and a green
coordinator-owned bare gate. No model comparison or capture-quality claim.

The final 44-case regression suite against the original implementation produced
**40 failures, 4 passing controls** (27.07 seconds); the fixed implementation
passed **130 switch cases** (44 new, 86 existing; 70.23 seconds). Cases cover
scalar absence, nested chose/why deletion, partial mappings after ancestor
deletion, independently retained answer-created entries, owning and separate
target decisions, batch answers and CLI answers in entries/facts layouts.
Each new case compares the card, reload and sealed after-image; the receipt
also binds the shown card. Created entries retain placement and identity.

Because `fix-the-class` requires one reconstruction, `independent_edits` now
walks the before/after/live key union and protects independent leaves throughout
the existing predecessor chain. Mapping presence follows the same rule when no
leaf survives, preserving the existing empty-mapping scenarios. Deleted the
equal-subtree shortcut and recorded/live-only traversal; no functions deleted,
no new Snapshot fields, module state or reconstruction. Production changes are
confined to transitions.py (217 -> 223 lines; largest function 42 lines).
The new test file has 158 lines; largest function 32 lines. Existing tests and
goldens are unchanged. This v3-only file needs no v1-retirement row.

Ruff check/format and pyrefly pass. Full v3: **3,932 passed** (304.90 seconds,
four workers); eval-record tests: **28 passed**. KB check: ok; 25 questions
waiting and 126 historical dropped items. Recorded today: zero answers,
zero with a note; no new delegated answers.
WHAT ELSE: coordinator runs the bare gate and independent replay; acceptance is
zero lost or resurrected leaves with card/seal/reload agreement in both layouts
and surfaces. Card attribution remains ogy-3qnkq: an incoming ancestor deletion
must label its independently added descendant removals as replaced, not reverted.
It needs a separate incoming-prescription attribution change, so it is not folded
into this reconstruction repair. No worktree Git operations or bead status updates.
Record: ogy-xnsw0.
