### ogy-fdkid proposed word blocks the change that uses it (2026-12-20)

**Untested as an agent eval**; a deterministic put refusal and a check hint. The owner answered `decision/proposed-word-block-is-built` with `build-the-block` (2026-12-20), re-asking `decision/proposed-word-blocks-its-change` (`change-only`).

Design. v3 has no term status, so "proposed" is read from the schema: a term (or any non-decision entry) is proposed while a decision its `because` cites has no answer in force (a pending answer activates nothing; any option, "no" included, ends it). A "use" is a typed reference to a term address from a live entry: `reads`/`writes` (Fact, Step, Outcome, Condition), `Move.from`/`to`, `Entry.source`, `Contract.inputs`; the `because`, `area` and patch roles are not uses, and `uses` points only at parameters. A live entry is any entry that is not a decision and is not itself proposed. (1) `put` refuses with `R1.proposed-word-use`, naming the term and the decision to answer, for a use the batch adds on an entry or term it writes; a use already stored and left as it was is not refused (change-only). (2) `ogy check` reports `C11a.proposed-word-in-use` as a hint for each such use on the base. A decision may cite what it asks about, and a proposal may cite a proposal, so creating a term, its using entry and its decision together is allowed. Code in one place: `src/ogy/proposed_words.py`.

Real KB (docs/kb): 0 existing uses; `ogy check` exits 0 and the summary line is unchanged (hole 220, to ask 1, waiting 0, parked 0, settled 378).

Tests: tests/test_v3_proposed_words.py.
Record: ogy-fdkid.
