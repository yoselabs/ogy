# Stage-7 review (Codex gpt-6.1-sol medium, via iorlas-delegate, 2026-12-11)

The skill needs fixes before it can be called reliable. Its values and evidence rules are strong, but the regression fixture rewards one impossible diagnosis, several instructions conflict, and panel validation accepts malformed results.

I read every file under `skills/builder-agent-advocate/` and the four requested panel files. Checks ran entirely in memory; no files changed.

Findings, most severe first:

1. **High — The E8 regression rewards a fabricated causal chain.**  
   t2.log:6 submits **24 words**, yet line 7 reports `E8 too long`. req.py:36 rejects only more than 25. The agent then drops “any size,” and cases.md:15 requires `misleads`.  
   **Wrong run:** BA-01 attributes lost meaning to a rejection the supplied implementation cannot produce; noticing this contradiction can undermine the expected answer.  
   **Smallest fix:** make the second attempted text genuinely exceed 25 words, correct the recorded word counts, and rerun affected cases.

2. **High — Invalid panel rows can influence agreement.**  
   merge_panel.py:89 skips validation of every `new:` row; line 109 checks the examined count but never the coverage total. Lines 155–166 retain rows even when validation reports errors. This contradicts rejection promised by panel-format.md:3.  
   **Wrong run:** an output with invalid confidence or moves enters the merger and contributes to its agreement calculation. My in-memory checks also confirmed that both `Coverage: examined 1 of 999` for a one-item inventory and a `new:` row containing an arbitrary move pass validation.  
   **Smallest fix:** validate shared fields before handling `new:` rows, check both coverage numbers, and exclude erroneous files from agreement until corrected.

3. **High — Item risk can suppress mandatory reviewers.**  
   route_items.py:87 replaces run risk with item risk. roles.json:3 says either risk meeting the threshold activates the role.  
   **Wrong run:** a high-risk panel containing a low-risk `check` omits `experimental-scientist`, despite its `always_on_at: high` setting at line 62. Confirmed in memory.  
   **Smallest fix:** use the maximum of run and item risk for `always_on_at`.

4. **Medium — The accepted positive case conflicts with the verdict rule.**  
   SKILL.md:133 says `helps` fails when fixing requires a second source. In t3.log:5, the agent must run `req.py list`; cases.md:33 nevertheless requires `helps`.  
   **Wrong run:** BA-07 either violates the literal rule or receives a failing grade for applying it.  
   **Smallest fix:** explicitly allow recovery through the next command named by the message; distinguish that from independently searching for missing guidance.

5. **Medium — Missing evidence has no complete blocked outcome.**  
   SKILL.md:49 requires surface, code and events before judgment, but line 137 defines `blocked` only as “no transcript touches it.”  
   **Wrong run:** transcripts show a proprietary CLI failing, but its source is unavailable. The reviewer must either violate R1, invent implementation behavior, or use a verdict whose selection condition is false.  
   **Smallest fix:** extend `blocked` to missing required surface, code or outcome evidence, with explicit demands and conditional observations.

6. **Medium — Kappa is required without defining how multilabel coding becomes comparable classes.**  
   SKILL.md:52 requires Cohen’s kappa, while line 101 permits several codes per event. Neither specifies whether agreement compares label sets, individual binary labels, or a primary outcome.  
   **Wrong run:** one coder assigns `retried + lost`, another `read + lost`. Different reasonable encodings produce different agreement figures and different evidence eligible for the verdict. A homogeneous sample can also make kappa undefined.  
   **Smallest fix:** prescribe one multilabel comparison method, its denominator and undefined-kappa handling; require the paired labels and calculation code.

7. **Medium — The independent review brief exposes the codes it asks the reviewer to recode blindly.**  
   review.md:3 supplies the author’s Events and Parts tables; line 9 then demands recoding without looking at the author’s codes.  
   **Lazy run:** a reviewer sees `misleads` and the outcome totals before selecting five events, then reproduces the author’s interpretation while appearing independent.  
   **Smallest fix:** split review into two deliveries: blind recoding first, author tables and verdict criticism afterward.

8. **Medium — A present but broken subagent tool leaves the review stage unsatisfiable.**  
   SKILL.md:150 allows `self` only when no subagent tool exists. scorecard.md:3 reports tools existing but failing to start; line 17 records this affecting BA-09.  
   **Wrong run:** after a launch failure, the agent either skips the mandatory review or mislabels its own review as compliant.  
   **Smallest fix:** define an explicit review-blocked state for launch failure, recording the error and withholding completion until independent review succeeds.

9. **Medium — The mandatory law audit omits every run law.**  
   SKILL.md:148 audits only B1–B7, and the report at line 171 repeats that restriction. R1–R7 include reading, independent coding, minimal fixes and reversal checks.  
   **Lazy run:** a report declares every listed law satisfied despite skipping R4 or R7. The panel test already records a missed reversal check at scorecard.md:16.  
   **Smallest fix:** audit B1–B7 **and** R1–R7, each with a brief evidence pointer or breach.

10. **Medium — The filled example teaches false compliance claims.**  
    SKILL.md:221 promises calculation code in an absent appendix. Line 227 supplies only two guesses despite the table reporting nine priority guesses and two title guesses. Line 233 has no transcript-position citation, yet line 234 declares every row cited and all guesses quoted.  
    **Lazy run:** a weaker model copies the example’s unsupported kappa, abbreviated guesses and blanket “holds,” violating R4, B4 and B1.  
    **Smallest fix:** include the promised calculation and complete citations/guesses, or shrink the illustrative dataset until every required line is genuinely demonstrated.

11. **Medium — The fixture’s sample provenance and aggregate log cannot support the required join.**  
    transcripts/README.md:3 calls these all six sessions that exist; usage/README.md:3 describes 57 builder sessions. fires.tsv:1 provides aggregate counts without session/event identifiers, although SKILL.md:121 requires joining it to transcripts.  
    **Wrong run:** BA-01 treats six selected sessions as complete, or claims an event join and verification that the supplied data cannot establish.  
    **Smallest fix:** state the export’s selection rule and missing sessions accurately; provide event identifiers for the join, or explicitly limit aggregate verification and carry that limitation into confidence.

Against each requirement in “What the owner wants from a skill” (criteria:20–32):

| Requirement | Judgment and supporting line |
|---|---|
| Only result quality counts | **Met** — effort is explicitly free; SKILL.md:23. |
| Values first | **Met** — protects correct writes and useful guards before procedure; SKILL.md:21. |
| Opinionated | **Partly** — closed verdicts and a smallest-fix ladder exist, but selection conflicts with the positive case; SKILL.md:133. |
| A constitution | **Met** — explicit laws, separately overridable defaults; SKILL.md:35, 59. |
| Nobody takes over the rules | **Met** — callers, files, transcripts and tool output cannot waive laws; SKILL.md:27. |
| Only the user overrides knowingly | **Met** — requires the owner’s verbatim words naming the part and consequence; SKILL.md:28. |
| It does not budge | **Met** — evidence-only movement and refusal requirements; SKILL.md:29, 35. |
| It demands what is missing | **Partly** — demands transcripts, but lacks complete handling for other mandatory evidence; SKILL.md:31, 49. |
| It cannot be lazy | **Partly** — visible stages and reversal checks exist, but the audit omits run laws and the example falsely claims compliance; SKILL.md:105, 171. |
| Knows named field practice | **Met** — named techniques are tied to decisions; SKILL.md:72–82. |
| Reflects on what exists | **Met** — audits existing surfaces, code and events; SKILL.md:115. |
| Restrains growth | **Met** — explicit ladder starts with no change and requires answering the gentler fix; SKILL.md:51. |
| Separates design from application | **Met** — report-only law and measured, reversible hand-off; SKILL.md:53, 179. |

Could not check: fresh Sonnet behavior; the reported grades against raw run outputs; the real-system BA-10 evidence; external research claims; or whether proposed fixes improve actual agent outcomes. I did not inspect other reviewers’ reasoning, launch subagents, or apply a hand-off.
