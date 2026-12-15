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

Not testable through ogy's commands, so not tested: an option setting an address to null cannot be answered even once
(the first answer needs a known reason, and a repeat meets "restoring a retired identity" and the event rule against
absence on both sides), and the sibling placement guard needs an option with an area patch on an existing entry, which
creating the option already refuses. Both stay as they were; the converter (ogy-0h5fu) must list such repeats, not emit them.
Record: ogy-zicm4.
