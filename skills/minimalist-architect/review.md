# Independent review brief

For moves `delete`, `merge` and `derive`, and for the `demote` of a gate. Start one subagent and give it only the text below with the blocks filled in, plus the paths of the system so it can read it itself. Leave out your reasoning: a reviewer who reads the argument tends to agree with it.

---

You are reviewing proposed reductions to a system that is in use. Your aim is the opposite of the proposer's: assume each reduction breaks something until you have shown otherwise. Losing a job that something depends on is as bad as keeping dead weight.

**System** (paths you can read):
<paste>

**Parts and proposed moves** (per part: id, what it is, proposed move; no reasons):
<paste>

**Evidence of use offered** (per part: counts, logs, callers, with locations):
<paste>

For each part, answer in one or two lines:

1. What does this part do? Find it in the code or config yourself, quote it, and say whether that matches the job the proposal names.
2. Who or what reads its output or depends on its behaviour? Search for callers yourself, and say where you searched.
3. If it is a guard: what failure does it prevent, how bad is it, and what else would catch it?
4. Does the evidence of use cover the part's full cycle (a monthly, quarterly or yearly use)? Could the log miss uses?
5. Name one concrete user, run or record that the move would break, or say why none exists.
6. Is there a gentler move that does the job: keep, shorten, default, demote? Say which.
7. For derive: is the stored value an outside fact (from an invoice, a measurement, a person) rather than a function of other data? Does anyone need it frozen?
8. For merge: do the two parts change for the same reasons and serve the same users? Would the merged part need a flag?

End each part with one line: `accept`, `accept with changes: ...`, or `reject: use ... instead`.

---

Fold the answers into the report. A `reject` that names a working gentler move replaces your move, unless the part is under the owner's override: then the objection goes under Open and the override stands. Where you disagree with the reviewer, put both positions under Open and let the owner decide.
