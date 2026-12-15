### ogy-u5f62 publication kill sweeps fork each child from one helper (2026-12-15)

**Untested as an agent eval**; test machinery only. Question: can the publication
kill-at-every-boundary and recovery sweeps stop paying a fresh Python start (an
import of ogy) per boundary without losing a boundary or a hard stop? Primary
engineering metric: wall and CPU seconds of `tests/test_v3_publication.py` at
four workers (min of 3), with the same child iterations and boundary-kind lists;
adopt when the iterations are 432 before and after, the sweep bodies and boundary
code are byte-identical, a broken recovery still fails all four sweeps, and the
helper leaves no process behind.
Design: one spawned helper per test (`tests/publication_process.py`) imports ogy
once and forks a grandchild per request; the grandchild ends in `os._exit` and arms
its own 60 s alarm; one reaper owns each pid. Public multiprocessing and os APIs
only: a preloaded forkserver ran faster but needed Python 3.15 private lifecycle
APIs and an owned socket directory, and was rejected. Astra round 1 found four
lifecycle bugs, all in signal handling (a process-group kill, a stale-pid kill,
a leaked helper, a racing one-second alarm); the signal machinery was removed.
Result: see the PR for the measured seconds. No model comparison or performance claim beyond tests.
Record: ogy-u5f62.
