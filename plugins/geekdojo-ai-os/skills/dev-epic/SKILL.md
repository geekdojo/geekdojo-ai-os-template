---
name: dev-epic
description: Manage a multi-feature outcome across independent feature sessions, route decisions to one place and preserve a releasable product after every feature.
---

# Manage an epic

Use the owner's trusted AI OS Git root or the explicit path in the handoff. Ask for it if unknown. Read `AGENTS.md`, `.ai-os/rules.md`, the brain index, current principles, exceptions, program, product briefs and decisions. Use `.ai-os/templates/work.md` and `.ai-os/scheduling.md` from that checkout. Never use the plugin cache for project knowledge. Confirm the tracker independently from each registered application remote and branch. Use full repository identities for all claims. Run the scheduler from AI OS and tests in each application. Give every child the AI OS path and revision, applicable decisions, issue URL, explicit app targets and current base revisions. Stop on a missing or conflicting target.

Keep this session as the human's place to decide and resume. Feature managers run issue queues.

1. Claim the Epic with `python3 .ai-os/states.py claim EPIC_URL`. If it is not free, stop unless the owner or the person it is assigned to tells you here to resume it. Confirm the user outcome and open questions. Group features by domain. Give each a visible outcome, constraints, owner, dependent issues, validation and rollback. Resolve cycles by changing the split with the human. Show what remains usable if later features never start. Ask for approval of the breakdown before filing or changing scope.
2. Reconcile real tracker state with the default branch, PRs, active sessions and existing evidence. For each feature reserve the union of its paths and shared resources. Allocate the total team capacity across managers and builders. Use `python3 .ai-os/schedule.py PATH_TO_SNAPSHOT` to propose independent feature starts.
3. **Ask the human before starting each feature.** With authorization, reserve the scope and start a separate [dev-feature](../dev-feature/SKILL.md) session per ready feature. That session claims its Feature on the board. Supply its outcome, claims, budget, current base, decisions, stop conditions and reporting destination. Use explicit handoff briefs if there is no session tool. Keep all issue plan gates intact.
4. On events, verify child claims against evidence. Maintain one list of decisions with options, user impact, recommendation and blocked work. Record human rulings in the brain and push them, then relay them to affected children. Never count silence as approval. Resume by reconstructing claims and decisions from durable records.
5. At each integration boundary, verify the merged revision, compatibility, default behavior and rollback. For unfinished work, prove the previous flow still works with the flag off. Hold more work if the product cannot ship independently. Refresh dependencies and review the next proposed starts.
6. Walk the end-to-end outcome and reconcile every feature against its criteria. Set the Epic to Built and then Validated as the evidence allows. Hand back the evidence, unresolved risks and next decisions. Human owners control acceptance, release timing, publication, production and closure.
