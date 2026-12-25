---
name: dev-feature
description: Coordinate separate issue sessions for one feature, schedule independent changes, hold conflicts and verify the combined behavior.
---

# Manage a feature

Use the owner's trusted AI OS Git root or the explicit path in the handoff. Ask for it if unknown. Read `AGENTS.md`, `.ai-os/rules.md`, the brain index, current principles, exceptions, program, product briefs and decisions. Use `.ai-os/templates/work.md` and `.ai-os/scheduling.md` from that checkout. Never use the plugin cache for project knowledge. Confirm the tracker independently from each registered application remote and branch. Use full repository identities for all claims. Run the scheduler from AI OS and tests in each application. Give every child the AI OS path and revision, applicable decisions, issue URL, explicit app targets and current base revisions. Stop on a missing or conflicting target.

Stay in the managing session. Let each child own its plan, edits, verification and handoff.

1. Confirm the feature's user outcome, acceptance cases, exclusions, approved scope and release boundary. Read the tracker, current default branch, prior handoffs and active claims. Resolve missing children, product decisions or ambiguous ownership with the human or epic manager. Do not file new work without permission.
2. Build a temporary snapshot covering all competitors, prerequisites, file trees, shared contracts, services and the authorized capacity. Respect an epic manager's reservations. Run `python3 .ai-os/schedule.py PATH_TO_SNAPSHOT` from the root. Report what can start together and why the rest waits. Reject cycles. Ask before expanding the assigned scope.
3. Claim each authorized START item before launching a separate [dev-issue](../dev-issue/SKILL.md) session and worktree. Give it the issue, approved boundaries, current base, reserved paths and resources, test expectations, return address and stop condition. Start independent sessions asynchronously. When dispatch is unavailable, give the human one copyable brief per ready item. Leave unclaimed items queued.
4. On a child report, read the PR, tracker, review and test evidence yourself. Keep a claim while the child waits for review. Escalate unplanned overlap immediately. Resume unaffected sessions. Verify the actual merge and any prerequisite validation before releasing dependent work on a refreshed base. Rebuild the snapshot after each event. A timer, a closed issue or an open green PR never releases a dependency.
5. Run the combined feature through its user path on the integrated revision. Compare every acceptance case, including fallback or flag-off behavior. Report children, evidence, remaining reservations, unfiled findings and decisions to the epic or human. Stop for human acceptance. Leave release and issue closure to the owner.
