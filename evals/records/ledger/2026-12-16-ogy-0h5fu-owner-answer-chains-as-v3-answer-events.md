### ogy-0h5fu Owner answer chains as v3 answer events, part 2 (2026-12-16)

**Untested as an agent eval**; deterministic, Git history as input. Question: can the converter emit the whole chain of an answered-and-switched decision, each
step an event following the one before, with created targets' bases absent? Primary metric: v1 owner answers carried as events, none guessed; adopt if a
converted chain imports, ends at the converted target and can be switched and withdrawn.
Result: 176 of 585 answers emitted (92 before); 409 listed with a reason in `evals/convert/own-kb/answers.md`. A chain is emitted only when every step is in a commit
of its own, the question and every option are unedited since (the receipt keeps the decision as converted), a target an earlier step created was not edited between
the two answers, the first step's created targets were absent before it, the answers match history field for field (only the dropped `from` is ignored), every created target stands in Git exactly as its option prescribes (typed comparison) at each step, and v3's
replay of the last step reproduces the converted entries; one unproven step lists the whole chain. Astra round 1 (3 P1, 2 P2) and round 2 (2 P1: intermediate before-images and typed equality) fixed: an intervening edit between two
answers, a shallow boundary read as a root commit (the commit's parent headers are read), a delegation removed from an answer since, and an edited sibling option
(back to the strict comparison of all options: 225 answers listed; carrying them needs the decision as it stood, a deferred follow-up). Not fixed: switching back to a
creating option (`long, short, long`) is refused by v3 once the entry exists, so that chain is listed. First commit's absent parent reads as empty; a proposal in the
answer commit blocks only an answer whose option sets something. Each chain replays from the base: one shared growing history took 80 minutes, now 93 s. Not carried
yet: edited options 225, delegated 85, deletions and parts 35, targets that existed before 16, no converted decision 14, two answers in one commit 14, same-commit
proposals with effects 8, a target not left as the option prescribes 9, v3 replay refusals 1, ledger-touched 2.
Record: ogy-0h5fu.
