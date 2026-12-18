### ogy-f2kz4 An option that nulls an entity can be answered though unchosen options still patch it (2026-12-18)

**Untested as an agent eval**; deterministic checker fix. Answering `retired` on `decision/work-to-tracker` (its sets null `flow/work-as-tracker-items`) was refused with R1 "identity ... is already used or reserved" and "entry.area: missing required field": the checker projected each unchosen option of the answered decision onto the world after the answer, where its patch of the removed flow read as a creation of a reserved id. Now an unchosen option of an answered decision that patches, without creating, an entry the world has removed is not a projection source: only the chosen option's sets apply.
Tests: tests/test_v3_retired_option.py.
Record: ogy-f2kz4.
