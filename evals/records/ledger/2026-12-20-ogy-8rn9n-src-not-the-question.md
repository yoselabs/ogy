### ogy-8rn9n A `src` change no longer reopens an answered card (2026-12-20)

**Untested as an agent eval**; deterministic review change, owner ruling `decision/src-leaves-the-question` = src-not-bound (2026-12-20). `src` joins `proposal` and `because` in `NOT_THE_QUESTION`, and `reason_only_change` restores `src` as well as `because` from the stored image before comparing the cited-target receipt.

Change. A `src` repoint on an answered decision or on a cited target keeps the card closed; any other change (`says`, options, fields) still reopens. Real KB: `ogy review docs/kb` identical before and after (docs/kb untouched).

Tests: tests/test_v3_question_meaning.py (src on the decision: closed; src on a cited target: closed; `says` beside `src`: reopens).
Record: ogy-8rn9n.
