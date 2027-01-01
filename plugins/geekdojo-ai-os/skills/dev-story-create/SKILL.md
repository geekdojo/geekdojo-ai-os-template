---
name: dev-story-create
description: Guide a product owner through one GitHub story with an observable outcome, then file only the approved issue and return its URL for dev-story.
---

# Create a story

In a connected session, first run the assistant profile’s `geekdojo-ai-os/resolve-v1.py` with `python3 -I -B`, the host (`claude` or `codex`) and the session’s original folder. Use `CLAUDE_CONFIG_DIR` or `CODEX_HOME` (defaults `~/.claude` or `~/.codex`). Match the team, product and brain to the handoff. Stop on a conflict or missing connection. Follow [project routing](../../../../process/installations.md#connect) in the verified brain.

From the owner's AI OS Git root, read `AGENTS.md` and `process/creating-work.md` and follow its interview, confirmation and filing steps. If the current root is an app, ask for the AI OS checkout or use the explicitly handed-off path. Never use a cached plugin directory as the brain.

- For a reported failure of existing behavior, use [dev-bug-create](../dev-bug-create/SKILL.md) to check for existing work before drafting.
- Use `.github/ISSUE_TEMPLATE/story.md`. Ask who needs to do what, why it matters and how to see the difference. Ask for one small invented input and the expected result. When a capability does not exist yet, describe the missing behavior and where the first check will run.
- Name the product, exact target application and branch separately from the tracker. State what stays untouched. Identify dependencies and recovery. A first standalone story needs no parent. Otherwise verify its parent is the appropriate Feature. If the scope spans independently useful outcomes, propose a split and wait.
- Include numbered cases for the missing or failing behavior, an ordinary control, a boundary or adverse input and the real user path. Check the plan against an applicable engineering principle and a product decision. If either is missing, show the gap.
- Check prerequisites against the parent breakdown. Preview the issue, parent, board and dependency changes together. Use [process/dependencies.md](../../../../process/dependencies.md) to set and verify every approved GitHub **Blocked by** link and the waiting card's status. Tell the manager which links are still pending. Hand back the actual verified URL for [dev-story](../dev-story/SKILL.md) and stop.
