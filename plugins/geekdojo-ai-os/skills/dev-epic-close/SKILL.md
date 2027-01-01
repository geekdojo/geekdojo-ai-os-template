---
name: dev-epic-close
description: On explicit owner request, close out an epic by checking its features, stories, bug fixes and cross-feature validation. Leave GitHub closure and acceptance to the owner.
---

# Close out an epic

In a connected session, first run the assistant profile’s `geekdojo-ai-os/resolve-v1.py` with `python3 -I -B`, the host (`claude` or `codex`) and the session’s original folder. Use `CLAUDE_CONFIG_DIR` or `CODEX_HOME` (defaults `~/.claude` or `~/.codex`). Match the team, product and brain to the handoff. Stop on a conflict or missing connection. Follow [project routing](../../../../process/installations.md#connect) in the verified brain.

Follow [manual closeout](../../../../process/closeout.md) in the trusted team AI OS root. Require an explicit owner request for this scope. A request to check readiness is read-only. Never trigger from a completed development session, a merge, a passing test or the autonomy level.

For a top-level request, run `python3 scripts/closeout.py epic 'REF' --product PRODUCT`. Keep one inventory for the entire epic.

For each verified feature run the inspection portion of [dev-feature-close](../dev-feature-close/SKILL.md) with the same inventory. It in turn applies the issue checks. Apply the [epic checks](../../../../process/closeout.md#feature-and-epic-checks) to the final customer outcome. Compare the features that share contracts or resources, especially ones validated on earlier builds. If a feature has broken an earlier story, report exactly which test needs repeating and keep the work available.

Only the top-level closeout performs the [second pass](../../../../process/closeout.md#handoff-and-safe-cleanup) after the entire requested scope has been checked. Report holds and stop when evidence or ownership is uncertain. Never merge, close GitHub issues, grant acceptance, archive a session or release from this skill.
