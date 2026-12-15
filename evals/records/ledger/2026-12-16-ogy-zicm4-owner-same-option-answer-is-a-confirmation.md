### ogy-zicm4 An owner's same-option answer is a confirmation event (2026-12-16)

Deterministic regression only; **agent eval untested**. Question: can the owner answer again with the option already in
effect, as a confirmation that changes no content, while a pending or delegated same-option answer stays refused?
Primary engineering metric: the repeat saves one answer event that supersedes the earlier one, content unchanged, and a
later switch and a later repeat still save. Adoption rule: that case passes in both layouts, the pending and delegated
cases stay refused with no write, and the full v3 suite and `just check` pass.

The same-option refusal in `answer_transition` now applies to pending answers only; a repeat by an agent under
`--delegated` is refused in `answer_data`. An effective repeat goes through the existing switch path (supersedes the
predecessor, follows the chain head, restates the base). A confirmation while a pending answer exists leaves that pending
answer in place. The refusal of an agent replacing an owner answer (R3) already refuses a delegated repeat of an owner
answer first, so that test asserts R3's text.

Astra round 1 found five blockers; fixes: a confirmation is its own transition (`transitions.confirmation`): it
recomputes what the option in force would produce and refuses with "option changed since it was answered" when live
content would differ (an edited option is not silently credited to the owner); it supersedes only the answer in force,
so a pending answer stays pending; it skips the placement and retired-identity guards because nothing is restored, and
targets absent on both sides are left out of the event. Tests: tests/test_v3_confirmation.py, the pending file. Not
covered: confirming an answer whose option created or removed an entry (the setup needs hand-built events in this
repository's fixtures) and the ordering fork after an alternative option is removed (existing defect, bead).
Round 2 (the limit): six more findings. Finding 6 (an option prescribing its own decision saved two effective answers)
is fixed by refusing that confirmation, with a test. The rest are refusals that write nothing and are beads: ogy-6j78c
(ordering after an alternative is removed), ogy-d5kqe (creating and removing answers), and two filed from round 2 (a
pending answer beside a no-effect confirmation; a newly prescribed target in the supersession).
Record: ogy-zicm4.
