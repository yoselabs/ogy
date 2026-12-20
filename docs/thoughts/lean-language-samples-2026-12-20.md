# Lean language: 20 samples, before and after (2026-12-20)

Owner, 2026-12-20: agree one lean language for how ogy words decisions and every other entry. Rules proposed as waiting
decisions (`decision/lean-language` and the five it points to). Nothing here is answered; the "after" column shows what the
rules would produce, so the owner can judge them on real text.

## What is measured today (docs/kb, 458 decisions, 1378 option labels)

| Field | Median words | Over 40 words | Contains a backtick |
|---|---|---|---|
| decision question (`says`) | 23 | 57 | 91 of 458 |
| option `label` | 15 | 79 | 296 of 1378 |
| proposal `why` | 21 | 65 | 57 of 458 |

- 31 decisions put a second text into the question after "— Merged rule:" or "— Merged principle:". The question and the rule
  it sets are one field, so a card opens with 150 words.
- Already answered, and kept: `decision/wording-standard` (fewest words, any reader reads alike), `decision/word-limits-on-write`
  (`said`, `note`, `heard` under 25 words; question and label under 40, refused on a touched entry),
  `decision/option-names-no-sibling`, `decision/label-matches-effect`. The lean rules sharpen these; none repeats them.

## The 20 samples

Each "after" keeps the meaning of the headline. The detail it drops is not lost: it stays on the rule entry the option
sets and prints under "Details" on the card (`decision/lean-card-headline-first`).

| # | Where | Before (abridged) | After |
|---|---|---|---|
| 1 | `task-follows-its-work` question, 164 words | When a task's work item is gone, `just tasks --apply` closes the task. Before closing, it prints the task's text for the entry as it now stands: the text `product/inspection/rule/task-text-carries-the-work` names, without the statuses, … | Should the sync close a task when its work item is gone, and rewrite it first from the entry as it now stands? |
| 2 | `moved-citation-found` question, 154 words | When the code a citation names moves, does ogy find the new place itself from hashes and the commit kept in the knowledge base, and does the agent learn of it right after the edit that moved it? — Merged rule: Each code citation keeps a hash of its body, a hash of its context … | When code moves, should ogy find its new place and tell the agent right away? |
| 3 | `dependency-declared-name` question, 114 words | What makes two dependency entries the same dependency, and where does its version live: the name the manifest declares with the version read there, the name with a written version, one entry per package, or as today? — Merged rule: … | What names a dependency, and where does its version live? |
| 4 | `second-model-reads` question, 103 words | Checks cannot tell whether a reason holds or an answer was reversed. Is a waiting decision that asks again, delegates or sets a rule read once by another model before it enters a review round? — Merged rule: … | Should a second model read a risky decision before the owner sees it? |
| 5 | `withdraw-a-rule-an-answer-set` option, 235 words | A `withdraw` member may name the question that sets the rule: `{address: decision/<rule>, withdraw: {reason, set_by: decision/<question>}}`, with the `seen` of both. In one write ogy removes the rule, removes its address from the `sets` of every option of that question … | Withdraw the rule and keep the owner's answer in force. |
| 6 | `re-ask-conditions` option `all-four`, 113 words | All four, widened: (1) ogy stamps `at` itself on every proposal written to an answered decision … (2) a proposal is never dated later than now … (3) a re-ask card is answered only by its own letter … | Take all four conditions. |
| 7 | `rules-need-a-check` option `proof-or-decision`, 106 words | A rule stays when a test can prove it and no kind file already declares it: it is linked with `satisfies` from the handler or interface whose behaviour it states, or stands for the whole product with its proof … | Keep a rule only if a test proves it. |
| 8 | `deterministic-first` question | Does the constitution gain the principle that what a program can compute, check or render is done by the program, and does it take the place of `constitution/principle/missing-is-computed`? — Merged principle: … | Should a program do whatever a program can do? |
| 9 | `deterministic-first` option `one-principle` | One principle deterministic-first with the sentence above; `constitution/principle/missing-is-computed` is removed with this decision as its reason | Yes, as one principle; it replaces the old one. |
| 10 | `label-matches-effect` option `null-names-address` | `ogy put` refuses an option whose `sets` null an address unless its label contains that address id (a string match in the put validation of `src/ogy/mutations.py`, tested in `tests/test_v3_put_null_label.py`); the review card already prints what each option removes (decision/removal-cost-on-card) | A label must name the entry its option removes; `ogy put` refuses it otherwise. |
| 11 | `label-matches-effect` `why` | A string match is the one part a program can compute exactly; verbs in prose have no table that holds, so verb-vs-effect would pass wrong labels and refuse right ones. Close second: both. Prior art not searched; recalled only. | A program can match a name exactly; it cannot judge a verb. |
| 12 | `put-tries-changed-options` question, 95 words | When a put changes a decision, which of its options are tried as if chosen: every option but the one in force, or only those the put adds or changes? — Merged rule: … | When a put changes a decision, which options does it test? |
| 13 | `option-effects-declared` question, 91 words | Each reader of an option picks by hand which of its fields to read, so a field with an effect, such as `delegates`, hides from some of them. Are those fields declared once and read from that list? — Merged rule: … | Should the fields that change what an option does be listed once? |
| 14 | `option-names-no-sibling` question | A label such as "As `agent-judges`, and ..." makes the owner look up another option. Is a label or decided line naming another option of its decision by id refused? — Merged rule: … | Should a label that names another option be refused? |
| 15 | `wording-standard` option `every-reader` | Sharpen `constitution/principle/intuitive-for-ai` further: people and models of any vendor read each entry the same, in the fewest words that keep one reading. Entries are rewritten when next touched. | Make the principle say: every reader gets one meaning, in the fewest words. |
| 16 | `word-limits-on-write` option `paraphrases-and-questions` | `said`, `note` and `heard` under 25 words; a written or changed question or option label under 40. A decision touched for any reason is shortened then. | Cap paraphrases at 25 words and labels at 40; shorten a decision when it is touched. |
| 17 | term `entry` (40 words) | What the product keeps of an entry: its sentence, its sources and whether the owner agreed to the sentence now on it, computed. — Merged term: One item of a kind with a permanent id; one file may hold many. | One item of a kind, with a permanent id. |
| 18 | pain `reads-take-minutes` | `ogy show`, `ogy check` and `ogy answer` take minutes because each call reloads the whole base, which makes every owner interaction slow (bead ogy-gdoa6). | Every `ogy` call takes minutes, because each one reloads the whole base. |
| 19 | flow `remove-entry` (45 words) | An agent removes an entry with a reason; ogy records it in the removed ledger when the base commit had it, ogy init starts with it, a person agreed to it, or it is an answered decision or an option of one, then deletes it. | An agent removes an entry with a reason; ogy logs the removal when needed, then deletes it. |
| 20 | area `capture` (52 words) | How the owner's words, documents and code become entries: what the owner said kept as short paraphrases on answers and agreements, one checked write, and answers given live or under a delegation. Not here: asking the owner and applying the reply: review; … | How the owner's words, documents and code become entries. Not here: review, removal, language. |

## What the samples show

1. **Two texts in one field.** The question and the rule it sets sit in one `says` (rows 1 to 4, 8, 12 to 14). The question stays;
   the rule lives on the entry the option sets.
2. **Ids and code in the headline.** Rows 5, 9, 10, 15: an address, a JSON shape or a file path before the plain point.
3. **A list where one verb would do.** Rows 6, 7, 16: a label that restates what the options below it say.
4. **Reasons that argue with themselves.** Row 11: "Close second", "Prior art not searched" belong in the proposal's `heard`
   or a note, not the `why` the owner reads on the card.
5. **Bead and process ids in a pain.** Row 18: the pain says what hurts; the bead is a link.
6. **Short already works.** `card-says-what-it-rests-on` ("Does a review card print where its sentence came from, what it
   rests on and who agreed?") is one sentence, no id. That is the target.

## Not yet seen

The printed card (`ogy review`) and the read-back were not run for this document; reading them takes minutes on this base. The
rules are written against the fields, not against the card layout.
