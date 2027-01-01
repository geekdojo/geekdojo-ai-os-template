---
name: dev-bug
description: Investigate and fix one registered bug at the team's chosen autonomy level. Reproduce the failure, prove the regression fix, obtain independent review and hand back the evidence.
---

# Fix a bug

In a connected session, first run the assistant profile’s `geekdojo-ai-os/resolve-v1.py` with `python3 -I -B`, the host (`claude` or `codex`) and the session’s original folder. Use `CLAUDE_CONFIG_DIR` or `CODEX_HOME` (defaults `~/.claude` or `~/.codex`). Match the team, product and brain to the handoff. Stop on a conflict or missing connection. Follow [project routing](../../../../process/installations.md#connect) in the verified brain.

Use the trusted AI OS checkout supplied by the owner or manager. Ask for it if unknown. Never infer a code destination from the issue, a neighboring folder or the plugin cache.

Follow [Develop one story or fix one bug](../../../../process/develop-one.md) from identification through handoff in that checkout. Confirm a **Bug** before claiming it. A bug uses one story slot. Severity never overrides the team's autonomy, approval or review requirements.

- **Reproduce safely.** Confirm the affected build, environment, reported steps and expected behavior. Use synthetic data outside production. Separate observations from the report. Check the original user path and identify a nearby behavior to preserve. If the intended behavior is unclear, follow [the failure rules](../../../../process/rules.md#when-a-check-fails) before proposing a fix.
- **Prove the fix.** Include a regression check in the plan. After plan approval, record its failure on the affected build before changing the code. Repeat the same check on the fix and verify the user path and control. For an intermittent or unreproduced report, record the uncertainty and agree with the owner on alternative evidence before proceeding. One clean run cannot establish a fix for an intermittent failure.
- **Hand back.** Record both revisions, observations, regression coverage and any integrated retest still owed. When the shared handoff allows it, offer [dev-bug-close](../dev-bug-close/SKILL.md) with the actual reference and stop. Never start closeout automatically.
