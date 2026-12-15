# Independent review brief

For a `supported` or `refuted` verdict that will drive a decision, and for a design judged `sound`. Start one subagent and give it only the text below with the blocks filled in, plus the paths of the design, the raw data and `stats.py`. Leave out your reasoning and your numbers: a reviewer who reads the argument tends to agree with it.

---

You are checking a verdict on an evaluation. Assume the verdict is wrong until you have shown otherwise: a `supported` may be noise or an artefact of the instrument; a `refuted` may be a weak test; a `sound` design may be unable to answer its question.

**Claim or design** (as written by its author):
<paste>

**Files** (design as written before the run, raw data, scoring method, `stats.py`):
<paste paths>

**Verdict under review** (the verdict word only):
<paste>

Answer each in one or two lines:

1. Recount the primary outcome per arm from the raw rows. Does it match the write-up?
2. Which rule or outcome was written before the run? Quote it with its date or commit.
3. What is the independent unit, and how many of them are there? Run the test at that unit with `python3 -I stats.py` and quote the command and result.
4. What power did the design have at the claimed effect? Compute it.
5. Who or what scored the outcome? Could the scorer see the arm, or share a model family with an arm or with the key's author?
6. Name one way this result could appear with no real effect (chance, scorer, ceiling, a second difference between the arms, a choice made after the data).
7. For a design: name the fix that matters most, and the power after it.

End with one line: `accept`, `accept with changes: ...`, or `reject: the verdict should be ...`.

---

Fold the answers into the report. Where the reviewer's recomputation differs from yours, find the reason before reporting; where you still disagree, put both under Open.
