### ogy-3pvl1, ogy-otegu Lock area one version: single boundary scan, one prune default (2026-12-15)

Engineering cleanup, **untested as an agent eval**; behaviour is unchanged. Question: can the
lock area do each job one way? Rows D-A7 (the working-root scan ran twice before registration),
D-B39 (the one-day prune default stated in the API, the parser and the help) and D-B30 (reader-slot
filename regex) of docs/thoughts/one-version.md. D-B30 was already removed with the slots by
ogy-bcmm7. `acquire` now derives its pathname with `established_lock_path` from the root it already
established; `lock_path` stays the public entry. `DEFAULT_PRUNE_AGE_SECONDS` is the one default for
prune, parser and help. Stale lock descriptions (tests/conftest.py, the reclamation eval) corrected.
Validation: bare just check; the help golden is byte-identical.
Record: ogy-3pvl1, ogy-otegu.

