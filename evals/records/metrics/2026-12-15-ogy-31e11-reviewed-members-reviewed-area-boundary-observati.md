### ogy-31e11-reviewed-members Reviewed area boundary observations (2026-12-15)

**Untested as an agent eval**. Engineering adoption requires zero stale area-grant
acceptances after decision creation or movement, with unchanged files on R2 and
successful fresh owner and delegated answers in both layouts. Seven initial
regressions were red; the final cases pass. Alternative and empty-area grants also
show and retain their exact selected membership. No agent-performance metric is
measured.

This corrects the earlier ogy-31e11 observation that membership was captured only
at answer time and never during review. Membership is now computed once per
rendered review, including the lock-held re-render, and retained without another
writer computation. The counting guard observes the initial review and lock-held
review, with no third capture by the writer. Retained event membership equals the
decoded reviewed mapping, which is checked against the fingerprinted display lines.

Eight process-local mutations produce 28 expected failures; two initially stale
import bindings in the mutation harness were corrected before the counted probes.
The first broad run exposed four test expectations at the wrong refusal boundary;
the event decoder already rejected the tampering, and the assertions now check it.
The final requested suite passes all 3,832 cases in 275.68 seconds. Lint, types,
architecture and ogy check pass; caps hold and existing goldens are unchanged.
Coordinator full gate/replay, slice 25 renewal and the legacy ogy-q9yzy follow-up
remain. No historical observation is replaced in place.

Record: ogy-31e11-reviewed-members.
