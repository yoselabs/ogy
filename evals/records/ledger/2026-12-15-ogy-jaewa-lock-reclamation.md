### ogy-jaewa Safe lock metadata reclamation (2026-12-15)

**Untested as an agent eval**; deterministic engineering regression described in
[the eval README](../../v3-lock-reclamation/README.md). Question: can old production
lock metadata be pruned alongside conforming contenders without split exclusion?
Primary metric: zero protected-work admissions on orphaned inodes. Adoption rule:
the race and held-skip mutants must fail, held metadata must survive, old unheld
metadata must disappear, and existing reader/writer/registration exclusions stay green.

One helper now supplies a fresh random nonce to the public ProcessLock API and
verifies pid plus nonce through public holder(path) after acquisition. Missing or
different identity releases and retries, bounded at eight attempts, then BusyError.
Every writer, gate, slot, registration and prune acquisition uses it. A verified
holder cannot be taken by a conforming pruner. An old pre-opened contender may
flock the orphan after unlink, but fails the pathname identity check before work.

Prune streams recognized regular files, samples mtime against a default one-day
cutoff, acquires nonblocking, skips busy/replaced candidates, and unlinks under
verified ownership. Undo and unknown files stay. Normal release retains files:
unlinking up to 32 reader slots plus writer/gate per operation would churn hot
metadata. The initial dry-run acquired without unlinking and refreshed eligible
files' mtime; the Astra correction record supersedes that behavior with read-only
probing. Age is a policy sample, not a safety proof. Stop all older binaries
before first prune; the protocol cannot protect contenders lacking the handshake.

Operation: `just ogy3 locks prune [--older-than SECONDS] [--dry-run]`, with counts,
help, strict usage checks and frozen help/output goldens. Maintenance is CLI-only;
both MCP transports retain their six knowledge-base tools (see the correction record).
No dependency or pin change, v1 edit, KB write, new test file, Git operation or
just check. Every experiment and test uses a private lock namespace. The real
account cache was never listed, inspected or mutated.

Red: eight initial scenarios fail before the new API exists. Green: the requested
v3/MCP/deletion-wave selection passes **4166 tests in 172.63 seconds** with four
workers. Initial boundary and adapter coverage also passes in the supplemental
selection. Two simultaneous `tests/test_v3_storage_lock.py -n 4 -q` runs each pass
**66 tests**, in 6.06 and 6.04 seconds. Lint (after formatting), typecheck,
architecture and ogy check pass. Source and test files remain below 400/800 physical
lines, respectively, and functions below 80 lines.

Mutations: dropping nonce verification fails both open-before-unlink variants,
including the observed split-exclusion case (child says held while replacement
holder still owns the path). Removing held-skip protection by unlinking after a
busy refusal fails all four writer/gate/slot/registration cases. Both guards were
restored; the final lock/home/MCP suite passes **126 tests in 7.62 seconds**
afterward. Eval record checks pass **58 tests**. Verdict: adopt the explicit
prune protocol; no throughput or agent-performance result is claimed.

WHAT ELSE: ogy-sjk4v tracks promotion into shelf process-lock and removal of the
local handshake. Added to the roadmap. Independent review, coordinator full gate,
and stopping older binaries before the first real-account prune remain with the
coordinator. The bead remains in progress for that handoff.
Record: ogy-jaewa.
