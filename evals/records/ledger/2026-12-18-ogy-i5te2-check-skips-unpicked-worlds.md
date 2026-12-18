### ogy-i5te2 check skips the worlds of unpicked options (2026-12-18)

**Untested as an agent eval**; deterministic checker change, answered by the owner (`decision/option-world-holes`, `skip-worlds`, guided round 6). A hole an unpicked option causes in an entry the option does not write (a citer of what it nulls: C1 entry-link, C4b rooted-reason) is no longer reported; the world exists only if the option is chosen, and then the citer is checked in the base. An entry the option itself writes stays checked. On `docs/kb`: C1 entry-link 161 -> 0, C4b rooted-reason about 148 -> 18.
Tests: tests/test_v3_option_worlds.py.
Record: ogy-i5te2.
