# Closing roadmap: what "ogy is ready, kinda" means (coordinator handoff, 2026-12-16)

Owner, 2026-12-16: define a roadmap sufficient to close the supervising session; supervising is a waste of tokens.
This is the whole list. Everything else is deferred under the bead label `after-switch` (about 105 beads).

## Done means
1. ogy's own KB lives on v3 and v1 code is deleted (one version of everything).
2. The AI factory captures on v3 (already unblocked since 2026-12-15).
3. `just check` green on main; the owner has seen the read-back of every answer given for him.

## Stages (all done 2026-12-17 unless marked)
| # | Stage | Who | State |
|---|---|---|---|
| 1 | Converter carries the owner's answers | lane D | done: 179 of 586 carried, the rest listed with reasons (evals/convert history, PRs 209-219, 222) |
| 2 | Owner accepts the converted KB | owner | done: id-clash decision answered `merge`; Fable reviewed the listed rows |
| 3 | Switch prep | lane E | done |
| 4 | The switch | lane E | done: PR 220, 221, 222 and 223 (converted `docs/kb`, v1 deleted, `ogy.v3` renamed to `ogy`) |
| 5 | Close | owner | open: the veto window on the four delegated answers (`ogy show --view readback`); deferred beads stay the backlog |

## Owner decisions still waiting (ogy review)
- v3-starter-card (proposal: plain-decision), v3-ogy-switch-related ones named in switch-plan.md.
- Recorded today: HTML export retire (yours), delegation to Fable (yours), then three answers Fable gave for you (repeat-safety drop, area ids kind-model and principles, withdraw keeps empty mapping). Veto any of them in the read-back.
