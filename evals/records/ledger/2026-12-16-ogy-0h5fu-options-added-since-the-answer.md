### ogy-0h5fu, ogy-iu49u Options added since the answer (2026-12-16)

**Untested as an agent eval**; deterministic, Fable's rule D1. Question: does an owner answer carry when the decision gained options after it (v1 asks again by adding an option)? Change: a step is proven when the
question and every option that stood at the answer's commit read the same today; the step's review card and receipt are built from those options only, so the receipt shows what the owner saw, and the decision stays
whole for the next step. An edited or removed option, an option or proposal written in the answer's own commit, and two answers in one commit stay listed.
Result: 282 of 585 carried (250 before), 303 listed; v3 imports the chains through its writer. Two chains still fail the replay (`term-sources`, `term-use-is-computed`).
Tests: option added is absent from the receipt and the event imports; a chain with an option added between answers imports and switches; edited or removed options list the answer.
Record: ogy-0h5fu, ogy-iu49u.
