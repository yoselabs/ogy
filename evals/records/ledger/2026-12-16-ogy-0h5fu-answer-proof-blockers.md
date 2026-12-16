### ogy-0h5fu Answer proof compares every meaning field, follows moves, checks answer order (2026-12-16)

**Untested as an agent eval**; deterministic, from Astra's replay of #206. The own base has 585 owner answers (the earlier 579 was wrong: 176 emitted + 409 listed = 585). Three gaps
closed: (B1) the receipt compared only `label` and `sets` of an option; now every meaning field counts (`delegates`, `declares`, `keeps`; only `decided` and `decided_of` are notes),
so adding `delegates` to an answered option lists the answer, and a chosen option with meaning v3 does not hold is listed; the question as it stood at the parent of the answer commit must also equal the one in
the answer commit. (B2) a decision file that arrived by `ogy move` lists its answers (Git history before the move is not followed). (B3) answers whose times do not rise in order are listed, because v1
keeps the newest time and v3 replays in order. Also: an owner answer in a mixed chain says so instead of "delegated"; unparsable history is listed, not raised.
Result: 172 of 585 carried (176 before), 413 listed: edited since 216, delegated 36 plus 46 owner answers beside an agent's, moved 16, no converted entry 14, not each in a commit 14.
Record: ogy-0h5fu.
