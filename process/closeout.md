# Close out development work when the owner asks

Development and closeout are separate requests at every [autonomy level](autonomy.md), including Direct. An approved plan, merge, test result, label, timer or agent message never starts closeout. **A question about readiness is strictly read-only.** Inspect existing handoffs, live references and available session state. Skip pulls, claims, edits, cleanup and messages to other workers. Report proposed corrections or follow-ups to the owner. This limit applies throughout every child check. Do not tidy up because a session went quiet.

## Hand back without closing

At the end of development, save the current [private handoff](records.md). Keep the builder’s branch, worktree, review history and evidence available through combined validation. Both `dev-story` and `dev-bug` can [retire finished review and verification copies](../templates/review.md#retire-a-review-worktree) after saving their results. That housekeeping never starts closeout. A completed builder can return its story slot without deleting a worktree. Keep resource reservations while the contributor still uses them. Follow [scheduling](scheduling.md) before starting other work.

A child reports to its manager. The manager gives the owner one summary for the requested scope. Follow the [user update rule](rules.md#keep-drafts-out-of-user-updates) in every summary, including a read-only readiness check. Identify unfinished work by issue and remaining action. If the work is ready, offer the matching command once, with the actual reference, and stop. If a check, decision or regression is outstanding, name it and who's responsible instead. A feature may still need cross-feature tests even though all its stories are Built.

> The dashboard checks passed on the integrated build. Ready to run `dev-feature-close #42` when you are.

If another feature breaks that dashboard tomorrow, keep the earlier results as history. Mark the affected evidence stale in the private record, identify the affected stories and inform their manager. Recheck affected claims and dependencies. Hand the problem back to development. A closeout request alone never authorizes a repair. During development, stay within approved scope and ask about changed scope or access. Reopen a closed GitHub issue only with express owner authorization. Repeat the affected checks on the new integrated build and update the parent evidence. Do not repeat an unrelated check whose inputs, revision and coverage remain valid.

## Inspect the whole request

Only the owner can request closeout. For a readiness question, use only the read-only parts of the following inspection. The owner can request a single story or bug, a feature or an entire epic. A request for a parent covers **inspection of its children**, including children with prior handoffs. Use `dev-story-close` for a story and `dev-bug-close` for a defect. Both inspect a single issue. Use `dev-feature-close` or `dev-epic-close` for a parent. Run the matching inventory command once from the trusted AI OS checkout. Verify the product, tracker, actual targets and authorized scope first.

```sh
python3 scripts/closeout.py story '#21' --product dispatch
python3 scripts/closeout.py bug '#22' --product dispatch
python3 scripts/closeout.py feature '#42' --product dispatch
python3 scripts/closeout.py epic '#80' --product dispatch
```

The reader makes no changes. It checks GitHub and flags issues reopened since the last Project status update, even if the card still says Validated. For any reopened issue, check the new validation against the displayed time. A later card update alone cannot prove a fix. Review local worktrees, test results and active sessions separately. A REVIEW row calls for evidence. A HOLD row calls for investigation. Exit 0 still requires human or agent review of the evidence. Exit 1 reports holds. Exit 2 means the inspection is incomplete. Never infer completion from a missing card or a closed issue.

Use the verified hierarchy once, children first. Reuse the same inventory and issue references in the child procedures. Do not start one new session per child or run cleanup as each child returns. A child omitted from the authorized plan, a missing expected child or inaccessible evidence needs reconciliation before closeout.

### Issue checks

1. **Validation owed comes first.** Match the user outcome, acceptance cases, current target revisions and dependent features against [recorded evidence](records.md). Check the actual PR and integration on every target's default branch, the required review, CI and tests. A combined test can cover several stories when it names the cases and revisions. For a bug, verify the approved regression check or the agreed alternative for an intermittent failure on the integrated revision. A passing build alone cannot prove behavior. Flag any shipped work with missing validation first, including release and missing check. Never infer acceptance.
2. **Check for new work.** Review subsequent edits, reopened issues, owner decisions, pending fixes, blockers and comments. Compare the latest surface, contracts, data and environment with the tested ones. If an interaction may invalidate a result, identify the exact test owed. Check open PRs and verify an explicit disposition for superseded or dropped work. Decisions require the owner's recorded answer. A decision or investigation can have its own outcome and evidence without a code change.
3. **Check ownership.** Reconcile the session and handoff against the actual local checkouts, branches, assignments, running tasks and reservations. In every affected application clone compare `git worktree list --porcelain`, the [review worktree inventory](../templates/review.md#retire-a-review-worktree) and the private handoff. Include all rounds even if a previous session reported cleanup. Silence alone cannot free a slot. During an authorized closeout, ask a reachable worker for status once if it stopped without a report. If the worker's status is uncertain, retain the work and report it. Do not take over another contributor's task.
4. **Keep the next step recoverable.** Keep the validated revisions, current status, outstanding findings, next owner and exact next action in the private record. Save lasting decisions and rationale in the brain under the normal [rules](rules.md). Keep live state in the tracker. When records disagree, identify the evidence and correction needed. Observe the existing permissions for any change. Never fabricate a result, post a private record publicly or open a duplicate issue.

### Feature and epic checks

- **Feature.** Apply the issue checks to each child. Confirm that the integrated user path, fallback behavior and required functional test batch still work together. Record which revisions and children that batch covered. Name any remaining dependency on another feature.
- **Epic.** Apply the feature checks to each feature, then inspect the customer outcome across features, including previously passing features affected by later changes. Verify release boundaries, recovery and unresolved owner decisions. Report the affected branch of the tree, even when other features passed.

## Handoff and safe cleanup

Give one concise report with validation owed, unfinished work, proposed cleanup and decisions required. A report-only request stops here, even if everything passed. Identify each outstanding item by repository and number with its owner and next check. If a descendant needs more work or a parent check fails, keep the requested scope available for fixes. Update the handoff within existing permissions and stop before cleanup.

If the owner requested closeout and the evidence is current, check the live references again before cleanup. A changed revision, reopened story, new owner or resumed worker invalidates the affected result. Stop on uncertainty. At Assist or where a human owns implementation, give the report and proposed steps only.

- Only clean up resources proven to belong to this session or explicitly handed to this closeout by the owning session. Verify no active session, review, validation batch or open PR still uses them. Leave the main checkout, application data, private records, shared infrastructure and other people's work untouched.
- **Reviewer and verifier leftovers.** For each issue in scope, repeat the [review worktree check and removal](../templates/review.md#retire-a-review-worktree) on every affected clone. Use the original ID only after verifying saved evidence and worker release. Include interrupted sessions. Skip an already removed ID. Keep a replacement found at the same path. Report any unknown registration, missing evidence or ambiguous older checkout. Never infer ownership from a folder name.
- **Builder worktrees.** For each one, verify the exact repository, branch, path and revision with `git worktree list --porcelain`. Keep any dirty, locked, moved or repurposed checkout. Check tracked, untracked and ignored files with `git -C "$BUILDER_DIR" status --porcelain --untracked-files=all --ignored --ignore-submodules=none` and stop on any output or error. Verify the exact tip is safely integrated or preserved on the intended remote. If a squash or rebase makes this uncertain, keep the worktree and report why. Use only ordinary `git worktree remove` and, if safe, `git branch -d` for a local merged branch. Never force, reset, prune broadly, delete remote branches or discard an unpushed change.
- Remove only individually identified throwaway files or local test resources that are safe to discard under team rules. Never delete a shared environment, volume, evidence or needed credential. Keep ambiguous resources and list them for the owner.

Finish with what was verified, what was retained or removed and where to resume. Record only newly changed facts. Reruns recheck live state and reuse still-valid evidence without duplicating comments, records or cleanup. Closeout never archives a chat, merges a PR, marks Accepted, closes GitHub issues, publishes or releases. Those actions need their own authority and workflow.
