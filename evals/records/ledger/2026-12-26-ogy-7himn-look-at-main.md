### ogy-7himn look at the remote's main before an answer is saved (2026-12-26)

**Untested as an agent eval**; a deterministic check in `answer` and `put`, and one line in the capture skill. Owner: `decision/look-before-answer-save` = `main-only`, `decision/duplicate-check-reach` = `also-main`.

Design. `answer` asks the remote for its default branch and tip (`ls-remote --symref`), fetches it into the remote-tracking ref when it moved, and reads only the event files this copy lacks. An answer there to the same decision (moves followed, set-aside answers left out) saves nothing. `put` that creates a decision reads main's decision files absent here and applies the similar-decision rule of `check/similar.py`. No network, remote, main or repository: one line, and the write goes on. Each network call is cut off after 5 s.

Tests: tests/write/test_v3_look_at_main.py.
Record: ogy-7himn.
