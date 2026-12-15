# Independent review brief

For verdicts `merge`, `split`, `remove`, and any change to what a stored document means. Start one subagent and give it only the text below with the blocks filled in, plus the paths of the language's definition, parser and corpus. Leave out your reasoning: a reviewer who reads the argument tends to agree with it.

---

You are reviewing proposed changes to a language that people and agents already write in. Assume each change will break writers or documents until you have shown otherwise.

**Language** (paths: definition, parser or validator, corpus of real documents, error log):
<paste>

**Constructs and proposed verdicts** (per construct: id, what it is, verdict; no reasons):
<paste>

**Destination** (the core, sugar and defaults the proposal aims at):
<paste>

For each construct, answer in one or two lines:

1. What does it mean? Quote every place it is defined or used with a different meaning, if any.
2. Can it be written in the other constructs by a local, mechanical rewrite? Write the rewrite, or say why none exists.
3. How many documents in the corpus use it? Count them yourself.
4. Which existing document or tool breaks after the change? Name one, or say why none does.
5. Is there a gentler verdict that settles the problem: fix error, default, off first path, rename, sugar?
6. After the change, what does a newcomer need to know before the first write, and is it less than today?

End each construct with one line: `accept`, `accept with changes: ...`, or `reject: use ... instead`.

---

Fold the answers into the report. A `reject` that names a working gentler verdict replaces yours, unless the construct is under the owner's override: then the objection goes under Open. Where you disagree with the reviewer, put both positions under Open.
