---
name: dev-story
description: Implement one registered story at the team's chosen autonomy level. Verify the new behavior against its acceptance cases, obtain independent review and hand back the result.
---

# Develop a story

In a connected session, first run the assistant profile’s `geekdojo-ai-os/resolve-v1.py` with `python3 -I -B`, the host (`claude` or `codex`) and the session’s original folder. Use `CLAUDE_CONFIG_DIR` or `CODEX_HOME` (defaults `~/.claude` or `~/.codex`). Match the team, product and brain to the handoff. Stop on a conflict or missing connection. Follow [project routing](../../../../process/installations.md#connect) in the verified brain.

Use the trusted AI OS checkout supplied by the owner or manager. Ask for it if unknown. Never infer a code destination from the issue, a neighboring folder or the plugin cache.

Follow [Develop one story or fix one bug](../../../../process/develop-one.md) from identification through handoff in that checkout. Confirm a **Story** before claiming it. Apply the team's autonomy, approval and review requirements at every step. Use the following checks within that process.

- **Plan.** Identify who needs the change, what they can do afterward and what stays unchanged. Map each numbered acceptance case to an input, expected result and test. Show the current result or where an absent capability prevents the task.
- **Build and test.** After plan approval, capture the missing behavior in a failing check. Implement the smallest approved change. Verify the new behavior, an ordinary control, a boundary or adverse input and the real entry point. Record actual results and tested revisions for each case.
- **Hand back.** Identify any cases reserved for combined validation. Report unrelated defects under [the failure rules](../../../../process/rules.md#when-a-check-fails). When the shared handoff allows it, offer [dev-story-close](../dev-story-close/SKILL.md) with the actual reference and stop. Never start closeout automatically.
