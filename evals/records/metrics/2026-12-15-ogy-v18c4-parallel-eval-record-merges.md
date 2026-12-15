### ogy-v18c4 Parallel eval record merges (2026-12-15)

**Untested as an agent eval**. Engineering metric: missing or duplicated record
lines and attribute-free control failures; adopt at zero with unique record boundaries.
This corrects this branch's earlier single-line-only observation: its four passing
cases did not establish safety for multi-line records. Two strengthened union
assertions failed first; both real-file prefix guards failed before the rewrite.
Direct merge-file controls reproduce shared closing-sentence loss and paragraph
collapse. Unique heading and `Record:` boundaries retain each multi-line body
exactly once, including identical final sentences. Both files and prepend/append
positions are exercised; attribute-free merges still conflict in both files.
Validation: all 28 merge/shape cases pass; `just lint`, `just typecheck`
and `just ogy check` pass (lint needed one formatting correction). No agent-performance metric measured.
Historical metric rows remain intact; future corrections add observations referencing
prior records. Coordinator full gate and delivery remain owed. See [ledger](../ledger/).
Record: ogy-v18c4.
