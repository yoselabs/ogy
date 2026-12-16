### ogy-0h5fu A decision that ever stood at another path is listed; receipts use the converted base (2026-12-16)

**Untested as an agent eval**; deterministic, from Astra's replay of #207 and #208. (1) A move away and back left no trace at the current path, so the return move read as the answer commit and
an answer to Q1 was emitted against Q2. The check now searches every path any commit touched (all refs, merges per parent) for the same `decision/<id>.yml` elsewhere, and lists the answers.
(2) The snapshots the converter builds (answer replay, v3 check) used v3's default constitution `area/constitution`, so every retained receipt named an area the converted base does not have.
They now read one constant (`plan.BASE`), and the output holds `base.yml` (`constitution: area/principles`). Also filed ogy-avk3l (deferred): an unchosen option's `keeps` is lost on 7 emitted decisions.
Result: 171 of 585 carried (172 before), 414 listed. Tests: real-repo move away and back (`tests/test_convert_githistory.py`), the context.
Record: ogy-0h5fu.
