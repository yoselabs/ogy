## 1. Misreadings, ranked by consequence

| Rank | Entry | What I read → what the evidence says |
|---|---|---|
| 1 | `software/ontology/decision/goal-realized-by-capability` | I would attribute the latest answer to the owner because it has no `delegated` link. Its `said` line describes a judgment delegated to Fable. The previous answer includes the link. The records disagree about authority, and I cannot establish who actually answered. `software/ontology/decision/who-answered-computed` |
| 2 | `product/capture/interface/answer` | The complete-looking `invoked_as` tells me I can record a choice with the decision, option, paraphrase and session. It omits `--seen`. The answered contract requires the fingerprint the owner saw, including the options and what they set, so a changed choice is refused. `software/ontology/decision/claims-name-what-was-shown` |
| 3 | `product/review/decision/ai-sentence-yes` | The chosen label says a bare yes covers “src sentences,” which includes documents. The same option’s `decided` and the owner’s `said` both specify **code**. A reader following the label could count a document-derived sentence as agreed. `product/shared/term/src` |
| 4 | `product/review/entity/decision/state/question-waiting` | “The proposal is built” tells me to apply the whole proposal, including a deletion. Additions can proceed, but removals and unset links wait for an answer. The missing distinction is what the proposal *does*. `software/ontology/decision/removal-waits-for-the-answer` |
| 5 | `product/removal/workflow/remove-entry/end/removed` | “Otherwise none” tells me to discard the record of an agreed, unlanded entry unless it came from `init`. The answered decision keeps that record. The workflow’s success branch gives a third reading by unconditionally creating a removed item. `product/removal/decision/what-a-removal-records` · `product/removal/workflow/remove-entry/step/check/case/otherwise` |
| 6 | `product/capture/rule/no-stored-words` | “No quotes” tells me that answer notes also paraphrase. One stored note instead introduces an owner phrase with “Said as” and quotation marks. The discrepancy is visible in the record itself. `product/inspection/decision/answer-drawer` |
| 7 | `software/storage/rule/id-is-permanent` | “Permanent” tells me that changing an ID would break identity. Another rule expressly permits a same-kind move to a new ID and rewrites references. The proposed reconciliation still awaits an answer. `software/storage/rule/rename-is-a-move` · `software/storage/decision/permanent-ids` |
| 8 | `product/capture/decision/from-pain-to-built` | Given “customers cannot finish checkout,” the chosen option tells me to write a pain first. The later starter-card answer tells me to write a decision about how to read that sentence. “Nothing has to come first” changes the first action. `product/inspection/decision/starter-card` |
| 9 | `software/ontology/rule/proposal-sets` | The example tells an author to put `sets` directly on a proposal that chooses no option. The shipped kind requires `chose` and explicitly drops `sets`. `software/ontology/decision/unused-values` · `src/ogy/ontologies/software/kinds/proposal.yml:13` and `:17` |
| 10 | `software/mcp/rule/mcp-is-the-ogy-mcp-command` | “Each CLI command is a tool” makes me expect `serve` in an MCP client. The companion rule excludes `init`, `mcp`, `hook` and `serve`. `software/mcp/rule/init-and-mcp-are-no-tools` |

## 2. Duplicates and contradictions

- `product/review/decision/accept-all-skips-new-ai-entries` ↔ `product/review/decision/ai-sentence-yes` — For an ordinary unsourced AI entry, the older answer requires its own number. The later answer accepts `yes all`. The repair in the older decision is still a proposal.
- `product/inspection/decision/later-sentence` ↔ `product/inspection/decision/detail-sentence` — “Every later sentence” needs a starter card or new option. The later answer exempts a detail inside an agreed goal. Here too, the older decision’s reconciliation is only proposed.
- `software/ontology/decision/goal-realized-by-capability` ↔ `software/ontology/decision/goal-status-word` — Two chosen lines give the same undelivered goal different work statuses, `unused` and `no-capability`.
- `product/review/decision/one-card-per-parent` ↔ `product/review/rule/one-card-per-parent` — The chosen label, its `decided` line and the rule all repeat that one yes covers a workflow or entity and its listed parts. None identifies the behavior that applies that yes.

## 3. Missing or wrong connections

- `product/capture/capability/store-words`, `product/capture/capability/answer-under-delegation` and `product/inspection/capability/see-what-limits-the-product` lack `realizes`. The strongest inferred target is `product/inspection/goal/understand-recorded-product` for the last one. The owner chose a common inspection goal in `product/inspection/decision/inspection-outcome`.
- `product/review/rule/one-card-per-parent` has no incoming `satisfies` or proof. Its decision records who chose it. The likely places to trace its two duties are `product/review/interface/review` for displaying the parts and `product/review/workflow/review-and-reply/step/apply` for agreeing them. Those targets are inferred.
- `product/capture/rule/agent-hooks-print-what-is-owed` points `constrains` at `product/capture/entity/entry`. Its sentence governs when a hook prints or prevents a session from ending. Following the link takes me to entry data. The kind assigns behavioral obligations to `satisfies`. `src/ogy/ontologies/software/kinds/rule.yml:4`

## 4. Vocabulary

- **Because.** The glossary permits a principle or decision. A real goal cites two pains, and the owner also chose `unknown` for a relayed assignment whose reason is owed. Those readings lead an author to write different values. `product/shared/term/because` · `product/capture/goal/one-checked-door` · `product/inspection/decision/relayed-reason-wait`
- **Work left.** “Still to build” suggests implementation and proof. An unanswered question or missing agreement also counts as work under the answered two-class definition. `product/shared/term/work-left` · `product/inspection/decision/work-classes`
- **Hat and lens.** Both sound like view filters. A hat selects data, a lens recolours it, and a band controls zoom. Of the three, only *band* has a glossary entry. `product/inspection/decision/two-layouts-hats-and-lenses` · `product/inspection/term/band`

## 5. Ontology

- **An answered requirement names a field the map cannot express.** A later decision must link each earlier decision it `changes` so the owner can reconsider it. Neither the decision fields nor the common fields declare `changes`. The two goal-status decisions above show exactly where a reader needs that edge. `software/ontology/rule/new-decision-cites-what-it-changes` · `src/ogy/ontologies/software/kinds/decision.yml:31` · `src/ogy/ontologies/software/ontology.yml:17`
- **`actor` obscures the direction of an interaction.** The kind describes a third-party system that *invokes* a workflow. The answered design also treats a payment provider that only *receives* a `tell` as a product actor. A reader could omit the provider from the product model altogether. `src/ogy/ontologies/software/kinds/actor.yml:3` · `software/ontology/decision/program-actor-direction`

## 6. Hypotheses and tests

1. **Which entry a reader finds first predicts the answer.** Give humans and both vendors the same agreed-but-unlanded removal. Randomize whether they see the workflow end or the answered decision first. Measure agreement on whether a ledger item survives, then reveal both records and ask again. `product/removal/workflow/remove-entry/end/removed` · `product/removal/decision/what-a-removal-records`
2. **One word can change consent even within one option.** Show half of each reader group the chosen label and half the `decided` line. Ask whether a bare yes covers a sentence sourced only from a document. Score that specific answer against the owner’s recorded paraphrase. `product/review/decision/ai-sentence-yes`

## 7. Token cost

| Before | After | Address |
|---|---|---|
| “An answer recorded live is in force at once and listed at the session end for the owner's veto.” | “Live answers take effect immediately. List them at session end for the owner’s veto.” | `product/capture/rule/live-answer-is-in-force` |
| “Every reverse link is shown under the word of the field it came from, the same in ogy show, the MCP tools and the board; no reverse link has a second name.” | “`ogy show`, MCP tools and the board label each reverse link only with its originating field name.” | `product/inspection/rule/reverse-links-by-field-word` |
| “A repository cannot define its own kinds; it uses the kinds of the ontology it names.” | “Only the named ontology defines the repository’s kinds.” | `software/ontology/rule/no-repository-kinds` |

**Read limits.** The `just` wrapper could not acquire its cache lock on the read-only filesystem. I read the glossary and kind map through the installed CLI and checked the cited YAML directly. This was a selective reading. I did not inspect implementation or test bodies, verify runtime behavior, or generate a review round, which its interface says is saved. `product/review/interface/review`