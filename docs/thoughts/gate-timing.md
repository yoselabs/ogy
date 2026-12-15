# Gate timing lane

Run `just gate-times` after the gate, or pass `--summary <path>` for another run.
Run `just check-private-tmp` to run the whole gate with a fresh private `TMPDIR`,
attribute its leftovers, and remove the directory even when either check fails.
Leftovers depend on which steps ran: receipts skip steps for an unchanged tree.
Known leftovers are empty regular `uv-<16 lowercase hex>.lock` files from every
`uv run` step; `gate-runner-python` from `root:test` (a real directory containing
only the regular `<worktree>-last-test.log` file, empty after a clean compact run, since the runner then discards its log); and `node-compile-cache` from
`ui:ui::build-check` (a real directory tree containing only regular files and
directories). Symlinks and any other shapes fail as left by an unknown step.
The isolated build-check run establishes the Node cache attribution only.
Earlier per-step runs measured no leftovers for UI lint, spell, types, deps and
arch; UI dep-audit and UI test left only the uv lock. A full fresh run's leftover
set is whatever its non-skipped steps leave; receipts skip steps. No full-run
leftover set was established by these measurements. The checker defaults to the
cwd worktree name; `--worktree NAME` selects another name. It refuses a symlink
inspection root and prints names escaped so each entry occupies one line.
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

## One gate at a time on the box (ogy-gate-queue)

The machine-wide queue already exists in gate-runner and is not built twice here: `gate_runner steps` takes a gate slot, an
`any_lease` flock under `~/.cache/gate-leases` that every worktree of the account shares; a waiting gate prints who holds it
(the agent session, else repo and branch) and since when; the kernel frees the slot of a killed holder at once; the test step takes a
second slot of one, so two pytest runs never overlap; and the worker pool is sized to the work and the free RAM, capped at 8
(`gate_runner/plan.py DEFAULT_CAP`), below cores minus 2 on a 14-core box. What overloaded the box was the default of 5 gates at
once (`UNSCANNED_SLOTS`), whose lint, typecheck, arch and size steps ran together, plus bare `uv run pytest` runs outside any slot.

The repo's one change is `export GATE_SLOTS := env("GATE_SLOTS", "1")` in the justfile: gates queue one by one across all worktrees;
`GATE_SLOTS=2 just check` overrides it for one run. Not measured: a single gate alone before and after, because the box was loaded by
other lanes and a gate alone cannot be isolated from them; the number to record is the step line `gate-times` prints on a quiet box.
The pre-push hook runs gate-runner through `just --command` so the same export reaches the `secrets` and `lint-changed` steps it runs itself when it skips the rest. The default is 5 slots (2 where `mdatp` is on PATH); `GATE_LEASE_ROOT` and `XDG_CACHE_HOME` move the lease folder; the runner proceeds unqueued on an unusable folder or a stale holder; the notice gives the holder and elapsed minutes. The lease covers `gate-runner steps` only, not `gate-start`, `beads-lint`, `check-extra` or `check-all`'s coverage. The worker cap is 8 (the smaller of cores, RAM, work and 8), not cores minus 2: it holds on 14 cores, and a portable cap belongs in gate-runner's sizing, not here. Bare `pytest` outside `just check` and `just test` still takes no slot.
