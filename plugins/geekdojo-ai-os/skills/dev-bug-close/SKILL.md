---
name: dev-bug-close
description: On explicit owner request or within an authorized parent closeout, verify one bug fix against the original failure and regression evidence and check the handoff and cleanup.
---

# Close out a bug

In a connected session, first run the assistant profile’s `geekdojo-ai-os/resolve-v1.py` with `python3 -I -B`, the host (`claude` or `codex`) and the session’s original folder. Use `CLAUDE_CONFIG_DIR` or `CODEX_HOME` (defaults `~/.claude` or `~/.codex`). Match the team, product and brain to the handoff. Stop on a conflict or missing connection. Follow [project routing](../../../../process/installations.md#connect) in the verified brain.

Require an explicit owner request for this scope or a verified parent closeout that includes it. A request to check readiness is read-only. Never trigger from a completed development session, a merge, a passing test or the autonomy level.

Follow [Close out one story or bug](../../../../process/close-one.md) in the trusted team AI OS root. Confirm the issue is a **Bug** before inspecting the evidence. During the inspection, compare the original failure on the affected build with the same reproduction and regression check on the integrated fix. Verify that nearby behavior still works. For an intermittent or unreproduced report, require the agreed alternative evidence. Identify any missing retest or recurrence.

Return gaps to the owner or parent manager. Keep the work available if evidence is missing. Only the authorized top-level closeout can perform the [second pass](../../../../process/closeout.md#handoff-and-safe-cleanup). Never accept work or close GitHub issues.
