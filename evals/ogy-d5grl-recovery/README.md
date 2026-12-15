# Mutable publication recovery (ogy-d5grl)

Question: after an interrupted publication, do independent readable values survive
without making later reads or puts permanently refuse?

Primary metric: independent-value preservation and reporting across both layouts,
live rollback, CLI read recovery and MCP read recovery. Adoption requires all
specified scenarios and all seven seeded mutations to pass their expected outcomes.
This is a deterministic engineering regression, not a model comparison: there are
no model arms, blind scorers or repeated agent-performance measurements.

The frozen Stage 1 regression is recorded in
`../records/ledger/2026-12-15-ogy-d5grl-recovery-failing-first.md`: independent
merge preservation 0/2; third-value preservation 0/2; before/after cases 4/4.
Stage 2 changes the former permanent-conflict refusal expectation: readable third
values are kept, reported and retired immediately. Persistent comparison-read
failure now preserves the unreadable path and journal, then self-heals on the next
read after the failure clears. This supersedes the immediate exact-restoration
guarantee recorded in `../ledger.md` for the persistent-read-failure cases.

Scenarios are in `tests/test_v3_publication.py` and
`tests/test_v3_publication_journal.py`; process interruption support lives in
`tests/publication_process.py`. They cover merge after durable undo, before/after/
third values, independent creation, recreation, deletion and empty content,
unchanged-file inode/time/mode preservation, changed envelopes, strict decoding,
old-reader rejection, partial recovery retirement, repeated recovery, mode at the
swap, and history-only publication with a merged event referencing retained content.
Existing publication and second-recovery interruption sweeps remain in place.

The journal stores exact before-bytes and mode and a full 64-character after-image
digest. This is a byte rule, not proof of authorship: an independent writer that
installs identical after-bytes is indistinguishable from the interrupted writer
and may be rolled back; identical independent creations/removals have the same
limit. `ogy-31086` tracks mutable ownership witnesses. Non-cooperating external
writers must finish before recovery; comparison does not exclude concurrent
filesystem replacement. These tests cover process death, not sudden power loss
between temporary-file mode application and directory synchronization.

Upgrade boundary: old journals are refused before mutation with the journal path
and “written by an older ogy”; the new sequence envelope makes the frozen old
mapping guard refuse too. No older binary may share a base with pending undo.
v3 has no production long-lived users yet. `ogy-sqlcp` tracks inspected owner
reconciliation of unresolved or old-format journals; no maintenance command or
ownership witnesses are built here.

Validation results and mutation outcomes are recorded in the companion Stage 2
ledger and metrics files under `../records/`. `just check` is deliberately not run
under the coordinator's Stage 2 restriction; its full gate remains the coordinator's.

Implementation files:

| Concern | Files |
|---|---|
| Publication and recovery | `src/ogy/v3/publication.py`, `publication_journal.py`, `publication_recovery.py` |
| Notice transport | `src/ogy/v3/snapshot.py`, `cli.py` |
| Scenarios and injection helpers | `tests/test_v3_publication.py`, `test_v3_publication_journal.py`, `test_v3_writer.py`, `test_v3_storage_lock.py`, `publication_process.py` |
| Design and inventory | `docs/thoughts/rethink/design-v3.md`, `docs/thoughts/roadmap.md`, `docs/thoughts/v1-retirement.md` |
| Evaluation | This README and `evals/records/{ledger,metrics}/2026-12-15-ogy-d5grl-conditional-recovery.md` |

The new journal module sits below publication/recovery in the existing acyclic v3
module graph; all eight import contracts pass. `snapshot.py` remains 397 lines:
the notice field replaces a redundant path-selection comment, with no code moved.
Every touched source/test/helper stays within 400/80/800 caps.

Results:

| Check | Result |
|---|---|
| Requested broad pytest selection | 4593 passed, 325.72 seconds |
| Final readable-invalid-live guard and affected base-chain/mutation/journal cases | 169 passed, 7.88 seconds |
| Two simultaneous publication suites with separate private TMPDIR roots | 100 passed each, 42.61 / 42.68 seconds |
| Required seeded mutations | 7/7 detected and restored, repeated on final source |
| Final post-mutation regression and eval-record checks | 102 passed, 150 deselected |
| just lint / typecheck / arch / ogy check | Pass; 8 architecture contracts kept |

The broad run's collection preceded the final readable-invalid-live guard. The
169-test follow-up covers that final change: readable invalid independent content
cannot satisfy a history reference, so needed content survives, the journal retires,
and ordinary validation reports the invalid entry. No source changes followed it
except formatting. The initial broad run's six failures and their live-reference
cleanup correction are retained in the Stage 2 ledger, rather than hidden.

No binding decision was changed. The old-reader boundary uses the explicitly
permitted strict-shape test. Mutable witnesses and a reconciliation command remain
unbuilt in the two requested follow-up beads. The main bead remains in progress for
the coordinator's full gate and integration.

KB handoff: no answers recorded in this session; ogy check is clean, 32 decisions
wait on the owner, and ogy dropped lists 126 existing disclosures: 26 plain-word
removals, 68 noted answers, 29 delegated answers and 3 statements clearing proofs.
