### ogy-psjy7 Fixtures use the entries layout (2026-12-16)

Question: can the moved fixtures use entries document roots while current
production still supports both layouts? Primary metric: engineering regression
failures. Adopt at zero failures, unchanged golden bytes, all direct-layout
regressions retained and frozen T1 counts unchanged. Engineering regression;
untested as an agent eval, no model arms or statistical claims.
Red after the coordinator's fixture moves: 38 failed, 174 passed in the CLI,
capture, fixture-coverage and Git-reader selection. Outer fixture roots were
read as entries, overlays landed incorrectly, and Git reads used flat paths.
An intermediate broad run, started before the remaining consumer fixes,
reported 159 failed and 5,021 passed; the final run below supersedes it.
Treatment: consumers select entries; frozen copies preserve sibling base.yml
when present and leave markerless fixtures markerless. The standalone invalid
gap-decisions fixture is copied into a private entries root; its seven failures
and 84 @FIXTURE@ normalisations keep the existing golden bytes.
Focused green: 466 passed. T1 replay: 38 entries, four parameters, fourteen call
handling/timing findings. Frozen T1 counts remain C4a 14, C4b 17, C5d 12,
C5f 2, C6a 1, C8a 5. Exact Git call assertions are 13 and 13 + bool(homes),
observed as 13 without history and 14 with history.
Git-reader missing-directory, blob-identity, call-count and unsafe-path tests,
and CLI argument-parsing tests now commit private fixture repositories instead
of reading this checkout's HEAD. No integration commit is needed to test them.
Direct copies still copy the moved entries' children into their original test
roots, including publication-layout parent protection, snapshot identity,
qualified IDs, history and entries/facts matrices. No new test files, golden
changes or production changes. Existing flat overlay inputs remain flat.
Additional green: 801 T1/writer/answers/history/reservations/receipts/eval cases;
157 eval-record checks after adding these records; 1,767 cases outside the
requested broad selection. T1 replay ran without --write. Ruff lint and format
checks and git diff --check pass. Every pytest run used a private TMPDIR.
Final requested broad selection: 5,184 passed in 417.13 seconds, using
`uv run pytest tests -q -n 4 -k "v3 or fixture or capture or cli or git_reader or mcp or convert or answers or receipts or snapshot"`.
Together with the complementary selection: all 6,951 tests pass. Verdict: adopt
the PR1 consumer updates; production direct-layout removal belongs to PR2.
KB check: zero findings; 33 decisions waiting on the owner, 126 existing dropped
records. Recorded today: 0 answers, 0 with a note. Bead remains deferred under
the coordinator's existing status; PR1 progress is recorded in its comments.
WHAT ELSE: PR2 deletes the production direct layout and its regressions;
markerless fixtures keep their defaults. Full gate belongs to the coordinator;
just check was not run. This record covers PR1, not the bead's older deferred
recorded-envelope acceptance criteria.
Record: ogy-psjy7.
