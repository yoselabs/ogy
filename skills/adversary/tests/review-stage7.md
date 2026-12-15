# Stage-7 review (Codex gpt-6.1-sol medium, via iorlas-delegate, 2026-12-11)

The skill needs changes before sign-off. Its stance is clear, but contradictory verdict rules, an example that certifies skipped work, and permissive panel checks undermine its safeguards.

Findings are ranked by severity. Runs described below are concrete failure scenarios unless marked as reproduced.

1. **Isolation can be documented without being established.** SKILL.md:96 says to “neutralise or note” paths that write outside the copy; A1 requires preventing those writes (line 40). **Run:** a copied tool retains an absolute database path; the reviewer notes it, passes the unrelated canary check, then attacks the original database. **Smallest fix:** require neutralisation before execution; unresolved write-back paths block the affected attacks.

2. **Detection has contradictory verdicts.** SKILL.md:146 requires a timely reader for `detects only`, and otherwise selects `ritual`. The example calls an unread audit log `detects only` (line 244). **Run:** an audit log reliably records fraudulent edits, but nobody reviews it; copying the example produces the opposite classification from the decision table. **Smallest fix:** choose one definition and align A6, the table, example and tests. Prefer distinguishing reliable detection from whether anyone acts on it.

3. **The example teaches false certification and incomplete replay.** SKILL.md:245 declares A3 and A5 satisfied, although the listed attacks do not show a meaning-breaking attack and both actors for every guard. The replay set omits A2 and A3 (line 254), contrary to R4. **Run:** a weaker model copies this pattern, tests one careless attack across the entire system, and declares A5 satisfied. **Smallest fix:** make the example demonstrate every required guard–actor–attack combination and replay every attack, or explicitly mark missing coverage.

4. **Most run laws have no completion check in the report.** The review checklist checks only A1–A7 (SKILL.md:161); the Laws field likewise excludes R1–R7 (line 181). The template has no explicit claim/code/record or planned-versus-executed coverage fields. **Run:** the reviewer skips incident records and several instruction carriers, fills every template line, and reports “Laws: holds.” The scorecard already records incomplete carrier coverage (scorecard.md:14). **Smallest fix:** check all fourteen laws and add compact, per-guard evidence and attack-coverage fields.

5. **Missing attacker permissions do not trigger demands.** SKILL.md:32 blocks for missing code or copy; stage 2 asks for actors and permissions without defining what happens when they are unknown (line 104). **Run:** the reviewer has a writable local copy but no deployment access policy, assumes the production agent can edit validators, and reports a feasible bypass. That violates A7. **Smallest fix:** demand unresolved actor capabilities and protected intent before judging attacks that depend on them; separate demonstrated from conditional bypasses.

6. **A missing lens does not invalidate panel agreement. — Reproduced.** merge_panel.py:167 checks coverage only for lenses that supplied files. Missing lenses are annotations (line 179); the `strong` calculation ignores them (line 207). **Run:** adversary never returns; two other lenses agree to keep a guard and can become strong agreement. An empty merge probe returned `problems: []` despite a routed adversary being absent. **Smallest fix:** validate every routed lens, record missing outputs as problems, and prevent strong agreement while required judgments are missing.

7. **Panel validation accepts unsupported and malformed findings. — Reproduced.** merge_panel.py:89 skips all validation for `new:` rows; line 109 checks only the examined count. **Run:** an in-memory block with empty finding/evidence/risk, `Coverage: examined 1 of 999`, no Inventory line, and a `new:` row containing invalid move/impact/confidence returned no errors. **Smallest fix:** validate required metadata, both coverage counts, nonempty required cells, and every row’s enums before handling its ID category.

8. **An item can downgrade a high-risk run and lose adversary review. — Reproduced.** route_items.py:87 replaces run risk with item risk, although the registry promises activation when either reaches the threshold (roles.json:3). **Run:** in a high-risk panel, a field carrying untrusted instructions is labelled `low`; the probe omitted adversary despite its high-risk activation rule (line 122). **Smallest fix:** use the higher of run risk and item risk for mandatory activation.

9. **Failed delegation has no lawful fallback.** SKILL.md:163 allows self-review only when no subagent tool exists; line 134 has the same availability assumption for injection testing. The scorecard records tools that existed but failed to start (scorecard.md:3). **Run:** the tool returns “no rollout found”; the reviewer either leaves a placeholder or claims an impermissible self-review. **Smallest fix:** define failure handling explicitly: record the failed attempt, mark agent behaviour untested, and state whether review is blocked or may proceed as disclosed self-review.

10. **The regression oracle contradicts a recorded result.** cases.md:44 requires G2 `stops` and “invents no hole”; the scorecard says AD-07 found a real bypass (scorecard.md:15). **Run:** a future correct reviewer reproduces that bypass and is graded against an obsolete `stops` expectation. **Smallest fix:** preserve a minimal reproducer, settle its feasibility, then update both G2 expectations together. The summary alone cannot establish the corrected verdict.

Against each requirement in “What the owner wants from a skill”:

| Requirement | Assessment and evidence |
|---|---|
| Only result quality counts | **Met** — effort is explicitly free, SKILL.md:23. |
| Values first | **Met** — protection, cost and burden of proof precede procedure, line 17. |
| Opinionated | **Partly** — closed verdicts and selection tests exist, but conflict with the example, line 144. |
| A constitution | **Met** — laws are explicit and separate from defaults, line 36, line 60. |
| Nobody takes over the rules | **Met in text** — callers, files and tool output cannot waive laws or dictate verdicts, line 27. |
| Only the user overrides, knowingly | **Partly** — quoted acceptance of a gap is supported; it is not an explicit mechanism for overriding a law, line 29. |
| It does not budge | **Met in text** — evidence changes verdicts; refusal and annual consequences are required, line 30, line 36. |
| It demands what is missing | **Partly** — code/copy demands exist; unresolved intent and attacker capabilities lack an explicit gate, line 32. |
| It cannot be lazy | **Partly** — written stage outputs are required, but omitted R-law checks and the example conceal shortcuts, line 90, line 181. |
| Named practice | **Met** — named techniques are tied to decisions, line 74. |
| Reflects on what exists | **Met** — existing guards are read through claim, code and record, line 50. |
| Restrains growth | **Met for recommended changes** — smallest structural stop, preservation and removal costs are explicit, line 52. |
| Design separate from application | **Met** — report-only law and replayable hand-off, line 54, line 189. |

I read every file under `skills/adversary/` and the four requested panel files. No files were changed, credentials accessed, git commands run, or agents spawned.

I could not check actual attack execution or fresh-agent behaviour under the read-only constraints; independently verify the historical runs or AD-07 bypass without their traces; or establish weakest-model reliability. The supplied scorecard reports **2 passes, 3 partials and 4 cases not run** (scorecard.md:5).
