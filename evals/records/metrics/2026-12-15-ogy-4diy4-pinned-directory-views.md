### ogy-4diy4 Pinned directory views (2026-12-15)

Question: does the pinned adapter give actionable directory guidance while
preserving unpinned CLI behavior? Primary metric: actionable refusal rate for
address-supplied pinned directory views. Adoption requires 6/6 actionable
refusals, 6/6 unchanged unpinned cases and successful corrected directory calls.

The deterministic matrix covers context, readback and diff against HEAD, each
with address alone or address plus directory, on real temporary repositories.
Original adapter: 0/6 pinned refusals contain the required correction. Treatment:
6/6 contain "pass directory" and the view name. Unpinned behavior remains 6/6:
lone address produces the same output as directory, while two positionals retain
the original CLI rejection. Corrected directory calls succeed in all 12 cases.

Sensitivity: disabling the pinned error translation yields six failures and six
passes. Restoring the adapter byte-for-byte restores all 12 passes. The requested
targeted suite, frozen tool contract, Ruff check/format, Pyrefly (zero errors)
and lint-imports (eight contracts) pass. No ontology or agent-performance claim;
no stochastic runs or scorers are involved. Full just check is reserved for the
coordinator by instruction, so full-gate acceptance remains unverified here.
Verdict: adopt the CLI-owned rejection translation without duplicating view rules.
Record: ogy-4diy4.
