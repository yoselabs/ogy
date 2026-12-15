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
Review follow-up adds two independent-session data-loss cases. Based targets now compare live content with the stored
base plus all current effective prescriptions before a projecting answer, switch or withdrawal. Identity and area
placement are excluded. A mismatch names the target and refuses without writing. Incoming non-pending answer chain
roots compare recorded before-images against locked entries before the no-change shortcut, including roots superseded
within the import. Same-batch creation still succeeds when the locked target was absent.

`tests/test_v3_base_sync.py`: six cases across entries and facts. Both refusals preserve all files and the independent
age fact or avoid field; same-batch creation succeeds. Before the fixes: four failures and two passes. After: six passes.
The requested base-sync/base-chain/switch/import/answer-creation run: 373 passed in 131.35 seconds with six workers.
The full suite exposed fixtures that imported onto after-images or prepared conflicting answers without materializing
the first. Import fixtures now start from before-images and supply referenced after-image content; the deliberately
conflicting assignment fixture uses the existing synthetic-history helper. Their focused run: 120 passed in 5.64 seconds.
Default pytest temporary-directory cleanup collided between runs; final validation uses a unique `--basetemp` directory.
Final full v3 suite: 4,478 passed in 210.88 seconds with six workers and an isolated temporary directory.
Ruff check/format, strict Pyrefly and all eight import contracts pass. No agent-effectiveness claim.
Record: ogy-lmh64.
