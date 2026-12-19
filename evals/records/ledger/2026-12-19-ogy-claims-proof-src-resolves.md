### ogy-claims-proof `ogy check` resolves every `src` and flags an unproven behaviour claim (C1c, C7c) (2026-12-19)

**Untested as an agent eval**; a deterministic checker rule. The owner answered `decision/claims-name-their-proof` with `both`: a `src` must resolve, and a claim of behaviour must name its proof.

Design. (1) `src/ogy/src_inspection.py`, run once per check beside the other checks: each `src` `location` (`path#symbol`) of a live entry is read from the work tree, or from the commit for a revision; history entries are never read. (2) Python symbols (def, class, assignment, type alias; bare or dotted) come from `ast`, Markdown anchors from headings outside fences; a dead file or symbol is `C1.source-location`, a hole of the existing C1 family. (3) A symbol in any other file type is only checked for the file and noted as the hint `C1c.not-inspectable`; the "C1c (not built)" line leaves `ogy check --ready`. (4) An answered option whose label says refuse, compute, print or check, with no `verify` contract, no resolving `src` on the decision and no resolving backticked `src/`, `tests/` or `tools/` place in the label, is the hint `C7c.unproven-claim` (unbuilt); a hint because the existing KB holds over a hundred such labels. (5) No new kind or field; no snapshot without a repository is inspected.

Tests: tests/test_v3_src_resolves.py (resolving and dead locations, escaping paths, unsupported file type, symbol and anchor readers, each way a claim is proven or left unbuilt).
Record: ogy-claims-proof.
