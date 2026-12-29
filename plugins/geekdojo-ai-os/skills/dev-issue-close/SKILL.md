---
name: dev-issue-close
description: Close out one story or bug only when the owner explicitly requests it or an authorized parent closeout includes it. Review validation, handoff and safe session cleanup. Leave GitHub closure to the owner.
---

# Close out an issue

In a connected session, first run the assistant profile’s `geekdojo-ai-os/resolve-v1.py` with `python3 -I -B`, the host (`claude` or `codex`) and the session’s original folder. Use `CLAUDE_CONFIG_DIR` or `CODEX_HOME` (defaults `~/.claude` or `~/.codex`). Match the team, product and brain to the handoff. Stop on a conflict or missing connection. Follow [project routing](../../../../process/installations.md#connect) in the verified brain.

Follow [manual closeout](../../../../process/closeout.md) in the trusted team AI OS root. Require an explicit owner request for this scope or a verified parent closeout that includes it. A request to check readiness is read-only. Never trigger from a completed development session, a merge, a passing test or the autonomy level.

For a top-level request, run `python3 scripts/closeout.py issue 'REF' --product PRODUCT`. When called within a parent closeout, reuse its inventory. Return findings to the parent without cleanup or additional prompts.

Apply the [issue checks](../../../../process/closeout.md#issue-checks) to this issue and every target it changed. Verify any manager's batch evidence still covers this story. For a bug, verify the original reproduction and regression check on the integrated fix, or the agreed alternative evidence for an intermittent failure. Name the exact validation owed, including anything deployed without evidence. If another change broke the story, retain the worktree and flag the affected checks and owner. Preserve the prior results as history.

Always [reconcile worktrees](../../../../process/closeout.md#handoff-and-safe-cleanup) for every affected application, even if `dev-issue` reported successful cleanup. Include the builder and any leftover reviewer or verifier copies. When working under a parent, return the checked inventory and the proposed cleanup. During the authorized second pass, the top-level session removes eligible leftovers and records what was kept and why.

Only the top-level closeout performs the [second pass](../../../../process/closeout.md#handoff-and-safe-cleanup) after the entire requested scope has been checked. Report holds and stop when evidence or ownership is uncertain. Never merge, close GitHub issues, grant acceptance, archive a session or release from this skill.
