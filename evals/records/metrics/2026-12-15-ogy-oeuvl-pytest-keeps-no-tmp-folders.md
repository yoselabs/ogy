### ogy-oeuvl Files left in /tmp by a gate run (2026-12-15)

**Untested as an agent eval**. Metric: entries a whole gate leaves in its temporary directory. Before: pytest's default kept three numbered basetemp folders per user (295k files at the peak across lanes; 3,190 entries from one 2-file run). After: a whole gate under `just check-private-tmp` left only `uv`'s zero-byte per-project lock and the gate-runner's own `gate-runner-python` entry; no pytest folder. No whole-gate baseline was run on the old setting, so the before figure rests on the small run and the peak count in the bead. No agent-performance metric measured. See [ledger](../ledger/).
Record: ogy-oeuvl.
