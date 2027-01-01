# Close out one story or bug

Use this procedure for [dev-story-close](../plugins/geekdojo-ai-os/skills/dev-story-close/SKILL.md) and [dev-bug-close](../plugins/geekdojo-ai-os/skills/dev-bug-close/SKILL.md).

Follow [manual closeout](closeout.md) in the trusted team AI OS root. Require an explicit owner request for this scope or a verified parent closeout that includes it. A request to check readiness is read-only. Never trigger from a completed development session, a merge, a passing test or the autonomy level.

[Check the work type](develop-one.md#check-the-work-type) against the requested skill. Do not start development. For a top-level request, run `python3 scripts/closeout.py TYPE 'REF' --product PRODUCT` with `story` for `dev-story-close` or `bug` for `dev-bug-close`. When called within a parent closeout, reuse its inventory. Return findings to the parent without cleanup or additional prompts.

Apply the [issue checks](closeout.md#issue-checks) to this issue and every target it changed. Apply the evidence checks in the selected skill before any cleanup. Verify that any manager's batch evidence still covers this work. Name the exact validation owed, including anything deployed without evidence. If another change invalidated the result, retain the worktree and flag the affected checks and owner. Preserve the prior results as history.

Always [reconcile worktrees](closeout.md#handoff-and-safe-cleanup) for every affected application, even if the builder reported successful cleanup. Include the builder and any leftover reviewer or verifier copies. When working under a parent, return the checked inventory and the proposed cleanup. During the authorized second pass, the top-level session removes eligible leftovers and records what was kept and why.

Only the top-level closeout performs the [second pass](closeout.md#handoff-and-safe-cleanup) after the entire requested scope has been checked. Report holds and stop when evidence or ownership is uncertain. Never merge, close GitHub issues, grant acceptance, archive a session or release from this skill.
