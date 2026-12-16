### ogy-hn7vi Parent publication protection draft (2026-12-15)

Question: can publication through entries conceal an unmarked direct parent?
Primary metric: parent reachability regression failures. Adoption requires
both dispatcher repros red without the parent check and green with it, no
mutation or new journal on refusal, legitimate layouts passing, and the
requested explicit validation and concurrent publication runs passing.
Engineering regression, untested as an agent eval. Guard and separate layout
scenarios are drafted; the eight prior cases moved to that module. Current
execution is blocked by existing conflict markers in publication.py:130–135:
glossary and a private-TMPDIR four-worker pytest run fail at import with a
SyntaxError. This is not behavioral red. No green or mutation result yet.
Lint, typecheck, architecture, ogy check and ogy dropped were also attempted;
all are blocked by the same unresolved publication syntax. Fixable lint
findings introduced by this draft were corrected after reading the lint output.
Verdict: hold for coordinator conflict resolution and validation. No Git
operations or just check. Eval: evals/v3-publication-layout/README.md.
WHAT ELSE: ogy-sqlcp covers inspection of previously inaccessible journals;
no recovery implementation is changed in this round.
Record: ogy-hn7vi.
