---
name: dev-issue
description: Plan and implement one bounded story, defect or technical task with human plan approval, independent review and reproducible evidence.
---

# Work one issue

Read the [rules](../../../.ai-os/rules.md) and use a private copy of the [record](../../../.ai-os/templates/record.md) outside the change. Keep the full issue reference, or a local brief ID and owner if no tracker exists. Follow the parent's file and resource claims.

## Prove the problem and stop for the plan

1. Check current tracker state, blockers, existing work, repository instructions and the actual entry point. Reserve a separate branch and worktree from the agreed base. On a collision or an unmet dependency, report WAIT with the exact blocker.
2. Reproduce safely with synthetic inputs. Record expected and observed behavior. Propose scope, exclusions, relevant standards, files, compatibility, risks, rollback and numbered test cases. Include a case that fails before the fix, a control and a check through the user-facing path. For discovery, define the decision the evidence will inform.
3. Have a separate session challenge assumptions and test design when available. Resolve objections, call out open choices and present the plan with a version. **Wait for explicit human plan approval before implementation.** A parent assigning work does not approve this plan. If scope, interface or risk changes, return with the delta for approval.

## Build and check

4. Implement only the approved change. Demonstrate the failure with a regression test, then show it passing. Run the applicable project commands and `python3 .ai-os/verify.py --project`. Record failed attempts and missing coverage. Inspect the whole diff and stage only owned paths. Use a draft PR only if authorized.
5. Pin the full head and target branch tip. Give the [review brief](../../../.ai-os/templates/review.md) to a fresh non-author with an independent clean checkout. Use a second fresh verifier to reproduce the test cases when available. If independent sessions cannot be launched here, prepare the brief for a new session and stop at review pending. Never simulate another role's verdict.
6. Check the reviewer and verifier revisions, verify every case has an outcome and rerun the riskiest claim. Inspect actual CI logs and review comments using the [checks procedure](../../../.ai-os/checks.md). Track each finding, reproduction, impact, owner and resolution. Repair blockers within scope. Each changed head or base requires new evidence and fresh review. Escalate disputes to the human.

## Hand back

Report issue, branch, PR if any, both revisions, test results, links, findings, limits and the next human decision. In local-only work report CI unavailable. Stop for human review and merge. After a confirmed integration, return the merge commit and any remaining validation to the manager. Never infer acceptance, closure or release.
