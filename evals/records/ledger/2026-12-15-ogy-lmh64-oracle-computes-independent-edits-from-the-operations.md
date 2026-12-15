### ogy-lmh64 The switch oracle computes independent edits from the operations and has a two-decisions family (2026-12-15)

Deterministic regression only; **untested as an agent eval**. Question: can the oracle see the three losses the
post-merge replay of #160 found? Before: it took each independent edit from production's own put result and played
one decision only, so a put that reverts another put, equal recorded instants and two decisions on one term were
all invisible to it. Now `tests/test_v3_switches_oracle.py` builds every expectation from the operations (its own
merge of each patch, each answer replayed in the order given, the latest answer of each decision), compares each
put with production's result, and plays several decisions (`decision:option`). Three reproductions are added and
fail today, marked `xfail(strict=True)` with this bead: put-and-revert keeps the independent entry, two decisions
over a term whose fact was deleted independently (three orders), and equal recorded instants in
`tests/test_v3_switches_order.py`. They must pass, and lose the mark, with the one reconstruction that replaces
the fold. The earlier 36 oracle cases pass unchanged.
Record: ogy-lmh64.
