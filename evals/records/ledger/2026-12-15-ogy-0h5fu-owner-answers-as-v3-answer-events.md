### ogy-0h5fu Owner answers as v3 answer events, part 1 (2026-12-15)

**Untested as an agent eval**; deterministic, Git history as input. Question: can the converter emit v3 answer events whose base is the genuine independent
before-image, and list every answer whose before-image history cannot prove? Primary metric: v1 owner answers emitted as events with an absent or proven base, none
guessed; adopt if the converted base imports through `save_batch` and a switch and a withdrawal work on it.
Result: 92 of 579 answers emitted (one owner answer, decision unedited since, the option sets nothing or creates targets absent before the answer and not written by a
proposal in the same commit); 487 listed with a reason, by class in `evals/convert/own-kb/answers.md`. The 92 pass `validate_history`; the whole converted base
imports through the writer (`can_save`, 1017 findings, all holes, none new) in 402 s (96 s before the events: the import validation is the cost, a follow-up for lane F).
A test imports a small converted base, switches the answer and withdraws it to an option with a null effect: the created entry goes away. Astra plan review and round 1
(5 findings fixed: missing Git revision no longer proves absence; the appended answer must equal the current one; a proposal written in the answer commit lists the answer;
ledger-touched decisions are listed; glossary and area lookups). Not fixed here: event ids are random (v3 owns a stable issuer), a creating option keeps its `area`
so v3 refuses switching back to it once the entry exists (v3's rule for any creating option), the receipt shows the converted decision with today's proposal and reasons.
Record: ogy-0h5fu.
