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

Compact JSON list sizes: stdio 9,957 / 12,500 bytes, HTTP 7,971 / 10,000 bytes;
headroom 25.54% and 25.45% respectively. The formatted two-surface snapshot
occupies 32,316 bytes. The new contract passes 13 cases, also with FORCE_COLOR=1,
and the requested expanded focused suite passes 174 cases. Ruff check/format, pyrefly and all eight import
contracts pass. Verdict: adopt the contract for the pre-switch slice. These
mutations demonstrate the named properties, not exhaustive server correctness.

Record: ogy-gysjm.
