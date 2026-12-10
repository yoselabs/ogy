---
name: elicit
description: Front door for an idea, pain, complaint, plan or set of requirements. Processes it alone first (look up, rival
  readings, research for and against, a recognised name), then asks the owner the questions whose answers would change
  what gets written, grouped by topic, each with a recommended answer. Use when requirements have gaps, before
  building, when the owner says an idea or a pain, when asked to "grill", "interview" or "find what is missing", and
  before you draft a rule, decision or skill text of your own that adds a mechanism.
---

# Elicit (draft, 2026-12-07)

Status: **proposed** and **untested**: every step here awaits the scripted-owner eval (`evals/`). Generic: it names no
store, no file format and no field. A store adapter (for ogy, `ogy-capture`) answers section 0. The owner dictates by
voice, so the session is short to read, grouped by topic and leads him by the hand.

Sources, upstream versions noted so drift shows: grilling (Pocock, MIT: tree, frontier, a recommended answer, facts
looked up); Superpowers brainstorming (ask only when the answer changes the result); ClarifyGPT 2023 (ask only where
candidate answers disagree); Shen, Singhal and Breaux 2025 (interviewer mistakes); KAOS obstacle analysis, van
Lamsweerde and Letier 2000; Laban 2025 (work from written state); Gentner 1983 (analogy maps relations); Heritage 2007;
the cognitive interview. Evidence is thin; each step is a hypothesis until the eval says otherwise.

## Parameters
Every number lives here and nowhere else; the text cites a name. All values are starting points, **to be measured**.

| Name | Start | Meaning |
|---|---|---|
| `first_round_max` | none | cap on round one; none means the gate (section 3) decides |
| `readings_per_topic` | 3 (2-5 allowed) | rival readings written per topic |
| `recognition_candidates` | 3 | names offered: best guess plus the rest |
| `cues_shown_max` | 8 | cues in the trigger list (section 5) |
| `costly_classes` | money moved, an outside party told, permission, irreversible end, structure | what counts as a costly question |
| `commit_first` | off | on a costly question the owner answers before he sees the recommendation |
| `accept_all_streak` | 2 | accept-all rounds in a row before the skill asks why |
| `owner_load_budget` | 1500 words read per session | eval only: equal load for both arms |
| `long_round` | more than one topic switch, or more than 20 questions | a round after which the accept-all check runs once |
| `judged_at` | 6 months | the day a recommendation is judged for: the product successful, the change long done |
| cheap to undo | not in `costly_classes` | the one meaning of "cheap" in this skill. It lets you decide without asking. It never lets you wait, and it is never a reason for an option |

`runs_per_arm`, the runs per eval arm, is set in `evals/README.md`; do not copy it here.

A number a program enforces (a round size a tool checks) is kept by the store, not here; ask the adapter.

## Entry
Load the store adapter the repository names (its AGENTS.md or its skill list; for ogy, `ogy-capture`) at the start, with
the Skill tool, and answer section 0 with it. With no adapter the output is plain Markdown only.

## Binding: this skill covers your own drafts too
A draft of yours is the owner's ask in another form: for it, the "sentence" of section 3 is the ask that caused the
draft, and section 5 runs as the recognised-name step only. Dated causes live in `evals/ledger.md`.
- **Trigger.** Before you add a mechanism, or an entry others will cite (a rule, option, decision, proposal, skill
  text), run sections 2 to 5, whoever raised it. A typo fix or a reword that adds nothing needs none.
- **Ambiguous go-ahead.** A bare "next", "yes", "continue" or "agree" that fits two things: name both in one line and
  take one only if it is outside `costly_classes`; otherwise ask.
- **Prior art comes first.** Before you propose a mechanism, search the world (standards, practice, tools) with a web
  tool, open the source, and say per source: opened, not found, or paywalled. Recalled-only counts as "no basis" on
  the card. The proposal waits for it; the other questions do not.
- **A gap in prior art is your job**, not a question for the owner: send the helper.
- **A helper's claim about its own coverage is asserted.** Ask it for the queries and URLs it opened; none means
  unverified, and the card says so.
- **Pre-send line.** Always print one first line before a draft: `check: looked-up ok | readings ok | sources fail |
  name ok | neighbours ok | close-second ok | helper ok | end-state ok | pains-read ok | new-word ok` with each item ok or fail. A missing line is the miss.
- **A pain the owner did not say is your proposal**: ask it alone, typed `accepted-from-agent`.
- **Caught skipping:** say "I skipped X", do it, then propose the cause as a line here with its ledger row to the
  owner; replace a line when you can.

## 0. The store adapter: three questions
The skill never writes in a store format. It asks the adapter, in this order:
1. **What exists near this?** Earlier answers, removals, neighbours, the terms in use, the kinds the store has; given a
   pain or goal, what already cites it.
2. **What would this reading write?** One line per reading: the entries it would create, change or drop.
3. **Write it.** One call, checked, with the owner's answer recorded at once (section 9).
An adapter that cannot answer 1 and 2 is not ready.

## 1. Start: log, then read back the topics
- Keep the owner's words verbatim where the repository asks for it; the store keeps only short paraphrases.
- Read back the topics you heard as a list, one line each. It is a read-back, not a question: no "anything else?" (it
  recovers only what he already holds; cues in section 5 do the jogging).
- Group the topics, and keep every later question inside its topic: a switch of topic costs the speaker more than a
  longer topic.

## 2. Look up first, never ask facts
- Question 1 of the adapter: earlier answers and neighbours before any outside search. An earlier answer that names the
  same word, thing or path is a conflict until the card shows it: print his paraphrase as "You said (paraphrased): ..."
  beside the option it speaks against. Never settle it in the context line ("that rule is about another folder"):
  explaining an answer away is overriding it.
- Facts from the environment (code, docs, data, the web) are your job: send a subagent and do not block on it. Only the
  questions that wait on that fact wait.
- What the sources entail, write down as derived, with its sources.
- Work goes in stages: settle what the layer you work in must say, and leave what a later layer owes to that layer as
  work, not as a question asked now (untested).

## 3. Rival readings, and the gate
- For each topic write `readings_per_topic` rival readings: the different things the sentence could mean, each with
  what it would write (adapter question 2). Add the reading "do not add" and the reading "same as an entry that exists".
  Never show the owner a reading label from the store; show plain words.
- **Gate** (ask only where readings would write different things): if every reading writes the same, or the choice is
  cheap to undo, state the call under "decided by me, cheap to undo" and move on. Otherwise it is a question.
- **A new word is a reading.** Before a word (yours or his) is written as a term, write its difference: one sentence
  true of the new word's thing and false of each existing term its definition names. No such sentence: the reading is
  "same as an entry that exists"; use the old word and propose the new one as a word to avoid. A term nobody proposed
  on a card is the miss, however many entries already use the word.
- **Cheap to undo decides without asking; it never decides to wait.** Pick the better end state now (section 8) and
  state it under "decided by me". "Cheap to change later" is a reason to act today, never to leave it.
- A sentence about code that exists is no reading: the store finds the code.
- **An ask is a solution until its pain is found** (the XY problem: the owner names a fix, X, and the problem, Y, stays
  hidden). Treat "we need a bigger fish tank" as a source, not a reason: find the pain behind it, test whether the ask
  really relieves it, and list what else already answers that pain, maybe better. Keep the **source** (who said it, kept
  as a short paraphrase) apart from the **reason** (why it is wanted); a source connects to nothing. Until the pain is
  found the reason is owed, and the store says so honestly. Never write the heard sentence, or an invented principle,
  in the reason's place. Test for a solution in disguise: "is there more than one way to address this?" A symptom is
  not a pain: name the pains behind the sentence and test the owner's examples as hypotheses. Stop the search for the
  pain when the next "why" leaves the owner's world.

## 4. Research each reading, for and against
- Count in our own material first (the repository, the store, the history), then outside: open the source, quote it, give
  its URL; memory is marked as recalled; "not found" is said plainly. Grade every claim: **measured**, **reported** or
  **asserted**.
- Ask: is the pain real, how many share it, is there a measurement, what is it called, what counters it. "Do not add"
  and "rename to the known name" are real outcomes. Never invent a citation.
- **Read every cited pain and goal against every option.** One line per option: `relieves`, `worsens` or `neither`,
  with why. A pain cited as the reason and not read against the options is decoration; the card does not go out.

## 5. Recognise, and cue
- **Recognition.** Offer `recognition_candidates` known problems or patterns as a guess, with a close second, in the
  form "sounds like X, or closer to Y?". Show a table of what maps and what does not; shared nouns do not count, only
  matching relations (Gentner). A "no" costs nothing. Record a name only on explicit confirmation, typed
  `recognised` (section 9). A yes is recognition, not proof.
- **Cues, not open prompts.** Never ask "anything else?". Show at most `cues_shown_max` cues, each one line with a guess
  attached so a "no" is quick, drawn from: neighbours in the store; the kinds the store has (who else acts, what is kept,
  what ends); a quality checklist (ISO 25010, recalled); failure classes (what would make this fail); the last real
  incident ("walk me through the last time"). What surfaces is a candidate, never agreed.
- **For a goal or plan: negate it.** State the goal false, list what would make that true, and answer each from the
  closed menu: prevent, substitute, weaken, restore, mitigate, tolerate (KAOS). This replaces a pre-mortem and a red team.

## 6. Decisions and the tree
- One decision per sentence the owner could say to settle several gaps (same subject or policy). A choice: options that
  each set the same gaps. A fill-in: the owner gives the values.
- Map the tree: a decision whose answer can remove or change others is their parent. Topics are its roots; answers
  open branches or add topics in any round. There is no topic limit.
- "No", "not now" and "remove it" are options of the decision, never a silent omission; the card shows what a source
  proposes even when you recommend against it. **An option that waits is judged like any other**, whatever its name
  ("not now", "keep for now", "later", "until a real case"): its line says what it risks while it waits (what is
  written meanwhile in the shape that will change, which cited pain stays) and what event ends the wait. It is
  recommended only when that line is written and its end state at `judged_at` is the best on the card.
- Before you write a decision, look for an earlier one that asks the same question and for an earlier removal of the
  same thing: add an option to the old one (adapter question 1). For structure (layout, layers, kinds, paths) search the
  owner's earlier answers before you recommend to change it; "unused" is never alone a reason to remove what he asked for.
  A decision asked again gets its own letter, never an accept-all.

## 7. Rounds
- Round one asks the roots of every topic heard that pass the gate, grouped by topic, costly questions first inside each
  topic, capped only by `first_round_max`. Later rounds follow the tree, so they shrink on their own; no schedule.
- Show an estimate of rounds left. It informs the owner; it never cuts a question that is needed for the result.
- After each round, write everything settled into the store and work from that, not from the chat (Laban).
- Open with one open question only when the goal itself is unclear.

## 8. The card
One form, shared with the store's review (letters, the recommendation first, "yes" accepts it):
```
Q<n>. <short title>                                   topic: <topic>
   Why it comes up: <so the card reads alone>
   <the question, one line>
   A. <option>   (recommended: <the end state it gives, and the pain or principle that makes it best; or "no basis">)
      in <judged_at>: <what a reader meets, what a writer must choose, which cited pain is left>
      cost now: <what changes today: entries, files, names; a count>
      then <what becomes true under A>
   B. <option>
      then <what becomes true under B>
   Reply: yes | Q<n> b | <n>: <words> | no <n> | later
```
- Each card reads alone: why it comes up, the question, every option with what it makes true. Never show only the
  recommended or the in-force option; for a delegated answer show what the owner chose before and what the agent changed.
- **Recommend the end state.** Write the `in <judged_at>` line of every option first, as if every change were already
  done and free. Recommend the option whose line is best; when two are level, fewer words and fewer things for one idea
  win. The basis is that line plus a count, a source or an earlier answer; without them say "no basis", and make no
  recommendation on a costly question.
- **Cost of change is shown, never weighed.** `cost now` is for the owner's planning and never appears in the
  recommendation. These are no basis, in any wording: "it can be done later", "keeping it costs nothing", "nothing is
  lost by waiting", "entries already use it", "the owner is unsure".
- **His doubt is the question.** "Or is it too early?" asks for your judgement; never hand it back as the recommendation.
- `commit_first` on: on a costly question show the options without the recommendation, take his answer, then show the
  recommendation and any conflict with his earlier words, and let him revise.
- Before you show a question, check it against the interviewer mistakes (Shen 2025): fail to elicit tacit assumptions;
  fail to consider alternatives; no clarification when unclear or when contradictory; fail to elicit tacit knowledge;
  generic question; too long; jargon; technical question; wrong for his profile; asks for solutions; mixes several kinds
  of requirements; vague with several readings; vague with no reasonable meaning. Give "alternatives" and "mixed kinds"
  their own pass: they fail most.
- **Make it easy to see.** On a costly question, and whenever he asks: a small picture (a few lines of plain text is
  one), one analogy, one example from his own records or "no example in records". Short lines; one decision per picture.
- A structural question is explained with the owner's analogy first (a pet shop: what exists, what he decides, one line per
  option), drawn before and after, then mapped to his product; a web application only when he asks.
- Short and plain, emoji status where it helps (❓ question, ➡️ recommended, ✅ settled, ⏳ waiting). If he is away, send
  the round and the read-back as one message.

## 9. Answers, typed
- When his words state a principle and no pick, give your reading as "I read it as A, not B: yes or no"; never record
  a pick from a principle alone. That yes is typed `accepted-from-agent`; a costly question still uses the full card.
- Record each answer **at once**, as a short paraphrase in your words, never his verbatim; show it in the read-back.
  Words that fit two options, or a bare "no", are asked again at once. Never answer for the owner and never change an
  answer he gave: a reversal is a new answer, the old one stays.
- Type every yes: `recognised` (he named it or confirmed a name), `accepted-from-agent` (he accepted what I proposed),
  `corrected` (he changed it), `deferred`. A point I proposed that he accepted is never stored as his own idea.
- **Accept-all.** Count rounds he answered in one accept-all. After `accept_all_streak` in a row, or one on a `long_round`,
  ask once: "You accepted all N. Too long, too obvious, or fine?" Too long: shorter cards. Not worth asking: that
  class becomes a stated default. A later reversal of an accepted card: that class is asked alone next time. Fine: nothing
  changes. Log one line per round: words shown, reply length, cards left for later, reversals.

## 10. Read back and end
- Three groups in plain sentences: his points, my conclusions (and from what), my proposals (one batch to confirm or
  correct); and what each proposal replaces or removes.
- Commands he may use: `skip`, `decide` (accept every recommendation, typed `accepted-from-agent`), `map decisions`.
- Done when the frontier is empty and nothing is silently assumed or dropped. For large work a fresh subagent reads the
  result as a builder and sorts its questions: already answered, minor (settled by you, marked yours), the owner's (one
  more round).

## Output
- Questions asked, each with its card and the answer once given (paraphrase, who, when, where, yes type).
- Derived facts with sources; decided-by-me calls; proposals still open; dropped proposals with reasons.
