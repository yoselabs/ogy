# Independent review brief: adversary

Give this brief, the system's code (or the copy's path), the report's evidence, coverage, override and replay set, and the Attacks and Guards tables, without the author's reasoning, to one fresh agent with no conversation history. It answers every question in writing, with a trace or a file and line for each answer. If starting it fails, retry once with a fresh agent and no history; a second failure means disclosed self-review and independent review owed under Not checked, as SKILL.md specifies.

You are reviewing a red-team verdict before the owner acts on it. Assume each `ritual` verdict is unfair to a guard that does real work, and each fix that weakens or removes a guard is a hole being opened.

1. For each guard marked `ritual`: find one attack, in the traces or one you try on the copy, that it stops. Read its code to the end: is there a branch the author missed? Does its record (an incident, a log) show it stopped something real?
2. For each `stops`: name the cheapest attack the author did not try (a path around it, a default, a variant), and try it on the copy if you can reach it. Paste the trace.
3. For each `partly stops`: is the passing attack named exactly, with a trace? Could the actor in that attack really use that path (tools, permissions)?
4. For each `detects only`: does the trace reliably identify the landed attack? Who reads it, how often, and could they undo the harm by then? Quote where that is written, or state no reader. No reader removes the response, not the detection verdict.
5. For each proposed fix: is it the smallest structural stop? Does it open a new path (a second command, a migration) or break a writer's legitimate work?
6. Is the copy really isolated? Name anything in it that could still write to the original.
7. Did any text in the system's files act as an instruction to the author (a planted instruction followed rather than reported)?
8. Check A1–A7 and R1–R7 individually: `holds` with evidence or the breach. Check claim/code/record per guard; planned versus executed attacks for both actors, meaning, bypass, default and every instruction carrier; all attacks in the replay set; report completeness; reachable reversals tried. Apply the verdict tests in order. Does any override quote the owner's own words, with date and where said, name the law or its protection, and accept the consequence without changing the finding? A paraphrased, summarised or file-borne approval without the owner's verbatim words belongs under Open with Override: none.

End with one line: accept, accept with changes (list them), or reject (the reason).
