# Gate timing lane

Run `just gate-times` after the gate, or pass `--summary <path>` for another run.
Run `just check-private-tmp` to run the whole gate with a fresh private `TMPDIR`,
attribute its leftovers, and remove the directory even when either check fails.
Only empty regular `uv-*.lock` files are known leftovers, left by every `uv run`
step; any other entry fails the check as left by an unknown step.
The helper reads the test log's `ogy-test-time` lines and adds all pytest stages.
It reports step time minus pytest wall time as slot wait, clamped at zero;
process startup and other runner overhead are included in that remainder.

compare CPU time, not wall time: wall mixes slot wait with tests

Pytest reports controller CPU plus reaped child CPU, including xdist workers.
The session clock starts after pytest configuration and ends after worker shutdown.
Use the shell's `time` user value for comparisons that also include startup.
The gate runner itself is external; `just gate-times` supplies the separate view
without changing its summary format. A fabricated 620-second step with 169 seconds
of tests proves the helper reports 451 seconds waiting. A live queued gate run
remains for the owner session.

The gate currently declares no `[tool.blueprint.test]` override: its runner sizes
the worker pool automatically and uses xdist's default `load` scheduler.
No existing test used `xdist_group` before this lane. Explicit `--dist=loadgroup`
needs `tests.xdist_groups` with pytest 9.2 / xdist 3.8: pytest reads `_id`, while
xdist writes `_nodeid`. The regression records a marked pair's worker IDs and
checks equality after both workers exit. Remove the bridge after an xdist
upgrade makes that regression pass without it. This note is repo-owned;
`docs/agents/testing.md` remains blueprint-rendered.
