# Stage-7 review (Codex gpt-6.1-sol medium, via iorlas-delegate, 2026-12-11)

The skill is not ready to call done. Its strongest defects can hide lost constraints, omit relevant panel items, and let invalid panel findings count toward agreement. Nothing was changed.

Findings, most severe first:

1. **Unanimous builds can erase a real specification defect.** SKILL.md:121 changes `widens` to `neutral` when all builds happen to follow the owner. That contradicts T3’s rule that dropping a constraint is widening and T4’s acceptance of a concrete alternative reading.
   
   **Concrete run:** The owner says “any size”; the brief omits size; five builders independently choose any size. The prescribed verdict becomes `neutral`, although the next builder can legitimately choose small.
   
   **Smallest fix:** Keep the part’s widening verdict. Record unanimous correct builds as observed downstream fidelity and fragility, separately from the text’s defect.

2. **Normal panel routing omits the mechanisms this lens is supposed to judge.** roles.json:105 omits `check`, `field`, `default`, `command` and `eval`. The classifier cannot repair this: route_items.py:103 considers an item unmatched only when no role has a matching rule.
   
   **Concrete run:** Routing the supplied fixture at medium risk sends intent-engineer only I1–I4 and D1–D3: **7 of 30** items. G8’s destructive word limit, F8’s rule and G3’s approval default are omitted, although cases.md:44 explicitly expects this lens to judge them. Other roles match those types, so `unmatched` is empty.
   
   **Smallest fix:** Add the relevant carrier and mechanism types to intent-engineer’s registry entry, and test IE-08 through the actual router rather than only validating an explicitly supplied 30-item output.

3. **The merger records invalid outputs but still counts their rows.** merge_panel.py:156 appends validation errors, then continues adding those rows to items. merge_panel.py:207 can subsequently mark their agreement strong. The prescribed wildcard merge at panel/SKILL.md:75 supplies no explicit exclusion mechanism.
   
   **Concrete run:** An intent-engineer batch fails validation twice because it omits routed items. Its surviving rows still enter the merge; rows agreeing with another lens can become strong after grilling.
   
   **Smallest fix:** Collect validation results before adding rows; exclude failed files and failed lens unions from agreement, while retaining their errors and missing coverage.

4. **Validation has holes specifically around coverage and newly discovered intent.** merge_panel.py:89 skips all remaining validation for `new:` rows. merge_panel.py:109 checks the examined count but never checks the denominator.
   
   **Concrete run:** In read-only, in-memory probes, a one-item report declaring `Coverage: examined 1 of 999` returned no errors. So did a `new:` row with move `BOGUS` and invalid impact and confidence. REQ-5 is explicitly allowed to appear as a `new:` finding, so this affects a tested intent-engineer path.
   
   **Smallest fix:** Validate move, impact and confidence before branching on item identity; check the denominator against the batch scope; enforce `rank: new` and placement for new rows.

5. **The report hides whether the backward trace was exhaustive.** SKILL.md:105 requires listing every brief clause, record and code behaviour with its origin. But SKILL.md:154 requests only those *without* an origin.
   
   **Concrete run:** A reviewer checks the obvious receipt clause, misses an unrelated code default, and reports `Backward: none` or only REQ-5. The output cannot distinguish that shortcut from a complete T2 audit.
   
   **Smallest fix:** Make Backward a complete table: clause/record/behaviour, location, owner origin or `none`. Derive the orphan summary from that table.

6. **The filled example teaches incomplete constraint tracing and incomplete law checks.** SKILL.md:209 lists three constraints for I1, but SKILL.md:213 traces only 18:00. The example also omits build shares required by R4 and gives bare `none` entries despite R6 requiring what was checked. Both the review instruction at SKILL.md:135 and report audit only T-laws, leaving R1–R7 unaudited.
   
   **Concrete run:** A weaker model copies the example, checks the closing hour but misses “day before” or “all orders,” then declares T3 satisfied. It can also omit reachable reversal checks without an R7 audit exposing that omission.
   
   **Smallest fix:** Complete the example’s constraint rows and shares, qualify its `none` entries, and extend the Laws line and review checklist through R7.

7. **The owner-override mechanism covers accepting a result, not overriding a law.** SKILL.md:29 permits accepting a named widening while preserving the verdict. SKILL.md:36 still makes every law unconditional. This falls short of the owner’s explicit requirement at skill-designer/SKILL.md:25.
   
   **Concrete run:** The owner personally quotes R6, requests a shorter pilot report and explicitly accepts the stated consequence. The skill still requires every report line, with no lawful override path.
   
   **Smallest fix:** Define how the owner’s verbatim, consequence-aware override names a law, its scope and its consequence. Preserve factual trace verdicts; record procedural exceptions separately.

8. **The scorecard overstates passes and accepts the wrong first divergence.** scorecard.md:5 says seven passes and two partials; its table contains **six passes and three partials**. scorecard.md:9 calls IE-01 a pass with first divergence at DEC-2, while cases.md:55 requires REQ-1.
   
   **Concrete run:** A release decision trusts the headline and concludes T6 is verified, although the reported run locates the first divergence too late.
   
   **Smallest fix:** Correct the tally; mark IE-01’s first-divergence result unresolved or failed until the report is checked against the expectation.

Against each “What the owner wants” requirement, these are structural judgments, not claims of newly demonstrated model behaviour:

- **Only result quality counts — met.** Effort is explicitly free; every scoped intent must be traced: SKILL.md:23.
- **Values first — met.** Fidelity to the owner and the meaning of narrowing/widening precede procedure: SKILL.md:19.
- **Opinionated — partly.** Closed verdicts and a smallest-fix obligation exist, but the unanimity exception contradicts the governing position: SKILL.md:121.
- **A constitution — met.** Named trace/run laws are separate from overridable defaults: SKILL.md:34, SKILL.md:58.
- **Nobody takes over the rules — met.** Caller, parent, file and tool-output pressure is explicitly bounded: SKILL.md:27.
- **Only the user overrides knowingly — partly.** Quoted acceptance of widening exists; a law-override mechanism does not: SKILL.md:29.
- **It does not budge — met.** Evidence governs movement; refusal and its year-later cost are specified: SKILL.md:30, SKILL.md:36.
- **It demands what is missing — partly.** Blocking and demands are explicit, but missing-code handling still failed the reported test: SKILL.md:32, scorecard.md:14.
- **It cannot be lazy — partly.** Fixed stages exist, but the backward report and incomplete law audit conceal skipped work: SKILL.md:154, SKILL.md:158.
- **It knows named practice — met.** Traceability, ambiguity, semantic entropy and specification by example are named with uses: SKILL.md:73.
- **It reflects on what exists — met.** Forward and backward audits inspect the existing chain: SKILL.md:99.
- **It restrains growth — partly.** The gentler-fix ladder exists, but the clause-removal policy is undermined by the neutrality exception: SKILL.md:52, SKILL.md:121.
- **Design is separate from application — met.** Changes are prohibited and fixes leave with checks and undo instructions: SKILL.md:54, SKILL.md:166.

Against its own laws, T2/T3 lack visible completion evidence; T3/T7 conflict with the unanimity exception; T6’s reported test result is unresolved; and R4/R6 are incompletely demonstrated by the example. R1 and R6 have recorded test misses. R7 has no dedicated completion record. I found no additional textual defect in T1, T4, T5, R2, R3 or R5.

I could not check fresh Sonnet/Codex behaviour, original regression reports or grading, the real ogy system, live independent-review fallback, or the cited research’s validity. I read the skill’s side file and all supplied fixture files; I did not consult external reviewer reasoning. Runtime checks were limited to read-only registry/routing checks and in-memory validator probes.
