---
name: dev-feature-close
description: On explicit owner request, close out a feature by checking its child issues and combined validation. Also used inside an authorized epic closeout. Leave GitHub closure to the owner.
---

# Close out a feature

In a connected session, first run the assistant profile’s `geekdojo-ai-os/resolve-v1.py` with `python3 -I -B`, the host (`claude` or `codex`) and the session’s original folder. Use `CLAUDE_CONFIG_DIR` or `CODEX_HOME` (defaults `~/.claude` or `~/.codex`). Match the team, product and brain to the handoff. Stop on a conflict or missing connection. Follow [project routing](../../../../process/installations.md#connect) in the verified brain.

Follow [manual closeout](../../../../process/closeout.md) in the trusted team AI OS root. Require an explicit owner request for this scope or a verified parent closeout that includes it. A request to check readiness is read-only. Never trigger from a completed development session, a merge, a passing test or the autonomy level.

For a top-level request, run `python3 scripts/closeout.py feature 'REF' --product PRODUCT`. When called within a parent closeout, reuse its inventory. Return findings to the parent without cleanup or additional prompts.

For each verified child, [check the work type](../../../../process/develop-one.md#check-the-work-type) and reuse the shared inventory. Run only the inspection portion of [dev-story-close](../dev-story-close/SKILL.md) for a story or [dev-bug-close](../dev-bug-close/SKILL.md) for a bug. Handle decisions and investigations on their own evidence. Hold unclear or conflicting items before cleanup. Apply the [feature checks](../../../../process/closeout.md#feature-and-epic-checks) to the integrated result. A clean list of children cannot establish that they work together. If later work invalidated a story, name the regression and retain the requested scope for fixes.

Only the top-level closeout performs the [second pass](../../../../process/closeout.md#handoff-and-safe-cleanup) after the entire requested scope has been checked. Report holds and stop when evidence or ownership is uncertain. Never merge, close GitHub issues, grant acceptance, archive a session or release from this skill.
