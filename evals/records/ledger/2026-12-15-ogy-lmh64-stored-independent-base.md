### ogy-lmh64 Switches project one stored independent base and surviving prescriptions (2026-12-15)

Deterministic regression only; **untested as an agent eval**. Question: can a stored independent base preserve every
independent edit when an answer switches or withdraws, without inferred history reconstruction? Primary engineering
metric: the ten formerly strict-xfail reproductions passing normally. Adoption rule: all ten pass, the complete v3
suite passes, and the requested Ruff and strict Pyrefly gates pass.

Events now carry inline `base` content and target-specific `follows` links. The first effective prescription captures
the independent before-image; later answers restate it, while authored put/remove/convert diffs carry changes onto it.
Non-noop puts on based targets retain events. Switches project the base and remaining effective prescriptions through
the existing option machinery. Chain forks, missing bases on legacy answered targets, and forged base changes refuse.
The retained-image fold, predecessor-chain reconstruction, timelines and recorded-instant guard are deleted.

Before: 36 oracle/order passes and ten expected failures. After: 92 passes across the oracle, order and new base-chain
files, comprising 46 oracle/order cases and 46 base-chain cases in both layouts. All ten former failures pass normally.
The base-chain tests include no-op puts, protected leaves, fork rejection, unrelated contradictory instants, legacy
refusal, null/empty/partial bases, typed values, unresolved fields, pending omission, forged bases, rollback and hard
publication interruptions using the existing process helper. Compatible survivors now appear in the reviewed result.

Fixture builders use the base hook; independent fixture edits use the inspected writer. The inline review golden was
regenerated with ogy's event/display builders. Authority assertions count answer events separately from retained puts.
Full v3 suite: 4,316 passed in 241.93 seconds with six workers. Ruff check/format and strict Pyrefly passed.

No agent-effectiveness claim. No Git mutations, beads changes, new storage files, prescription retirement or migration verb.
Record: ogy-lmh64.
