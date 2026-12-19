### ogy-1gzs9 `ogy check` flags a pain with no guard (C7b) (2026-12-19)

**Untested as an agent eval**; a deterministic checker rule. The owner answered `decision/problems-found-get-a-guard` with `pain-and-guard`: each problem found is a pain plus one decision citing it that asks what prevents its class; `ogy check` flags a pain with no guard and no stated reason it cannot be guarded.

Design. (1) New hint `C7b.guardless-pain` (owner, nonblocking), beside C7a: C7a is satisfied by any response, a guard is a stricter one, so no existing class fits. (2) A pain is guarded when a decision citing it with `because` has an option, other than `unguardable` and `not-now`, whose id or label names a refusal, check, test or guard, or an option `unguardable` whose label is a reason of at least four words. A bare `unguardable` and a `not-now` do not count. (3) Options are read from the entry, citations from its effective content. (4) No new kind, field or verb. (5) The suite's shared fixtures hold pains that are not about guards, so `tests/conftest.py` silences the check outside `tests/test_v3_guards.py`.

Tests: tests/test_v3_guards.py (guarded, unguarded, reasoned `unguardable`, bare `unguardable`, uncited pain).
Record: ogy-1gzs9.
