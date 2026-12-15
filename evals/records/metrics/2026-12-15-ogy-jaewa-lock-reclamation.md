### ogy-jaewa Orphan-holder admission prevention (2026-12-15)

Engineering safety observation, **untested as an agent eval**. Question: does
identity verification prevent admission after an old descriptor outlives unlink?
Primary metric: admitted orphan holders in the controlled race; adoption requires
zero, while a verification-removal mutant must admit an orphan and fail.

With verification, both cases pass: a missing path is recreated through retry;
a replacement held by the parent causes busy before child admission. Removing
verification fails 2/2 variants, with an orphan admitted alongside the replacement
holder in the held-replacement case. Restoring verification restores exclusion.
Removing the held-file skip fails 4/4 writer, gate, slot and registration cases.
Counts are deterministic scenario outcomes, not a statistical estimate of races
in production. No sleeps provide synchronization; children are bounded and cleaned.

Existing exclusion coverage remains green in the full requested selection:
4166 passes, four workers, 172.63 seconds. Two independent simultaneous storage-lock
runs each pass 66 scenarios (6.06/6.04 seconds). Supplemental coverage checks fresh
nonces on all lock types, replaced candidates, invalid age, dry-run, SIGKILL,
command help/strict flags and input-path classification. Maintenance is now CLI-only;
the Astra correction record supersedes the initial adapter coverage.
After restoring both mutations, all 126 lock/home/MCP scenarios pass in 7.62
seconds; the final 58 eval-record format checks also pass.

Verdict: adopt explicit age-filtered prune, retain normal-release files to avoid
hot-file churn. Bounds: all contenders must use the new helper; stop old binaries
first. Age is sampled before real acquisition rewrites mtime. Initial dry-run
mtime mutation is superseded by read-only probing in the Astra correction record.
Only private temporary namespaces were exercised. Large-directory throughput and
the first real-account cleanup are unmeasured; no model/capture metric changed.
Protocol and commands: [eval README](../../v3-lock-reclamation/README.md).
Follow-up: ogy-sjk4v, shelf promotion. Coordinator owns full gate and production use.
Record: ogy-jaewa.
