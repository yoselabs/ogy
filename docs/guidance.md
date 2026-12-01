# Guidance for the software ontology

How to think about a project with ogy: what goes into the ontology, what stays a plain task, and how work follows
from the ontology.

## The ontology describes what should be true

The knowledge base holds the state the product should be in: its goals, capabilities, workflows, rules, entities,
quantities and the software that builds them. It does not hold the work.

Work is the difference between what should be true and what is true. When the ontology changes, the difference
between the old and the new version is the work to do. When reality drifts from the ontology, restoring it is the
work to do.

So every task either changes what should be true, or acts on the running world without changing it.

## The one question

**Does this task change what should be true?**

- Yes: change the ontology first. The task follows from the change.
- No: it is a plain task. The task tracker owns it, and the ontology does not mention it.

## Kinds of tasks

| Kind | Example | Where it goes |
|---|---|---|
| Changes what should be true | a new feature; a new limit or rule | an ontology change; the work follows from the difference between the two versions |
| Something the system does again and again | a nightly database vacuum; a cache clean-up every hour | the ontology, as a workflow with a `schedule` |
| A one-off act on the running world | "vacuum the database tomorrow"; "flush memcached now" | a plain task, outside the ontology |
| Reality drifted from the ontology | an outage; a bug | a task to restore what the ontology says; perhaps a rule or a proof was missing, and adding it is an ontology change |
| Finding out | research, a spike, a consult | a decision: the question, its options and, once found, the answer |
| How the team works | CI, tooling, restructuring the knowledge base | the repository's constitution or rules when it should stay true, else a plain task |

## Four questions for any task

1. Does it change what should be true?
2. Does it repeat?
3. Who does it: the system or a person?
4. Does it leave a lasting result?

## The test for "outside the ontology"

Imagine the task done and forgotten. If nothing in the ontology becomes false, it is a plain task.

## Examples

- **Deploy to a new environment.** The ontology has no environment kind yet: environments are deferred. For now, an
  environment the product must keep running in is a decision (where it runs, and why) plus the `setting`s and `quantity`s
  it sets; a one-off deploy to it is a plain task.
- **Vacuum the database tomorrow, once.** Nothing in the ontology becomes false if it is forgotten: a plain task.
- **Vacuum the database again and again.** A repeated manual task is a sign that a scheduled workflow is missing.
  Add the workflow; the system then does it.
- **A bug.** The ontology already says what should happen; the code does not do it. Fix the code. If nothing caught
  the bug, add the missing rule or proof.
- **Which database to use.** A question with options: a decision. Its answer changes what should be true.

## Code, entries and decisions

Built here: decision product/capture/decision/code-is-an-entry.

- **What the code does today** is an entry with `src` (`code:<path>#<symbol>`): captured as it is, agreed by the owner
  in a review round. It is not a decision: nobody chose it in front of the owner.
- **A decision** needs an alternative the owner could pick: two or more options a reasonable owner might choose. A
  question with one real answer is a sentence to agree to, not a decision.
- **Why an entry is so** is a `because` to a principle or a decision; where it came from is its `src`.

## Rigid where checked

Principle `rigid-where-checked` (decision `software/ontology/decision/rigid-where-checked`): a fact a check, the work
(the fingerprint derivation) or impact reads is a field or a link; everything else is a sentence on its entry. `ogy
init` ships this principle and this section to every repository.

| The fact | Where it goes |
|---|---|
| read by a check, the work derivation or impact | a field or a link |
| read only by a person or an agent | text (`says`) on its entry |
| text that names another entry | that part becomes a link |
| a decided number | a quantity |
| no kind fits | a rule with links and a proof, never a new kind |
| a new kind or field | only when it names the check that reads it |

Two ways this fails:

- **All rigid.** The model grows as detailed as the code and lags behind it, like a UML round-trip.
- **Hybrid.** The text becomes a second, unchecked spec. The guards: text lives only on entries; a sentence that
  names an entry must be a link; a rule nothing satisfies, that constrains nothing and has no proof is refused at put and, from before, work (`unused`); a new field comes only when several
  rules repeat one sentence shape.

Example, a store. Choosing Postgres is a decision plus a dependency. How fields are stored (a JSON column, a compound
index, a DynamoDB GSI or LSI) is text on that decision, or code, unless a check must read it. What should be true is
the requirement: a latency quantity plus a rule with a timing proof. Moving to DynamoDB then changes the decision and the
dependency; the requirement and its proof stay, and the work is what the proof finds no longer true.

## Capture what exists before a change

Built here: decision product/inspection/decision/baseline-first.

A change is a difference, and a difference needs a baseline. When the repository holds code (files with the suffixes
`ogy.yml` declares under `evidence`) and no entry of the area a change touches cites any (a `src: [code:<path>#<symbol>]`
or a `proof`), `ogy work` lists the area as `uncaptured` and the do-now line says to capture it. Capture comes before
waiting on the owner's why: reading code costs the owner nothing (decision
product/inspection/decision/capture-before-why). With no scope, `ogy work` lists every area while no entry anywhere cites
code; `ogy work <area>` and a write check the areas they touch.

## A technology change

Built here: decision product/inspection/decision/tech-change-sets.

A decision to change technology is never a bare decision: no entry would change, so no work would follow. Its option
sets a toolchain `dependency` and a `rule` that the dependency `satisfies`, with a proof that checks the rewrite. The rule
is work until its proof passes; the rewrite is done when it does. `ogy work` lists an answered software decision that
sets nothing as `uncited`, and its note names this remedy first.

Example, moving a service from Python to Rust. First capture what the Python code does (the section above), so the
requirements the rewrite must keep are entries. Then one decision:

```yaml
# software/lending/decision/rust.yml
question: Do we rewrite the lending service in Rust?
options:
  rust:
    label: Rewrite it in Rust
    sets:
      software/lending/dependency/rust-toolchain:
        says: Builds the lending service.
        pin: rustc 1.90
        satisfies: [software/lending/rule/built-with-rust]
      software/lending/rule/built-with-rust:
        says: The lending service is built from Rust; no Python module serves it.
  python:
    label: Keep Python
    sets: {software/lending/dependency/rust-toolchain: null, software/lending/rule/built-with-rust: null}
```

Once answered `rust`, the rule carries its proof, a test that checks the rewrite from outside it (for instance
`proof: [tests/test_lending.py::test_served_by_the_rust_build]`), and the work is what that proof and the captured rules'
proofs find not yet true. The requirements the service already had (a latency quantity, a rule with a timing proof) stay as
they are: the rewrite keeps them true. Today ogy reads code symbols and proof functions in Python files only, so a
`code:` item or a proof naming a `.rs` file cannot be checked yet: keep the proofs in Python until it can.

## What the ontology declines

A no is a boundary (decision `software/cli/decision/answer-that-builds-nothing`, answered boundary). These answers add
nothing, so they are cited here, where an agent reads them before it proposes the same thing again:

- No kind for what the owner ships, and no name for one: ask again when one knowledge base holds two shipped things that
  share no handler (decision software/ontology/decision/system-word).
- No proportion field (proof of concept, startup, product): added when a second system with another proportion exists
  (decision software/ontology/decision/proportion-home).
- No entry for an outside party's contract: a dependency with its pin, a rule and quantities cover it; asked again at the
  second real interface built to one (decision software/ontology/decision/outside-contracts).
- No measured-outcome entry: added when the first real number to watch or test appears
  (decision product/capture/decision/measured-outcome).
- No presentation hint fields on kinds: the viewer's descriptor adapter holds them until a second consumer needs them
  (decision software/ontology/decision/view-hint-fields).
- A reference case marks a planned part as an unanswered decision with a proposal; everything else counts as built
  (decision software/ontology/decision/case-built-record).
- A feature only ogy's own knowledge base would use gets no exception: that knowledge base is one reference case, judged by
  `earned-on-a-real-case` (decision software/ontology/decision/ogy-only-exceptions).
