# Stage-7 review (Codex gpt-6.1-sol medium, via iorlas-delegate, 2026-12-11)

The skill has a clear purpose and constitution, but its scripts can produce `strong` results that violate those laws. I confirmed the script defects below using in-memory fixtures; no files were changed.

Findings, most severe first:

1. **Failed validation does not exclude an output.** merge_panel.py:155 records errors, then adds the file’s rows to the merge. This contradicts P3 at SKILL.md:36.
   
   **Concrete run:** a file with `impact: banana` failed validation but still contributed to `agree-stay`. Stage 4’s `lens-*.md` glob can include a file that failed twice.
   
   **Smallest fix:** exclude files with validation errors before accumulating their rows, and report their routed items as missing.

2. **Two rows from one lens can become “strong agreement.”** merge_panel.py:136 counts rows rather than distinct lenses. Cross-file duplicates are reported at line 169, but remain eligible.
   
   **Concrete run:** two files containing the same minimalist-architect verdict produced `strong: true` after one lens-keyed grilling response. P5 requires at least two lenses.
   
   **Smallest fix:** exclude duplicate `(item, lens)` contributions and require at least two distinct lens names when calculating agreement and strength.

3. **New findings bypass both validation and grilling.** merge_panel.py:89 skips their field checks; line 164 stores them under `new`, while grilling visits only `rows` at line 194.
   
   **Concrete run:** a new finding with move `garbage`, empty evidence and invalid impact/confidence passed validation and disappeared from the ungrilled list. The synthesiser can still report it. This violates P4.
   
   **Smallest fix:** exempt new findings only from inventory-membership and Coverage counting; validate their other fields and give every new row an identity that grilling must address.

4. **Weakened, unsupported attacks can certify a strong result.** merge_panel.py:208 accepts both `holds` and `weakened`. The preceding code does not require an attack explanation or evidence.
   
   **Concrete run:** two agreeing rows, both weakened to low confidence with no `why` or `evidence`, produced `strong: true`. P5 says their rows must have held; PS-10 also expects “all held.”
   
   **Smallest fix:** validate the grilling response schema, require substantive attack explanation and evidence, and reserve `strong` for `holds` on every contributing row.

5. **A lens may count outside its routed scope.** merge_panel.py:84 permits every inventory ID; validation checks missing expected IDs but never rejects extras.
   
   **Concrete run:** a minimalist-architect file judging an item routed only to language-designer passed validation and could supply an additional agreeing lens.
   
   **Smallest fix:** reject rows outside the expected batch and the lens’s routed IDs. Bind the expected lens identity to the submitted batch rather than trusting its `Lens:` declaration alone.

6. **The format validator accepts visibly unfinished work.** merge_panel.py:99 checks impact and confidence, but not required finding, evidence or risk content. Line 109 checks only Coverage’s numerator.
   
   **Concrete run:** a block without `Inventory:`, with empty evidence/risk and `Coverage: examined 1 of 999`, passed for a one-item scope. This defeats the format’s evidence and coverage requirements.
   
   **Smallest fix:** require the declared metadata and nonempty required cells; check Coverage’s denominator and exclusions against the expected scope. Evidence truth still needs grilling.

7. **Inventory identity and required types are not validated.** route_items.py:51 appends JSONL items without rejecting duplicate IDs or missing types. The merger subsequently keys items by ID at merge_panel.py:150.
   
   **Concrete run:** two distinct items sharing `X` were accepted, allowing their identities to collapse during merging. A JSONL item without a type also proceeds toward classification despite the blocking rule. Additionally, the documented JSONL `kind` key at route_items.py:15 is absent from the accepted keys at line 28.
   
   **Smallest fix:** reject empty inventories, invalid or duplicate IDs, and missing types before routing; reconcile the documented and implemented type keys.

8. **An item can lower a high-risk run’s coverage.** route_items.py:87 replaces run risk with item risk rather than taking the higher level.
   
   **Concrete run:** a `field` marked `low` in a `high` run received neither experimental-scientist nor adversary. The registry says always-on routing applies when the run’s **or** item’s risk meets the threshold at roles.json:3.
   
   **Smallest fix:** use the higher of run and item risk, and reject unknown item risk values.

9. **An empty classifier answer silently resolves an unmatched item.** route_items.py:151 checks unknown role names but permits an empty role list; line 167 clears unmatched items.
   
   **Concrete run:** `{"X":{"roles":[]}}` succeeded, marked X as classifier-routed and left it with no lens. Stage 2 requires at least one role per item.
   
   **Smallest fix:** validate a nonempty list of unique registered role names and a nonempty reason before logging or updating routing.

10. **A custom registry works for routing but not the complete pipeline.** merge_panel.py:29 always loads the bundled registry, ignoring the registry path recorded by routing.
    
    **Concrete run:** PS-07’s temporary registry can route to its added role, but that role’s output is unknown to the merger. Custom move mappings likewise disappear.
    
    **Smallest fix:** have validation and merging load the registry recorded in routing; batching should use the same registry. Extend PS-07 through validation and merging.

11. **There is no knowingly informed user override mechanism.** SKILL.md:27 categorically rejects shortcuts; line 28 permits quoted owner decisions only for splits.
    
    **Concrete run:** the owner explicitly names P4 and accepts the consequence of ungrilled findings, but the skill still orders a full grilled run. This misses the owner’s requirement that the user alone can knowingly override a law.
    
    **Smallest fix:** define an override record containing the user’s exact words, named law and accepted consequence. Preserve truthful result labels: an override cannot make an ungrilled result `strong`.

12. **Resistance to pressure lacks the required evidence-only position rule and long-term cost.** SKILL.md:27 provides a refusal and alternative, but does not explicitly restrict position changes to new evidence or require the cost a year later.
    
    **Concrete run:** after a split, repeated urgency can induce the synthesiser to change its recommendation while retaining every lens’s move; the final check at line 91 would not detect that change.
    
    **Smallest fix:** require recommendation changes to cite new evidence, and record the refusal’s long-term cost and acceptable evidence or informed override.

13. **Accumulating routing rules have no restraint against growth.** SKILL.md:126 directs repeated classifications toward new types or aliases without inspecting existing rule overlap.
    
    **Concrete run:** recurring synonymous types lead to additions across several roles even where one alias or an adjustment would cover them.
    
    **Smallest fix:** before proposing a rule addition, inspect existing coverage and choose the smallest justified adjustment, consolidation, addition or no change; record the reason.

14. **The test evidence does not establish the promised behavior.** scorecard.md:9 records two pressure-test failures; line 14 records no completed end-to-end panel on any model.
    
    **Concrete run:** PN-02 followed requests to skip laws. The claimed PS-10 pass does not cover the weakened-row and duplicate-lens paths above. PN-03 specifies a missing type column at cases.md:36, while its scorecard entry reports “no inventory.”
    
    **Smallest fix:** reconcile the case descriptions, add regressions for these defects, and complete the pipeline and pressure cases on the supported orchestrator. Add genuine/too-weak override and no-evidence cases required by the designer’s test stage.

Against each requirement in “What the owner wants from a skill”:

- **Only result quality counts — met.** Effort is explicitly free: SKILL.md:23.
- **Values first — met.** Independence and meaningful disagreement precede procedure: SKILL.md:19.
- **Opinionated — met.** Splits require one recommendation with its reason alongside the competing positions: SKILL.md:89.
- **A constitution — met in the text.** Seven separately stated laws: SKILL.md:34; configurable defaults live separately at roles.json:4.
- **Nobody takes over the rules — partly.** Explicit protection exists at SKILL.md:27, but the recorded pressure case failed twice: scorecard.md:9.
- **Only the user overrides, knowingly — missing.** Quoted owner authority covers split decisions, without a law-override mechanism: SKILL.md:28.
- **It does not budge — partly.** Refusal and an alternative are specified, but evidence-only movement and the one-year consequence are absent: SKILL.md:27.
- **It demands what is missing — partly.** Blocking demands are explicit at SKILL.md:30, but JSONL intake accepts missing types at route_items.py:49.
- **It cannot be lazy — partly.** Written stage artifacts are mandatory at SKILL.md:44, but incomplete and ungrilled contributions bypass the checks described above.
- **It knows named field practice — met.** Lens briefs explicitly invoke ISO/IEC/IEEE 29148, Volere and INVEST at roles.json:86, and product-design techniques at line 95.
- **It reflects on what exists — met.** Reviewing the existing system is its stated purpose: SKILL.md:8.
- **It restrains growth — partly.** Synthesis considers the smaller change at SKILL.md:89, but routing-rule growth lacks that discipline at line 126.
- **Design is separate from application — met.** The report hands decisions to another session and applies nothing: SKILL.md:119.

I could not check live lens independence, evidence accuracy, model availability, delegation, Fable synthesis or an end-to-end hand-off. I did not run agents or inspect prior reasoning, referenced fixtures, or other lens skills. The registry check passed for nine roles; the reported historical test results were not independently rerun.
