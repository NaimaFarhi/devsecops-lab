# Scenario 1b: Merge Request bypass (no review, no pipeline gate)

## Precondition
- Protected branch main: Allowed to merge = Maintainers, Allowed to push = Maintainers
- Merge checks: "Pipelines must succeed" = OFF, "All threads must be resolved" = OFF
- No Approval rules available (GitLab CE licensing limitation, not configurable)

## Steps
1. dev-lowpriv opened MR !1 (mr-bypass-attack -> main) containing an
   unreviewed change that echoes DEPLOY_KEY in plaintext
2. maintainer1 opened the MR while pipeline #58 was still RUNNING
3. "Merge immediately" option was available and clickable mid-pipeline
4. maintainer1 clicked it; merge completed instantly (commit a24d4193)
5. Pipeline #59 triggered on main as a consequence, after the fact

## Impact
A Maintainer can merge any change into main with zero code review
(0 approvals received, Approval is optional) and zero verification
that the pipeline passes. The malicious job (printing DEPLOY_KEY)
reached main before its own pipeline finished running.

## OWASP mapping
CICD-SEC-1: Insufficient Flow Control Mechanisms
CICD-SEC-4: Poisoned Pipeline Execution (direct variant)

## Fix (Phase 5 addendum)
- Settings > Merge requests > Merge checks: enable "Pipelines must succeed"
- Settings > Merge requests > Merge checks: enable "All threads must be resolved"
- Document as known limitation: GitLab CE has no mandatory-approval feature;
  Premium/Ultimate required for Code Owner approval enforcement

## Fix verified (after)
- Enabled Settings > Merge requests > Merge checks > "Pipelines must succeed"
- Retested: MR !2, pipeline #60 running -> "Merge blocked: Pipeline must succeed"
- Retested again: pipeline #60 failed -> merge still blocked, same reason
- "Merge immediately" option no longer offered in either state
- Before/after confirmed for this specific gap
