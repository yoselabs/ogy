# v1 leftover verdicts, groups B and C (2026-12-19)

Input: the read-only list of v1 leftover decisions (group B: 14 "keep and repair the citation", group C: 41 "unsure").
Judged by Fable against the v3 code at `origin/main` bfc40a02. Nothing here is written to the knowledge base: every
verdict is a proposal, and only the owner answers.

Counts: **withdraw 29, keep 23, ask the owner 3** (55 entries).

## How each verdict was reached

The owner's answered rulings name the classes; sorting each entry into one is Fable's proposal. `twins-keep-one` names seven sets: the other "withdraw (copy)" rows extend it to the same kind of pair and are a proposal, not something the owner ruled.

Of the 29 withdrawals, 8 can be written today; 9 wait for the mechanism ("set by" or "sets"), 5 leave a broken line in a grant, 6 need another entry repointed or withdrawn with them, and 1 is to try.

- **keep, built**: v3 code does what the entry says. The dead `src` should point at the symbol named. Every symbol
  below was opened, not only searched for.
- **keep, unbuilt**: the thing the entry is about still exists in v3 and the rule is still wanted, but no code does it.
  It stays live as an unproven claim (`decision/unbuilt-rules-stay-marked`); symbol "none (unbuilt)".
- **withdraw**: the thing the entry is about is gone in v3 (review rounds, yes all, `ogy init`, the inputs file, kind
  files, layers, goals, the `at` stamp), per `decision/v1-leftover-answers-withdrawn`.
- **withdraw (copy)**: the entry is the keep-or-drop rule that an answered question sets, or repeats another question:
  two entries for one fact (`decision/twins-keep-one`). The question stays and takes over the `src`.
- **ask the owner**: v3 does something different from what the owner answered, and both are defensible.

"Blocked by" says what stops the write today. "set by X" means `ogy put` refuses the withdrawal (R3, R1) until the
mechanism proposed in `decision/withdraw-a-rule-an-answer-set` exists. "cited by X" means X must get another reason in
the same batch.

No `src` is repaired in this change: repairing a `src` through `ogy put` reopens answered cards (friction ledger 114).

## Group B (the list said: keep, repair the citation)

| id | what it claims | verdict | why | v3 symbol if kept | blocked by |
|---|---|---|---|---|---|
| claim-names-what-was-shown | A write names the fingerprint of what its writer saw and is refused when that changed | withdraw (copy) | Built in v3, but it is the rule copy of the question `claims-name-what-was-shown`; the question keeps the fact | on the question: `src/ogy/inspections.py#check_inspection` (put), `src/ogy/receipts.py#reviewed_under_lock` (answer `--seen`) | set by claims-name-what-was-shown |
| remove-needs-a-reason | Removing an entry always needs a reason | keep, built | Same rule, new verb: a `withdraw` member without a reason is refused. Wording still says `ogy remove --why` and `dropped` | `src/ogy/mutations.py#operation_patch` | none |
| who-may-say-yes | Only a human confirms; an agent answers only under a grant the owner gave | keep, built | v3 refuses an agent answer without a delegated grant | `src/ogy/authority.py#authority`, `src/ogy/speaker.py#validate_owner_delegation` | none |
| write-is-put-back-on-a-new-error | A write that adds a finding is refused and every file is put back; a waiting term is no reason to refuse | keep, built | Near its question `write-refuses-any-new-finding`, but nothing sets it and it alone says "puts every file back" and the waiting-term exception | `src/ogy/writer.py#save_batch` | none |
| no-why-command | ogy has no `why` command; `find` and `show` answer it | keep, built | A recorded "no" that is still true: v3 has seven verbs and no `why` | `src/ogy/cli.py#COMMANDS` | none |
| one-write-path | `ogy put` is the one command that creates and updates entries | keep, built | True in v3 | `src/ogy/cli_put.py#invoke`, `src/ogy/writer.py#save_batch` | none |
| agents-edit-only-through-ogy | An agent changes the knowledge base only through ogy | withdraw (copy) | Rule copy of the question `edits-only-through-ogy`. No v3 code enforces it (the v1 deny hook is gone); AGENTS.md says it | on the question: none (unbuilt) | set by edits-only-through-ogy |
| card-prints-delegates | A review card prints what each option lets the agent answer | keep, built | v3 cards print each option's `delegates` under it | `src/ogy/review_metadata.py#metadata_lines`, called per option in `src/ogy/review_cards.py` | none |
| review-all-fills-the-round | `ogy review --all` fills the field `everything` of the saved review round | withdraw | v3 has no review round, no `everything` field and no bare yes; `--all` now only means "include settled questions" | | none |
| one-copy-of-the-base | One reader module plus a test that the CLI and MCP show the same | keep, half built | Written for v3. The parity test exists; the import contract for one reader is not in `pyproject.toml` | `tests/test_mcp_v3.py#test_show_answers_like_the_cli`; reader contract: none (unbuilt) | none |
| kind-example | An agent sees the shape of an entry from one printed example | keep, built | `ogy show --view schema <kind>` prints one. Wording still says `ogy kinds` | `src/ogy/kind_example.py#example_text` | none |
| v3-starter-card | An owner sentence becomes one ordinary decision whose options are its readings | keep, built | It is the v3 rule itself; skill text, no code | `skills/ogy-capture/SKILL.md` section 4 | none |
| problems-found-get-a-guard | Each problem found is a pain plus one decision asking what guard prevents it | keep, built | Live rule, 11 entries cite it | `src/ogy/guards.py#check_guards` | none |
| rigid-where-checked | A fact a check reads is a field or link; a fact only a reader needs is text | keep | Principle, 10 entries cite it. The chosen option's label still names `ogy init` | none (a principle) | none |

## Group C (the list said: unsure)

| id | what it claims | verdict | why | v3 symbol if kept | blocked by |
|---|---|---|---|---|---|
| code-citation-pattern | A code citation may be an ast-grep pattern, looked up in every language | **ask the owner** | The owner chose ast-grep ("performance is key"). v3 built something else: `src: path#symbol`, read by Python's own parser and Markdown headings, no ast-grep | today: `src/ogy/src_inspection.py#python_symbols` | none |
| related-cards-side-by-side | Two related waiting cards name each other and sit together in a round | withdraw | Rounds, numbered cards, the `changes` link and yes all are gone | | none |
| dates-and-round-ids-in-text | A date typed beside an answer, and any round id, is refused in text | withdraw (copy) | The typed-facts check and round ids are gone; also the rule copy of `note-facts-and-record-facts` | | set by note-facts-and-record-facts |
| decision-names-its-reasons | A new decision without a reason is refused; old ones are work | keep, built | Built in v3. Wording still says "`ogy work` row" | `src/ogy/put_refusals.py#reasonless_creations`, `src/ogy/reasons.py#check_reasons` | none |
| rule-decision-runs-its-check | A decision that sets a rule is held out of review until the rule is built | withdraw | v3 has no "built line" and holds nothing back; `decision/claims-name-their-proof` (C7c) does the job after the answer | | named in the text of context-names-entries |
| starter-card-reason | A decision that only heard a sentence may carry a reason "unknown" that waits | withdraw | v3 has no waiting reason: a put without a reason is refused and "unknown" is a hole. `v3-starter-card` and `decision-names-its-reasons` cover it | | cited by pain-owes-rival-answers |
| term-use-is-computed | A term keeps no sources; where it is used is computed; an unused term is an error | withdraw (copy) | Rule copy of the question `term-sources`. In v3 a term has no sources field; no check finds an unused term | on the question: none (unbuilt) | set by term-sources |
| kb-is-docs-kb | The knowledge base is always `docs/kb` | withdraw | The owner answered drop; nothing sets it and nothing cites it | | none |
| workflow-start-is-computed | No workflow declares who starts it; one nothing starts is an error | withdraw (copy) | Named in `twins-keep-one`; its own answer is drop while the question `trigger-computed` holds the fact, which v3 does build | on the question: `src/ogy/graph.py#starts`, `src/ogy/flows.py#check_flow` | set by trigger-computed |
| new-field-declared-and-linted | An option that adds a field declares it and the put lints it | withdraw | v3 has no kind files and no `declares`; fields live in code (`schema.py`) | | none |
| notes-hold-measurements | The number check skips numbers in a context or a `why` | withdraw (copy) | No number check in v3; also the rule copy of `note-facts-and-record-facts` | | set by note-facts-and-record-facts |
| option-effects-declared | Every reader takes the list of meaningful fields from one declaration, not its own list | keep, unbuilt | Still wanted: v3 keeps a hand list (`NOT_THE_QUESTION` in `review_history.py`), and that list caused friction 111 and 114. Wording says "kind file" | none (unbuilt); the one declaration is `src/ogy/schema.py#fields_of` | none |
| option-names-no-sibling | An option label that names another option by id is refused | keep, unbuilt | One of the unbuilt rules the owner ruled stay marked | none (unbuilt) | none |
| options-set-different-values | Two options of one decision may not set the same values | keep, half built | v3 hints at options that are not distinct (C8a); it does not refuse, and does not compare `delegates` | `src/ogy/choices.py#choice_hints` | none |
| owner-words-cite-a-record | A put prints each sentence claiming "the owner said" with no record behind it | withdraw | The inputs file and the `context` field are gone; v3 keeps owner words only as `heard` and `--said` | | none |
| proposed-word-blocks-its-change | A proposed new word blocks only the change that adds it | **ask the owner** | v3 blocks nothing: a term awaiting the owner's yes is "waiting", never an error. The owner answered "blocks its change" | none (unbuilt) | none |
| put-tries-changed-options | A put tries only the options it adds or changes | keep, unbuilt | v3 tries every option of an unanswered decision; the owner asked for "only what it changes" (same class as friction 84) | none (unbuilt); today `src/ogy/candidates.py#option_snapshot` | none |
| answered-sets-change-by-answer | A chosen option's `sets` change only by a new answer | withdraw (copy) | Its own answer is drop; rule copy of the question `set-edited-with-no-answer` | | set by set-edited-with-no-answer |
| set-edited-with-no-answer | Editing what an answer set, with no new answer, is refused | keep, built | This is v3's R3 refusal. Wording still says `ogy check --base` | `src/ogy/protection.py#check_history` | none (it sets the entry above) |
| reason-is-owed | Only a goal owes a reason; the rest inherit it | withdraw | No goal kind and no `ogy work`; v3 does the opposite (every decision, parameter and flow owes one), which `decision-names-its-reasons` records | | named in the text of reason-at-write and workflow-owes-capability |
| citations-outside-python | A build outside Python cites its decision by text in a file listed in `ogy.yml` | withdraw | v3 turned the arrow round: the entry cites the code with `src`; no `ogy.yml`, no "decision <address>" text | | named by fable-decides-citations (withdrawn with it) |
| confirm-hedged-answers | A hedged answer is in force like any other | keep, built | Still true: an answer with `--note` takes effect and the read-back counts it. Wording still says `ogy dropped` | `src/ogy/show_readback.py#readback_view` | none |
| delegated-reason | A delegated answer counts as a goal's reason | withdraw | No goal kind | | none |
| rule-triage-delegation | One-off: the agent may re-answer named rules without their rule | withdraw | Done; its v3 option grants nothing and no answer rests on it | | not refused (tried in preview on fable-decides-minds), but leaves a broken line (C1) in the grant of delegation-cards-answered-by-agent |
| language-rule-triage-delegation | One-off: the same for five language decisions | withdraw | Done; grants nothing | | same grant, not tried |
| fable-decides-citations | One-off: Fable decides `citations-outside-python` | withdraw | Done; grants nothing; its subject is withdrawn above | | same grant, not tried |
| fable-decides-minds | One-off: Fable decides `made-for-minds` | withdraw | Done; grants nothing | | same grant, not tried |
| judgement-delegation | One-off: the coordinator decided five named decisions | withdraw | Done; grants nothing | | same grant, not tried |
| shared-used-by-one | `ogy check` reports a shared entry that only one area uses | keep, unbuilt | The `shared` area exists in v3; no check reads it. Wording says `ogy move` (now a `move` member) | none (unbuilt) | none |
| rows-are-a-family | Choice, case and timeout are named once as a set | withdraw | Those three kinds are gone; a v3 flow has steps and outcomes | | none |
| consumers-log-problems-too | The capture skill tells consumers to log each problem as a pain with a guard | keep, built | The skill line exists. One reason (`what-a-new-kb-starts-with`) and the words `ogy init` go | `skills/ogy-capture/SKILL.md` section 2 | none |
| pain-kind | A pain is its own kind, one sentence | keep, built | v3 has the kind. Wording still says "never yes all" | `src/ogy/schema.py` (kind `pain`) | none |
| what-a-new-kb-starts-with | `ogy init` seeds the two actors and no principle | withdraw | No `ogy init` in v3 and nothing seeds a new base; if a starter returns it is a new proposal | | cited by consumers-log-problems-too |
| service-owner | Which process is the one ogy service of a worktree | withdraw | The owner answered retired; the parameter it set is already gone | | to try: its options still name the removed parameter |
| moving-entries | A move keeps the kind and id and is never a removal | **ask the owner** | The one to keep of its set, but its answer says a move "keeps the id" and "records nothing", while v3 (PR 264) renames an id by move and writes one move event | `src/ogy/renames.py#move_events`, `src/ogy/history_moves.py#move_aliases` | none |
| id-is-permanent | An id changes only through a move | withdraw (copy) | Rule copy of the question `permanent-ids` | | set by permanent-ids |
| permanent-ids | Can an id change? Only by a move | withdraw (copy) | Second question of the same set in `twins-keep-one`; goes once `moving-entries` carries the id sentence | | sets id-is-permanent; waits for moving-entries |
| re-ask-conditions | Four conditions on re-asking an answered decision by a dated proposal | withdraw | No `at` stamp, no re-ask card, no yes all; in v3 a new answer names what it replaces | | none |
| smaller-next-step | No new kinds for environments, permissions or SLOs yet | keep | A recorded "no" that still holds; no code to cite | none (a "no") | none |
| read-alike | No new principle; sharpen `intuitive-for-ai` instead | keep | Constitution ruling, cited by `wording-standard`; no code to cite | none (a principle ruling) | none |
| a-layer-commits-alone | The product layer may be committed before its software | withdraw | v3 has no layers, no handler rules and no `ogy work`; missing parts are already "work left, not errors" | | cited by checks-fault-landing-work |

## The three for the owner

- **code-citation-pattern**: you chose ast-grep patterns for code citations; v3 cites `path#symbol` and reads Python and
  Markdown only. Keep the ast-grep answer as a thing to build, or accept what v3 does?
- **proposed-word-blocks-its-change**: you chose that a proposed word blocks the change that adds it; in v3 a waiting
  word blocks nothing. Build the block, or accept that it only waits?
- **moving-entries**: your answer says a move keeps the id and records nothing; v3 can rename an id by a move and writes
  one move event. Reword this one so it carries both facts (then `permanent-ids`, `id-is-permanent`,
  `move-keeps-history` and `rename-is-a-move` can go), or keep two questions?

## What else this found

- 43 live keep-or-drop rules are set by an answered question, not only the seven sets named in `twins-keep-one`.
  The 9 rows here that wait for the mechanism are part of them.
- The five one-off delegation cards can be withdrawn (a preview of one was valid), but each leaves a broken line (C1)
  in the `delegates` of an answered grant. Removing that line from the answered option was not tried. The proposed
  mechanism leaves that case out on purpose.
- `note-facts-and-record-facts` and `delegation-cards-answered-by-agent` are not in the list but stand behind
  withdrawn rows; they need their own verdict.
