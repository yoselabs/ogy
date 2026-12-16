### ogy-0h5fu Astra's four blockers on #209-#213 (2026-12-16)

**Untested as an agent eval**; deterministic, from Astra's replay of #209, #211, #212 and #213 (all four reproduce from Git history). Changes: (1) an answer commit that created the decision, or that changed the question,
an option or the proposal, lists the answer, whether or not it sets anything (an absent parent no longer skips the comparison, an empty `sets` no longer skips the proposal check); (2) the options the owner saw are compared
with every field including `decided` and with the proposal; a `decided` line the option did not yet have is a later record of agreement, not a change, a reworded or dropped one is a change; the chosen option's own `decided`
is written with the answer; (3) an agent's option equals the owner's only on the whole v1 patch of the targets v3 holds (fields the converted option drops count), every target the owner's answers created or confirmed must
still read as the last of them left it, and a workflow step or end runs through the same proof as an entry (other parts are listed); (4) the pending proposal keeps the v1 reason as written and a loss-style note records the agent's answer.
Result: 174 of 585 carried (282 before), 411 listed. The drop is the strictness Astra asked for: 68 answers sit in a commit that also created the decision, 112 have an edited question, option, decided line or proposal.
Tests: one regression each (decision created in the answer commit, proposal changed with an empty-sets answer, decided reworded or dropped versus added later or written with the answer, a changed target not attributed to the owner, a workflow part proven, proposal reason kept).
Record: ogy-0h5fu.
