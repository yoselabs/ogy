### ogy-0h5fu Astra round two on #214: a changed decided line, and an agent row that claimed too much (2026-12-16)

**Untested as an agent eval**; deterministic, from Astra's replay of #214. Changes: the chosen option's `decided` line is exempt from the parent comparison only when the parent had none (`ogy answer --decided` writes a first line);
a line the parent already held that the answer commit changed lists the answer, so a condition reworded in the answer commit is not lost. An agent answer that sets what the owner's set says "its owner answer stays in force" only when that
owner answer is carried; otherwise it says it adds nothing to an answer that is not carried.
Result: 174 of 585 carried (unchanged), 411 listed; no emitted answer relied on the exemption.
Tests: a changed existing decided line lists the answer; an agent row beside a listed owner answer does not say it stays in force.
Record: ogy-0h5fu.
