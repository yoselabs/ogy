### ogy-2n7dd `--base DIR` writes the converted base and checks it (2026-12-17)

**Untested as an agent eval**; deterministic. `python -m ogy.convert docs/kb --base DIR` writes `base.yml`, the entries and the answer events as v3's own publication lays them out, into a new or empty folder (a non-empty one is refused), reads them back with v3's loader and prints the saved base's check next to the in-memory one. The v3 batch writer refuses the whole set (it demands an `answer` import to find entries the batch itself creates, and forks on answers touching one unchanged entry), so the files are written from the converted snapshot.
Result: own base 1221 files, check 829 findings saved and in memory (equal; the old in-memory number 861 left the answer events out).
Tests: tests/test_convert_base.py.
Record: ogy-2n7dd.
