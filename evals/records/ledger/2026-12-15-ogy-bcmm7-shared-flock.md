### ogy-bcmm7 Shared flock excludes old writers (2026-12-15)

**Untested as an agent eval**; deterministic engineering regression described in
[the eval README](../../v3-shared-flock/README.md). Question: can readers overlap
while excluding pre-upgrade writers? Primary metric: reader/old-writer protected
work overlaps. Adoption requires zero, concurrent readers, no fixed reader cap,
and unchanged registration, recovery and public busy behavior.

Red: the spawned old-protocol writer enters during a slot-based read; both layout
variants reject read 33. Green: shared nonblocking flock on the original writer
inode excludes the old writer in either order, admits 65 nested readers, excludes
nested writes, and releases on SIGKILL. Gates, reader slots, writer probes, their
constants, obsolete admission/priority tests and active design prose are removed.
The new fd/path identity check integrates with the already-present #163 nonce
handshake; its older-binary pruning caveat remains intact. Registration and the
boundary recheck remain. A read discovering undo releases SH and attempts EX
before reserving registration. Empty/stale holder records do not affect exclusion
or public busy text. Readers never write holder records; writers write after EX.

Both required mutants fail: removing shared flock admits the old writer (one
failure); substituting EX blocks concurrent readers (two layout failures). Both
are restored. The final lock/home suite passes 113 tests in 3.34 seconds. Two
simultaneous storage-lock runs each pass 65 tests (4.76/4.67 seconds). Lint,
typecheck, architecture and ogy check pass. The requested v3/MCP/contracts/
deletion-wave selection passes 4,280 tests in 305.55 seconds with four workers;
eval-record format checks pass 81 tests. Files stay below 400/800 lines and
functions below 80. No new test file, dependency, pin, KB edit or Git operation;
no just check and no access to the real account lock cache.

Additional finding: shelf probe takes SH and misses shared holders. Dry-run now
uses a read-only nonblocking EX probe in the single local flock helper, preserving
holder bytes and timestamps and creating no files. Actual prune already safely
refuses shared readers. The first unisolated pytest run lost its temporary root
to ogy-ujz27; subsequent runs use independent PYTEST_DEBUG_TEMPROOT directories.

Verdict: adopt shared flock for established reads. Writer starvation is not a
concern for short CLI reads. WHAT ELSE: ogy-sjk4v now records promotion of shared
acquisition, fd identity and exclusive conflict probing. Coordinator owns review,
the full gate and Git. The implementation bead remains in progress for handoff.
Record: ogy-bcmm7.
