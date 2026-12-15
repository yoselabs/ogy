### ogy-5188b Overlapping registration and publication (2026-12-15)

**Untested as an agent eval**; deterministic storage regression. Question: can a
containing base acknowledge `parameter/base=417` while nested publication or
recovery still owns a validated destination? Primary engineering metric:
acknowledged entries lost after the competing operation finishes. Adopt only with
zero losses, deterministic exclusion or ordering in both layouts, preserved
same-base busy results and concurrent established unrelated bases.

`storage_lock.acquire` composes the existing nonblocking base lock with one account
registration lock for unmarked bases or retained undo, then rechecks the working
root under both. Both remain owned through publication and rollback. Registration
holders already own their base and acquire no further base lock, so waiting cannot
cycle. Retained undo reserves registration even after first publication installed
the marker: recovery may remove it. Holder records remain informational.

Red: the original publication scenario admitted the containing save while paused.
Removing registration from the final implementation fails all eight publication,
rollback, recovery and reverse-order cases across `entries` and `facts`. Removing
the retained-undo reservation fails the marked interrupted-first-save control.
Green: all eight orderings preserve the acknowledged 417; 54 lock scenarios pass
at four workers, including independent spawned sessions, queued unrelated first
saves, missing/unrelated/same-scope holder records, physical aliases, boundary
rechecking, partial-acquisition cleanup and established unrelated-base concurrency.

All 11 semantic mutations are detected: physical-root normalization, registration
omission, unconditional registration, omitted undo reservation, wrong marker
envelope, split registration identity, reentrant registration, omitted queueing,
omitted base lock, omitted boundary recheck and premature release.
Validation: `just lint`, `just typecheck`, `just arch` and `just ogy check` pass;
`uv run pytest tests/test_v3*.py tests/test_mcp_v3.py tests/test_v1_deletion_waves.py -n 4`
passes **3898 tests in 334.01 seconds**. No performance comparison or agent-performance
claim. Existing test files were extended; snapshot opening, v1 and KB entries are
unchanged. WHAT ELSE: marked first-save recovery and stale holder records are
covered; coordinator `just check` and independent review remain. No Git operations.
Record: ogy-5188b.
