### ogy-76nev v3 test seed bases are built once per worker (2026-12-15)

**Untested as an agent eval**; test setup only. Question: can the v3 test files stop
rebuilding the same seed base for every test without weakening what each test
proves? Primary engineering metric: CPU seconds of the eight touched files at four
workers (min of 3) with the same 956 tests and assertions; adopt when every context
a test built in (inside a Git repository, an existing empty folder, an absent path
with and without an existing parent) still builds for real or from an image made in
that same state, and tests share only frozen bytes and modes.
Result: 154 s to 106 s CPU for those files (loaded machine; wall 44 s to 32 s at
four workers). `tests/snapshot_templates.py` holds the cache; `tests/test_snapshot_templates.py`
proves the three contexts (removing the repository or the missing-parent branch fails it).
Astra rounds 1 and 2 each found a context the cache had lost (repository, missing
parent; the first also the existing empty folder); all three are restored and tested.
No model comparison or performance claim beyond tests.
Record: ogy-76nev.
