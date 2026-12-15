# V3 lock reclamation (ogy-jaewa)

Engineering regression, **untested as an agent eval**. No capture-flow or model
comparison is claimed; the repeated/blinded agent protocol does not apply.

Historical protocol note: the gate and reader slots this eval mentions were removed by ogy-bcmm7; the
current contract is `evals/v3-shared-flock/README.md`. Observations stay as measured then.

Question: can production metadata be reclaimed while current contenders still
run, without admitting a holder on an unlinked inode? Primary metric: zero
admissions on orphaned inodes in the controlled open-before-unlink scenario.
Adopt only if the identity mutation and held-skip mutation fail their scenarios,
all existing reader/writer/registration exclusion tests pass, held files survive,
old unheld files disappear, and the documented command works through the CLI.

The scenario freezes a spawned contender immediately after `os.open` returns but
before the pinned dependency flocks. The parent prunes the old file and either
holds a replacement or leaves the pathname missing. Resuming the contender must
report busy against the replacement, or retry and acquire the current pathname.
No protected work may begin on the orphan. Pipes and events provide bounded
handshakes; every child is joined or killed in cleanup. All paths are private
temporary OGY_V3_LOCK_HOME namespaces, never the real account cache.

The production helper passes a fresh 256-bit nonce in public ProcessLock metadata,
then uses public `holder(path)` to compare pid and nonce before admitting work.
Missing or mismatched identity closes the handle and retries at most eight times.
Every writer, registration acquisition and pruner uses it (the gate and reader slots of PR #156 were
removed by ogy-bcmm7; shared readers verify identity by fstat, see evals/v3-shared-flock/README.md).
A verified holder cannot be unlinked by another conforming pruner: that pruner
cannot acquire its kernel lock. A pre-opened descriptor can flock the removed inode
after release, but its metadata writes go only to that inode; the pathname check
fails before admission. Its retry either acquires the current file or sees busy.
This argument applies equally to another pruner paused before flock.

Normal release retains files: unlinking a hot writer lock file per command would churn it. Explicit prune streams the directory, samples file mtime
against a one-day default cutoff, takes a verified nonblocking lock, compares the
candidate's device/inode with the current pathname, and unlinks under ownership.
Age is sampled before acquisition (which rewrites mtime), so it is policy rather
than a proof of quiescence. Dry runs probe without acquisition, writes or unlinking, preserving holder bytes and
file timestamps (the probe takes an exclusive lock for an instant; see evals/v3-shared-flock/README.md).
They also leave a missing namespace absent.
Unexpected filesystem errors fail the command; held/changing identities are busy.
Only recognized regular lock files qualify; undo, unknown files and symlinks stay.

Operation: stop all older ogy binaries before first use, then run
`just ogy3 locks prune --dry-run` followed by `just ogy3 locks prune` (or choose
`--older-than 0` to include freshly used files). New binaries may acquire
concurrently; old binaries do not verify identity and cannot participate safely.
The CLI reports counts, rejects invalid ages and snapshot flags, and does not load
a base. Maintenance is CLI-only; both MCP transports retain their frozen six verbs. Reclaiming the real account namespace remains the coordinator's
operation and was not exercised here.

Test surfaces: `tests/test_v3_lock_home.py`, `tests/test_v3_storage_lock.py`,
`tests/test_mcp_v3.py`, input-path classification and frozen help goldens.
The ledger and metrics files under `evals/records/` record results and mutations.
The Astra round-one correction records supersede the original dry-run behavior
and contract-validation claims while preserving the original observations.
No new test file, dependency or shelf pin; v1 and KB entries are unchanged.
WHAT ELSE: ogy-sjk4v promotes the protocol into shelf process-lock and removes
the local handshake after adoption. Coordinator review, full gate and first
production cleanup remain outside this worker's authority.
