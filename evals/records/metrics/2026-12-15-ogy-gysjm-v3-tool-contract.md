### ogy-gysjm V3 tool contract (2026-12-15)

Question: can an accidental v3 tool-surface change escape the new contract?
Primary engineering metric: escaped mutations; adoption rule is zero escapes
and both snapshots plus the focused regression suite green. Untested as an
agent eval; no model runs, scorer agreement or comparative capture claim.

Observed 0/9 escaped mutations (9/9 detected): blank description, invalid name,
missing hint, open-world hint, wrong read/write hint, open input schema, pinned
repo property, pinned rev description and excess wire size. The six property
functions produced 15 expected failures across isolated mutation runs. Every
scratch edit was restored; `git diff -- src` is empty. The property checks run
on both stdio and pinned HTTP, with explicit expected read/write names.

Round-1 review adds 0/3 escaped test-only mutations (3/3 detected, four expected
failures): letting snapshot update mode pass, bypassing normal comparison,
and removing colour pinning with FORCE_COLOR=1. Each scratch file was restored
byte-for-byte. Cumulative evidence is 0/12 escapes, preserving the earlier
0/9 observation above; no new source mutation was made.

Current compact JSON list sizes: stdio 9,969 / 12,500 bytes, HTTP 7,983 / 10,000 bytes;
headroom 25.39% and 25.27% respectively. The formatted two-surface snapshot
occupies 32,340 bytes. The new contract passes 13 cases, also with FORCE_COLOR=1,
and the requested expanded focused suite passes 177 cases. Ruff check/format, pyrefly and all eight import
contracts pass. Verdict: adopt the contract for the pre-switch slice. These
mutations demonstrate the named properties, not exhaustive server correctness.

Final-round fixture evidence: 0/3 escaped mutations (missing state description,
step action, outcome label). Each was independently rejected by both the
variant-preserving findings guard and the exact work guard (six detections);
original fixture bytes are unchanged. This is fixture-guard evidence, separate
from the 0/12 contract observation above. Snapshot regeneration changes only
the diff-view description's "and answers" on the two v3 surfaces. V1's update
path still writes and passes against a temporary file; its committed snapshot
is unchanged. Shared listing/serialization/sorting now has one implementation.

Record: ogy-gysjm.
