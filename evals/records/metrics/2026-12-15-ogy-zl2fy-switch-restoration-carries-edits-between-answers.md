### ogy-zl2fy, ogy-xeuj6 Switch restoration carries the edits made between answers (2026-12-15)

Question: does the target after a switch equal the replay of the real operations without the displaced
answer, and are contradictory batches refused? Primary engineering metric: oracle disagreements; zero
required, both layouts. **Deterministic regression only; untested as an agent eval.**

Failing first: the scripted repro (1 scenario, 2 layouts) against the leaf walk. After the single
reconstruction: 8 scripted scenarios x 2 layouts, 64 random seeds x 2 layouts (each block must complete at
least 4 switches after an independent edit), 8 shared-target batch cases, and the 130 earlier spec cases pass.
Full v3 run: 4,192 passed. No agent-effectiveness claim.
Record: ogy-zl2fy, ogy-xeuj6.
