### ogy-d5grl Independent recovery value retention baseline (2026-12-15)

Deterministic engineering observation, not a capture-model or agent-performance measurement.
The owner-defined acceptance rule requires independent values to survive in both layouts and
third values to survive with their path reported by both live rollback and recovery.

Independent value retention: 0/2 (entries and facts both restore Original over Independent).
Third-value acceptance cases: 0/2 (live rollback overwrites 9 with 5; read recovery succeeds
silently and overwrites 9 with 5 instead of refusing with the preserved path named).
Before/after-image baseline cases: 4/4 pass, including retained 0640 permissions, untouched
before-image inode/mtime and repeated reads. Existing exhaustive publication and recovery
boundary scenarios: 4/4 pass, including process interruption during recovery itself.

Evidence: tests/test_v3_publication.py, targeted pytest runs recorded in the companion ledger.
Verdict: regression reproduced; no fix evaluated. No source edits, mutation run, statistical
claim or full gate result. Stage 2 must reach 2/2 independent retention and 2/2 third-value
acceptance while retaining the passing boundary and before/after-image scenarios.

Record: ogy-d5grl.
