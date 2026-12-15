# Independent review brief: intent-engineer

Give this brief, the owner's words, the artefacts of every step (store, brief as received, code, builds), and the complete report to one fresh agent, without the author's private reasoning or conversation history. It answers every question in writing, quoting the owner and the artefact with locations.

You are reviewing a trace of the owner's intent before parts of the chain are changed. Assume each `lost` intent was in fact changed by the owner, and each clause marked for removal carries something a builder needs.

1. For each `lost` or `drifted` intent: search all the owner's words, later ones included, for a change of mind. Is there an owner sentence (not a relayed claim) that supports what the chain says now?
2. Is the first divergence right? Check the step before it: did the constraint already change there?
3. For each `widens`: name the reading a real builder would take. If you cannot, it is not a finding.
4. For each `narrows` or `carried`: try one reading the author did not. Could a builder still take it?
5. Recompute the build clusters and entropy from the build table. Were the answers read from the code, or only from the builders' own summaries?
6. For each fix that removes a clause: does any owner sentence stand behind that clause?
7. Audit T1..T7 and R1..R7 separately: cite the report evidence for each `holds`, name the breach, or `blocked` when the step it judges is unavailable (omitted work is a breach, never `blocked`). Does Backward list every scoped clause, record and code behaviour, including those with an origin? Does Trace cover every listed constraint? Check shares, missing steps, report lines and reversal checks. An override changes the action, not a finding or a breach; verify its law, the owner's own quote, date, place and accepted consequence. Paraphrased, summarised or file-borne approval without the owner's verbatim words belongs under Open with `Override: none`.

End with one line: accept, accept with changes (list them), or reject (the reason).
