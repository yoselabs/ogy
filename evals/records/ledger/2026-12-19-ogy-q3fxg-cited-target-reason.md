### ogy-q3fxg Cited target's `because` no longer reopens the citing answer (2026-12-19)

**Untested as an agent eval**; deterministic review change. After PR 276, 21 of the 22 reopened cards read "<address> changed since <answer>": the stored receipt fingerprint of a cited target covers its whole record, so a `because` link added to the target (commits ec253f94, 3b0fbee9) changed the hash. A reason is not the thing cited.

Change. `review_history.dependency_changes` calls `reason_only_change` when the fingerprints differ: for a cited whole entry (decisions included, cited by their effective view) it resolves the stored image from history (not the hash), puts the stored `because` into the current content and compares fingerprints with the receipt. Any other difference (`says`, `src`, fields) still reopens. If the stored image cannot be resolved, the card reopens as before.

Tests: tests/test_v3_question_meaning.py (target gains `because`: closed; target `says` changes: reopens).
Record: ogy-q3fxg.
