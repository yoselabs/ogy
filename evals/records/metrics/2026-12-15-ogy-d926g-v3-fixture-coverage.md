### ogy-d926g V3 fixture coverage (2026-12-15)

Question: does the v3 fixture guard detect ontology growth and exemption drift before
the v1 guard is retired? Primary metric: planted violations detected / violations tried.
Adopt only with complete declared-item accounting and every planted violation detected.

Deterministic result: 6/6 detected (root field, nested link, kind, removed exemption,
stale exemption, nonexistent exemption). Uncaught scratch probes for a new parameter
field and a removed Source.revision exemption both exited 1 with the missing name.
The passing regression cases repeat those mutations in process with automatic cleanup.

Round-1 review: 3/3 further scratch mutations detected (9/9 cumulatively):
whitespace accepted (three scalar/list/map failures), empty list accepted (one
failure), and all base.yml files skipped (two flat/entries-layout failures).
All scratch files were restored byte-for-byte. These extend the original six
probes above; the expanded requested suite passes 174 tests.

Fixture coverage: 7/7 kinds, 22/22 shapes, 116/119 fields concretely exercised; 3/119
fields explicitly exempted with reasons. Before the new seven-entry put-written base,
91/119 fields were exercised; the increment is 25 concrete fields, with no existing
fixture edits. Common fields are accounted for separately on each kind, and nested
fields once per declared shape. Empty and unresolved values do not count.

Verdict: adopt. This is schema presence coverage, not proof that each field's semantics
or every variant is tested. No statistical inference, model comparison or scorer
agreement is claimed. The full repository gate was not run by instruction.
Record: ogy-d926g.
