### ogy-hn7vi Publication root-identity observations (2026-12-15)

Primary metric: root-identity regression failures, adoption at zero. Unchecked
control: 2/2 ambiguous-layout command cases fail, 4/4 normal-layout controls pass.
Treatment: 8/8 scenarios pass, including two planned-directory controls; refusal
preserves bytes, directories and modes and never calls journal persistence.
Pre-check deletion mutation: 2/2 repros fail again. This is deterministic
engineering evidence, untested as an agent eval; no capture-quality metric or
stochastic runs are claimed. Final four-worker selection: 4,610/4,610 pass
(320.62 seconds). Concurrent publication runs: 110/110 and 110/110 pass (48.02
and 47.98 seconds), each with its own private TMPDIR. Lint, typecheck, eight
architecture contracts and ogy check pass. Requested checks support adoption;
coordinator full gate and integration remain outstanding.
Record: ogy-hn7vi.
