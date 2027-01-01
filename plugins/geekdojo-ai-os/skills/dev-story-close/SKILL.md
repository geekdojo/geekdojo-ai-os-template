---
name: dev-story-close
description: On explicit owner request or within an authorized parent closeout, verify one story against its acceptance cases and check the handoff and cleanup.
---

# Close out a story

In a connected session, first run the assistant profile’s `geekdojo-ai-os/resolve-v1.py` with `python3 -I -B`, the host (`claude` or `codex`) and the session’s original folder. Use `CLAUDE_CONFIG_DIR` or `CODEX_HOME` (defaults `~/.claude` or `~/.codex`). Match the team, product and brain to the handoff. Stop on a conflict or missing connection. Follow [project routing](../../../../process/installations.md#connect) in the verified brain.

Require an explicit owner request for this scope or a verified parent closeout that includes it. A request to check readiness is read-only. Never trigger from a completed development session, a merge, a passing test or the autonomy level.

Follow [Close out one story or bug](../../../../process/close-one.md) in the trusted team AI OS root. Confirm the issue is a **Story** before inspecting the evidence. During the inspection, match each approved acceptance case to results on the integrated revision of every affected application. Check the new user path, preserved behavior and boundary cases. Confirm that later changes have not invalidated those results.

Return gaps to the owner or parent manager. Keep the work available if evidence is missing. Only the authorized top-level closeout can perform the [second pass](../../../../process/closeout.md#handoff-and-safe-cleanup). Never accept work or close GitHub issues.
