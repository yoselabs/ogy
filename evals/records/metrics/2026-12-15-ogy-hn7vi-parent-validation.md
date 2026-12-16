### ogy-hn7vi Parent publication red-green observations (2026-12-15)

Primary metric: parent reachability regression failures, adoption at zero.
This supplements the blocked parent-publication observation after coordinator
conflict resolution. Parent-check deletion yields 2/2 repro failures: the child
put returns 0 where the live and retained-undo dispatcher tests require 3.
Restored treatment: 15/15 layout cases pass, preserving parent files and undo
and allowing recovery. Initial executable control run was 12 passed/3 failed
because every sibling YAML was classified as a document; reusing the reader's
read_entry recognizer fixes this without a second recognition rule.
Two simultaneous publication selections: 223/223 and 223/223 pass in 47.53 and
47.72 seconds with four workers and independent private TMPDIRs. Every pytest
invocation uses a private TMPDIR. Lint, typecheck, eight architecture contracts,
ogy check and landing check pass. Broad selection: 4,739/4,739 pass in 421.50
seconds with four workers, completed 2026-12-16. The eval-merge selection after
adding this supplemental record pair passes 131 cases. Engineering regression
only, untested as an agent eval. Verdict: requested checks support adoption;
full gate and integration remain with the coordinator.
Record: ogy-hn7vi.
