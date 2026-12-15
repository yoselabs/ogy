### ogy-zl2fy, ogy-xeuj6 Switch restoration carries the edits made between answers (2026-12-15)

Deterministic regression only; **untested as an agent eval**. Question: when an answer is withdrawn,
does the target keep every edit made outside the answer chain, including mapping presence, and does a
batch never seal two answers with contradictory after-images? Primary engineering metric: disagreements
between the target after a switch and an operation-based oracle that shares no code with `transitions.py`
(it replays the real operations without the displaced answer). Adoption requires zero disagreements in both
layouts and a refused-whole batch when a switch shares a target with another effective answer.

The oracle failed first on the bead's repro (an answer adds a field to a fact, an inspected put removes its
other field, the answer is withdrawn: the fact was lost and its identity reserved); the first random
generator did not reach that shape (96 seeds green), so scripted families were added and the random runs
count their reconstructions. The reconstruction is now one three-way fold (`carried`) over the target's retained
events in history order (`History.timelines`): start from the first chain event's before-image, carry every change
between retained images, every event outside the chain (pending, removal, other decisions) and the live content;
absent, an empty mapping and a value are distinct states. The leaf walk (`flattened`, `rebuilt`,
`restored_leaves`) and its oracle test, which shared the production representation, are deleted. The older
leaf, presence and gap tests pass unchanged. `answer_batch` refuses a switch that shares a target with
another effective answer before sealing any event. The v3 run passes 4,188 cases. Astra reviewed the plan before the build; round 1 found a net-change fold over the chain alone lost independent
edits that cancel inside a stretch (an emptied fact, a whole entry across a pending answer), both now scripted cases.
Record: ogy-zl2fy, ogy-xeuj6.
