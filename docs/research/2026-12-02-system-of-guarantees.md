# ogy write safety as one system of guarantees

Fable, 2026-12-02. Read-only on the worktree at f12766c0 (`git status` unchanged: only `docs/thoughts/owner-inputs.md`,
modified before this run). Probes ran in a scratch clone (`sys/clone`, driver `sys/o.sh`, log `sys/probes.md`).
Design study, not a change run: every proposal below is an option on a decision that already asks, or is named as new.

## 0. What was measured

| # | probe (scratch clone, review round rc34972 shown first) | result |
|---|---|---|
| P1 | change the label of an option after the round, then `ogy reply "Q3 b" --round rc34972` | accepted |
| P2 | change what option A `sets` (the rule sentence) after the round, then `ogy reply "Q3 a"` | accepted; the rule got `agreed` with the hash of a sentence the round never showed |
| P3 | change the question itself, then reply | refused ("changed since it was shown") |
| P4 | same as P3, then `ogy answer <decision> <option>` | accepted |
| P5 | control: change an entry behind a sentence card, then `yes 1` | refused |
| P6 | `ogy put` a new sentence on a rule that an answered decision's chosen option set | refused: `not-in-force` |
| P7 | the same put twice; the same `ogy answer` twice | both accepted both times; end state equal (whether the second answer was appended: not inspected) |

Cause, read in code: a question card's fingerprint is `snapshot.agreed_print(decision)` (src/ogy/status.py:306,376): the
decision's own fields and unkeyed parts. Options are keyed parts, so their `label` and `sets` are outside it. The stored round
keeps only the question text and the option keys (`Shown.shown`, `Shown.options`). `ogy answer` takes no fingerprint at all;
the `ensure` precondition is passed only by the board (src/ogy/web/answers.py:86,106), and there it is a whole-base version.
P2 breaks an answered decision: `software/ontology/decision/answer-agrees-shown` ("An answer agrees to the sentences its card showed").

Counts (grep, this commit):
- 8 hash holders for "what was seen or built": meaning fingerprint, `agreed_print`, `build_hash`, `decided_of`, the board's
  inspection version, the round id, the doc section pin, the removed ledger's item hash (snapshot.py:55,119; decidedstamp.py:29; inspect.py:216-252; rounds.py:77; evidence.py:135).
- 5 answered decisions serve "the writer sees what it may repeat": `duplicate-decisions`, `question-asked-before`,
  `new-decision-meets-its-neighbours`, `write-plan`, `overlap-read`. Two contradict: `question-asked-before` reads "it never
  refuses"; `write-plan` refuses a put without verdicts. Neither names the other.
- 7 rules say which review cards a bulk reply takes, at three levels. A bare `yes` leaves: AI-decided sentences
  (`ai-sentence-yes`) and readings of the owner's words. `yes all` also leaves, so only the card's own yes or letter takes:
  a principle (`principle-own-card`), a pain (`own_card`), a card asked again, a question why a goal exists
  (`why-own-letter`), an AI entry citing no answered decision (`accept-all-skips-new-ai-entries`).
  `signal-cards-asked-alone` would be the 8th rule, at the third level.
- Code is already kind-driven: literal kind names in `src/ogy` outside `web/`: decision 6 lines, option 4, answer 4, area 15,
  term, rule, principle, proposal 0. Kind files declare 40 top-level keys, among them `fingerprint`, `input`, `input_from`,
  `requires` (with `on_put`), `own_card`, `must_be_agreed`, `append_only`, `asked`, `acyclic`, `settling`, `glossary`.
- Rounds and the write lock live in the worktree's own Git directory (`git_dir(repo)`; here `.git/worktrees/<name>`), so each
  worktree has its own; two worktrees meet only at the land hook (`ogy hook`, `check --landing`). Read, not run.

## 1. Guarantees

Each: rests on / mechanism / fails when / detected by / needed by.

- **G0 whole write.** A write lands whole or not at all, one at a time per worktree. Rests on the lock and the trial restore
  (ogy). Fails: hand edit, two worktrees. Detected: `ogy check`, land hook. Needed by all.
- **G1 sound base.** No write adds a finding; every option would land if chosen. Rests on checks read from kind files, trial
  per option (ogy). Fails: a fault class with no check. Detected: sweeps. Needed by G2 to G10.
- **G2 names resolve.** A thing named in text is an address, a term or a command that exists. Mechanism: `named-bare`,
  `dangling-address`, `avoided-word`, work for numbers, lists, bare shared words; decided: commands, capitalised words.
  Fails: a name that is common English (the zoom case); field and kind names. Needed by G4 (rare names rank), G6.
- **G3 seen is current.** A claim (an answer, a yes, a verdict, an update) is about the fingerprint its maker was shown.
  Mechanism: `reply._stale`; agreement hash; the board's version. Fails: P1, P2, P4; an update by `ogy put` names no
  fingerprint. Detected: nothing today for P1, P2, P4. Needed by G5, G6, G7.
- **G4 noticed.** The entries a write may repeat or change were shown to the writer. Rests on a ranker (14 of 15 known pairs,
  earlier study; estimate for other kinds), the right area, G2, and the agent's context (not ogy's to know). Mechanism:
  3 nearest printed at put (built, 3 of 15); the plan (decided). Fails: neighbour unranked; plan lost in compaction; a
  subagent writes with another's plan. Detected: G10 only. Needed by G5.
- **G5 judged.** Each shown neighbour carries the writer's claim: same, changes, apart (and "as today holds because", waiting).
  Rests on G4, G3. ogy checks that the claim exists and names a current fingerprint; never that it is true.
  Fails: a rubber-stamped apart. Detected: signal on the review card (G7), sweep over the verdict record (G10). Needed by G6, G7.
- **G6 carried.** A change to an answered decision reads at every place the old one is read. Rests on G5 (a `changes`
  claim), G2, and one engine for "outdated". Mechanism today: `outdated-decided`, changed since agreed, work left from
  `input`, `reason-changed-is-work` (answer times). Decided: `changes` link. Waiting: `changed-by-is-shown`.
  Fails: no claim, so no link. Needed by G7, and by G4 of the next writer.
- **G7 the owner decides.** Only the owner's answer settles; it is about what was shown; attention goes where a fact says the
  agent may be wrong. Rests on G3, G5, G6, and the read-back for the paraphrase. Fails: P2; 323 of 347 answers equal the
  proposal (earlier study). Detected: by the owner only (end of the line).
- **G8 nothing lost.** Answers append only; removals recorded; ids never reused. Rests on G0, G1. Built.
- **G9 one home.** A fact and an instruction have one home. Rests on G4, G5 for entries; a render test for instructions.
  Needed by every "told" precondition: the agent follows the text it holds.
- **G10 the rest surfaces.** What no gate caught becomes work left, a land finding or a sweep finding. Rests on G1 and on
  claims being stored (the verdict record), so a later check can run them again.

Graph (A -> B: B falls when A falls):

```
G0 -> G1 -> G2 -> G4 -> G5 -> G6 -> G7
       |           ^     |     ^
       +-> G8      |     +-> G10 (re-check of stored claims)
G3 ----------------+-> G5, G6, G7
G9 -> G4 (the agent's side of every contract)
G6 -> G4 of the next write (an outdated line misleads the next ranker and reader)
```

Reading a collapse: the card fingerprint leaves out options (measured) -> G3 falls for decisions -> G7 falls (P2: a yes on an
unseen rule) and G6 can be slipped past the owner. The area heap lowers ranker recall -> G4 -> G5 is vacuous -> G6 never
fires -> only G10 is left. Compaction drops the plan -> G5 claims are blind, G3 still holds: ogy cannot tell; G7 signals and
G10 are the catch.

## 2. Mechanisms, one row each

Stage: B before write, W at write, A after, R review, L land. Outcome: refuse, work, print.

| mechanism | state | guarantee | binds to | stage | outcome | who |
|---|---|---|---|---|---|---|
| no new finding | built | G1 | base | W | refuse | agent |
| every option trial-applied | built | G1 | base | W | refuse | agent |
| `decided` required, `decided_of` | built | G6 | own hash of question, label, sets | W | refuse | agent |
| 3 nearest questions | built | G4 | none | W | print | agent |
| names: bare, dangling, avoided | built | G2 | registry | W | refuse | agent |
| numbers, lists, bare shared words | built | G2 | registry | A | work | agent |
| `reply._stale` | built | G3 | card fingerprint | R | refuse | owner |
| board `ensure(version)` | built | G3 | whole base | R | refuse | owner |
| `next`, `do now` | built | G10 | base | A | print | agent |
| `put-dry-run` | decided | G1 | base | B | print | agent |
| `duplicate-decisions` | decided | G4, G5 | none | W | print, agent says | agent |
| `question-asked-before` ranked-with-rules | decided | G4 | none | W | print | agent |
| `write-plan` plan-with-verdicts | decided | G4, G5 | neighbour fingerprint | B, W | refuse | agent |
| `plan-ranks-areas` | decided | G4 | none | B | warn | agent |
| `plan-verdicts-home` | decided | G5, G10 | neighbour fingerprint | W | store | agent |
| `changes` link | decided | G6 | none stated | W | refuse without rewrite | agent |
| commands resolve | decided | G2 | registry | W | refuse | agent |
| capitalised word | decided | G2 | registry | A | work | agent |
| `instructions-one-home` | decided | G9 | render | test | fail | agent |
| `split-the-ontology-area` | decided | G4 (cost) | - | - | - | owner |
| `status-quo-names-what-holds` | waiting | G5 | link | W | refuse or verdicts | agent |
| `plan-predicts-and-binds` | waiting | G5, G4 | - | B | record; must-verdict set | agent |
| `plan-reads-per-session` | waiting | cost of G4 | session id | B | print less | agent |
| `changed-by-is-shown` | waiting | G6 | link | A | print, work | reader |
| `signal-cards-asked-alone` | waiting | G7 | signal | R | own yes | owner |

Findings (L2 one meaning one name; audit check L two homes; check H overload):

1. **G4 has five decisions (one built mechanism, four decided) and one surface is enough.** Merge into the plan. Jobs and where each goes: ranking -> the
   plan's one ranker (`ranked-with-rules` is its definition); printing at a put that had no plan -> that put is refused and
   the refusal prints the plan; "the agent says whether each is the same" (`duplicate-decisions`) -> the verdict; the owner's
   overlap read (`overlap-read`) stays: another reader, another time. Without the merge: two rankers, and the contradiction
   "never refuses" against "refuses" stays in two answered decisions.
2. **G3 has three strengths for one job**: per card (reply), whole base (board), none (`ogy answer`, `ogy put` on an
   existing address). One rule: every claim names the fingerprint of what was shown; every command that takes a claim
   takes it the same way.
3. **Seven hashes, one concept.** Not one job done twice: each hashes a different view. The fault is that each view's
   content is listed in code, so one can miss a field (P1, P2). Rule: a showing's fingerprint covers exactly what the
   showing printed.
4. **"This touches that" is said three ways**: a `changes` verdict, a `changes` link, `holds` on an as-today option. They
   compose if the verdict is the act and the link its stored form: same -> refused, nothing stored; changes -> `changes`
   link; apart -> verdict record; as today -> `holds` link. Then `holds` is the fourth verdict's home, not a new mechanism.
5. **Seven rules for bulk replies, one policy.** Each is a signal with a level: taken by `yes`, by `yes all`, or only by
   its own yes. `signal-cards-asked-alone` adds signals at the third level. Keep one table, signal -> level; a kind flag or
   a computed fact adds a row, never a branch in `reply.py`.
6. **Four engines for "outdated"**: agreement hash, `decided_of`, `input` into the build hash, answer times
   (`reason-changed-is-work`); `changed-by-is-shown` would be a fifth. Target: one, the `input` engine kind files already
   declare. This is a direction, not a verdict: `because` is declared `input: none` in `ontology.yml`, and
   `reason-changed-is-work` chose answer times; I did not read the reasons behind either. P6 adds a hard fact: a rule set
   by an answered decision cannot be rewritten by a put on the rule (`not-in-force`). So the decided line of `changes`
   ("the same put rewrites their decided lines and rules") cannot be built as worded: the old rule changes only through
   the old decision, by a new option asked again (`later-answer-changes-an-earlier-set`), which reaches the owner as a card
   needing its own letter. That is the right shape: `not-in-force` is the one-owner guard of G6 and G7.
7. **`plan-predicts-and-binds` does two jobs.** The prediction is an eval instrument and a claim; the must-verdict set
   (shared build site, rare backticked name) is part of what "neighbour" means. Split: the second belongs in the plan's
   definition of required neighbours; the first stays an eval arm until it shows an effect.
8. **`write-plan` folds two jobs into `put --dry-run`**: findings (G1) and neighbours (G4). They compose as two sections of
   one showing; keep, with separate contracts (findings need no claim).
9. **`plan-reads-per-session` is not a guarantee.** It lowers the cost of G4 and adds a failure: ogy would hold a belief
   about a context it cannot see. Moot under "showing" below; digest-only is its fail-safe form.
10. **No mechanism**: (a) G3 for updates and for `ogy answer` (P4); (b) G3 for a decision's options (P1, P2); (c) G4 and G5
    at land: two worktrees each add an entry, merge clean, and no verdict was ever asked between them (read from code; no
    real case searched, so this one is deferred until a pair written on two branches is found); (d) a record of what the
    agent was shown, so a verdict can be checked against it; (e) `said`: only the read-back checks a paraphrase.

## 3. The boundary

| | ogy knows | ogy is told | ogy cannot know |
|---|---|---|---|
| base | every entry at every commit, its fingerprints, link graph | | |
| output | what it printed, if it keeps the showing | | whether it was read, kept or compacted away |
| writer | time and order of writes in one worktree | `where` (agent, session id) | which subagent, what it holds |
| owner | | `said`, the chosen option, the reply line | the owner's words, whether the card was read |
| claims | that a claim exists and names a current fingerprint | same, changes, apart, holds | whether the claim is true |

Contract per command (target; today's gaps marked):

| command | demands | hands back | idempotent | fails safe |
|---|---|---|---|---|
| `review` | nothing | a round: id, cards, fingerprint per card | yes (same base, same id) | a lost round is shown again |
| `put --dry-run` (plan) | a full draft | findings; a showing: id, required neighbours with fingerprints | yes | writes nothing |
| `put`, new entry | a claim per required neighbour fingerprint | what changed, `next`, `do now` | P7: end state equal | whole batch refused |
| `put`, existing entry | the fingerprint seen (gap today) | as above | yes | refused: read again |
| `answer` | the card fingerprint seen (gap today: P4) | what the option set | P7: accepted twice | refused: review again |
| `reply` | a round id | per card: done or kept in the queue | per card | a changed card stays |

A fingerprint on `ogy answer` proves the agent's read is current, not the owner's: in live capture the agent shows the
options in chat and ogy sees none of it. `ogy show <decision>` and `ogy review` hand that fingerprint back; the read-back
stays the owner's check. Only a reply to a round binds the owner's own view.

Patterns:
- **Design by contract** fits: precondition = claims on current fingerprints; postcondition = no new finding; invariant =
  `ogy check`. It is the frame for the table above.
- **Optimistic concurrency** fits best: the fingerprint is the version; `reply` is already compare-and-set. Extend to
  `answer` and `put`.
- **End-to-end argument** fits and sets the budget: only the owner (and a later sweep) can check a judgement. So mechanisms
  between do not try to prove a read; they make noticing cheap and claims checkable later.
- **Defence in depth** fits when each layer fails for a different reason: G1 (form), G4 (noticing), G5 (claim), G7 (owner),
  G10 (sweep). Three rankers in one layer are not depth.
- **Single source of truth**: kind files for form, entries for meaning, Git for history; everything else derived.
- **Mechanism and policy**: the engine ranks, hashes, refuses; kind files say what a neighbour is, what a card shows, what is a signal.
- **Capability token**: fits weakly. A plan id proves ogy issued a plan, not that anyone holds it. Use it to look up what
  was shown, never as permission.
- Rejected. **Event sourcing**: Git is the log, and ogy decided a move records nothing; a second log is a second home.
  **Session state on ogy's side**: a session id outlives the memory it stands for. **Leases or locks on entries**: a
  crashed or compacted agent never releases. **Two-phase commit**: one store. **A similarity threshold as a gate**: no
  score separates true pairs (earlier study). **Proof of reading (quiz)**: measures recall of text, not judgement; keep
  the prediction line as an eval arm only.

## 4. Evolution

Already derived from kind files: fields, links, requirements at put, inputs of the build hash, agreement rules.
The plan needs no declaration for a new kind when defaults hold: required neighbours = same kind by the kind's `sentence`
(a decision: its decided line), the area one line each, the draft's link closure.
Declarations, each one line, only where a default is wrong:
- per kind `neighbours:` (extra signals: shares a build site, shares a rare backticked name);
- per link `input:` (exists) on `changes` and `because`, so "outdated" follows the link with no new code;
- per kind or computed fact `signal:` (the one list `yes all` leaves out).
A question card's fingerprint adds each option's label and `sets` and the sentences set (what `decided_of` already
hashes), not the printed text: `context` and the proposal's `why` are notes and stay outside, as for sentence cards.
Stays code: the ranker, hashing, lock and atomic write, trial apply, the reply grammar, the showing store, the land hook.
`ogy migrate`: a renamed kind or field changes fingerprints; it must restamp the verdict record as it restamps agreements,
or every plan comes back.

## 5. Target: eight concepts

1. **Entry**: meaning, in Git, shaped by kind files.
2. **Fingerprint**: the version of what a reader was shown.
3. **Showing**: what ogy printed to a reader, kept with fingerprints under an id. The review round is one; the plan is the other.
4. **Claim**: what the reader says back about a showing: answer, yes, verdict, holds, paraphrase.
5. **Gate**: the contract of a write; runs at put, at land, in a sweep.
6. **Link**: a claim's stored form (`changes`, `holds`, `because`, `sets`).
7. **Outdated**: derived from links and fingerprints; printed where read; work left.
8. **Signal**: a fact that says a claim deserves the owner's own yes.

Session id: a told fact inside `where`; no concept.

| decision | maps to | verdict |
|---|---|---|
| `write-plan` plan-with-verdicts | 3, 4, 5 | keeps; the plan is a showing with an id, like a round |
| `write-plan` plan-predicts-and-binds | 4; 3 | split: must-verdict set joins the plan's neighbours; prediction is an eval arm |
| `plan-ranks-areas` | 3 | keeps: a section of the plan |
| `plan-verdicts-home` | 4 | keeps; also read by the land gate |
| `put-dry-run` | 5 | keeps: findings section of the plan |
| `question-asked-before`, `duplicate-decisions` | 3 | merge into the plan; "never refuses" must be linked as changed by `write-plan` |
| `new-decision-meets-its-neighbours` changes-link | 6, 7 | changes: the link stays; the rewrite goes through the old decision asked again (P6), not the put |
| `changed-by-is-shown` | 7 | keeps (recommend A), as a case of that engine |
| `status-quo-names-what-holds` | 4, 6 | keeps (recommend A): `holds` is the fourth verdict's stored form |
| `signal-cards-asked-alone` | 8 | keeps (recommend A), as rows of one signal -> level table with the seven built rules |
| `addresses-in-text-resolve`, `unknown-words` | 5 | keep: one check family over declared registries |
| `instructions-one-home` | 1 | keeps |
| `split-the-ontology-area` | data | keeps; no concept |
| `plan-reads-per-session` | none | moot: recommend A (digest only) |
| missing | 2, 5 | question card fingerprint covers options and `sets`; `answer` and `put` on an existing entry take the fingerprint seen (option on `answer-agrees-shown`) |
| missing | 5 | gate at land reads the verdict record (deferred: needs a real two-branch pair) |

Stages:
0. **Seen is current, for the owner.** The question card's fingerprint covers its options' label and `sets`;
   `ogy answer` takes the fingerprint the agent read. Eval: P1, P2, P4 refused, P3 and P5 still refused (today 2 of 5).
1. **Showing for agents, no refusal.** `put --dry-run` prints the plan with an id. Eval: the noticing eval `write-plan`
   already names (15 pairs, 5 outdated rules, zoom), with and without the prediction line.
2. **Claims bind.** Put needs verdicts; updates need the fingerprint seen; verdict record. Eval: replay; count apart verdicts a sweep overturns.
3. **Outdated, shown.** `changes` link, the old decision asked again, `changed-by-is-shown`; one engine only after the two reasons in finding 6 are read. Eval: the 5 outdated rules each print as changed and as work.
4. **One signal list.** Eval: share of answers equal to the proposal on signal cards against the rest (today 323 of 347 overall).
5. **Gate at land.** Eval: a planted pair on two branches.

## Not checked

- Compaction and subagents: reasoned from the owner's account; no session transcript read.
- `later-answer-changes-an-earlier-set` and how `changes` interacts with a proposal in force (does the rewrite fire at put or at the answer).
- Whether `because` can carry an `input` without making every citing entry work on a cosmetic change.
- The merge case (10c): no real pair written on two branches was searched for.
- `duplicate-decisions` and the other decided mechanisms print `built: no line`; "built" in the table is from the task brief and the code read, not from the built record.
- MCP `answer` path: assumed equal to the CLI (`ensure` passed only from `web/answers.py`).
- Ranker recall for kinds other than decision and rule.
- How often an update overwrote a change its writer had not seen: no count possible from Git alone.
