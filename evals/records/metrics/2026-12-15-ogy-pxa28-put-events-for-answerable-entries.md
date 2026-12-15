### ogy-pxa28 Put events preserve independent edits before the first answer (2026-12-15)

Deterministic regression only; **agent eval untested**. Question: does early independent-edit evidence prevent the
reported silent loss without inventing bases for legacy approved content? Primary engineering metric: identical-edit
merge refusals preserving files and naming the target. Adoption rule: 4/4 fact/avoid merge cases, all new evidence cases
and the full v3 suite green, with Ruff, strict Pyrefly and all import contracts green.

Before implementation: the initial evidence run produced 8 failures and 4 passes. After implementation: 40/40 evidence
cases pass in 2.18 seconds with six workers, covering both layouts. All four identical-edit cases refuse the merged
roots without altering files. Pending-first saves work; ordinary edits never initialize legacy answered targets;
forged roots and imports that would launder legacy meaning refuse. The operation oracle includes an independent put
before the first answer. This measures deterministic correctness, not agent effectiveness.

Accepted limits: later-added options provide no evidence for older puts. Readable forked merges are out of scope;
independent roots continue to refuse load. Full bases increase storage with cumulative entry sizes, and history
ordering retains its quadratic target-participant comparison. No agent runs, blinding or scorer agreement were tested.

Final full v3 result: 4,541 passed in 277.92 seconds, six workers, unique `/tmp/pxa28-v3-final-1` base directory.
Separate evidence run: 40 passed in 2.18 seconds. Eval-record checks: 99 passed. Ruff check/format, strict Pyrefly
with zero errors, and eight import contracts pass. Adoption rule satisfied; no agent-effectiveness claim.
Record: ogy-pxa28.
