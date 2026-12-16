### ogy-0h5fu Owner answer chains as v3 answer events, part 2 (2026-12-16)

**Untested as an agent eval**; deterministic, Git history as input. Question: can the converter emit the whole chain of an answered-and-switched decision, each
step an event following the one before, with created targets' bases absent? Primary metric: v1 owner answers carried as events, none guessed; adopt if a
converted chain imports, ends at the converted target and can be switched and withdrawn.
Result: 250 of 579 answers emitted (92 before); 329 listed with a reason in `evals/convert/own-kb/answers.md`. A chain is emitted only when every step is in a commit
of its own, the question and chosen option are unedited since, the first step's created targets were absent before it, and v3's replay of the last step reproduces
the converted entries; one unproven step lists the whole chain. Two corrections to part 1: the first commit has no parent (its absent parent is now read as empty, not
as incomplete history), and a proposal written in the answer commit only blocks an answer whose option sets something. Replays now start each chain from the base:
sharing one growing history made the conversion take 80 minutes, now 93 s. Not carried yet: delegated answers (81), deletions and parts (50), targets that
existed before the answer (32), edited options (118), same-commit proposals with effects (15), no converted decision (14), two answers in one commit (14),
v3 replay refusals (3), ledger-touched (2).
Record: ogy-0h5fu.
