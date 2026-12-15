### ogy-lmh64 Switches project one stored independent base and surviving prescriptions (2026-12-15)

Question: does the stored independent base resolve every operation-oracle loss? Primary engineering metric: formerly
strict-xfail reproductions that pass without marks. Adoption rule: 10/10, all existing v3 cases green, Ruff and Pyrefly green.
**Deterministic regression only; untested as an agent eval.**

Baseline: 36 passes and 10 strict xfails in the oracle/order files. Result: all 46 pass normally, including put-and-revert,
three two-decision orders, and equal instants. The new base-chain file adds 46 passing cases; combined run: 92 passes in
54.27 seconds, six workers. Full v3 suite: 4,316 passed in 241.93 seconds. Ruff check/format and strict Pyrefly passed. No agent-effectiveness claim.
Review follow-up adds merged independent content outside a stored chain and an imported null-base answer targeting an
independently created entry with an extra avoid field. Adoption rule: refuse both without writing, retain independent
content, allow creation within the importing inspected batch, and pass the requested gates and full v3 suite.
New base-sync cases across both layouts: four failures and two passes before, six passes after. Final targeted
base-sync/base-chain/switch/import/answer-creation run: 373 passed in 131.35 seconds with six workers. Updated before-image
import fixtures and explicitly synthetic conflict fixtures, together with the new cases: 120 passed in 5.64 seconds.
Runs using the default temporary directory encountered cleanup collisions; final validation uses unique `--basetemp`.
Final full v3 suite: 4,478 passed in 210.88 seconds with six workers and an isolated temporary directory.
Ruff check/format, strict Pyrefly and all eight import contracts pass. Still untested as an agent eval.
Record: ogy-lmh64.
