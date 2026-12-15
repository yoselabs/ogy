### ogy-hn7vi Parent publication protection validated (2026-12-15)

Question: can an entries-layout publication conceal an unmarked direct parent
or its retained undo? Primary metric: parent reachability regression failures;
adoption requires zero, both dispatcher repros killed by parent-check deletion,
no child mutation or journal on refusal, legitimate layouts passing, and the
requested explicit checks and concurrent publication runs passing.
Engineering regression, untested as an agent eval. This supplements the
parent-publication draft record after coordinator conflict resolution.
Initial executable controls found discovery alone misclassified sibling batch
YAML. The guard now reuses both working_paths and read_entry from the reader.
There is one layout calculation, regular-marker predicate and parent guard.

Deleting only the parent check makes both live-parent and parent-before-envelope
dispatcher assertions fail, put exit 0 versus required 3. Restoring it passes
15/15 layout cases. The crash case captures disk and undo immediately before
envelope install, refuses child publication without changing either, and then
successfully reads/checks and recovers the parent. All legitimate probes pass:
fresh entries root, populated marked entries root, unrelated project YAML and
other files, nested parent with a sibling base two levels up, docs/kb-shaped
hierarchy, and the real v3 pet-shop fixture.

Lint, typecheck, eight architecture contracts, ogy check and landing check pass.
Two simultaneous private-TMPDIR publication selections with four workers pass
223 tests each in 47.53 and 47.72 seconds. The broad v3/MCP/publication/layout/
contracts/eval-merge selection passes 4,739 tests with four workers in 421.50
seconds, completed 2026-12-16. After this supplemental record pair was added,
the eval-merge selection passes 131 cases.
Shelf's read-only origin/main blob comparison confirms publication tests are
unchanged at 792 lines. Separate layout tests are 218 lines, listed in the
retirement document; source files and functions remain within caps.
Verdict: requested preventive checks and broad validation pass. Full gate
and integration belong to the coordinator; no workspace Git mutation or
just check ran. Eval: evals/v3-publication-layout/README.md.
WHAT ELSE: ogy-sqlcp now also records the child-envelope/stranded-parent-journal
variant for inspection/reconciliation; recovery implementation is unchanged.
Record: ogy-hn7vi.
