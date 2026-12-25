---
name: create-story
description: Guide a product owner through one GitHub story with an observable outcome, then file only the approved issue and return its URL for dev-issue.
---

# Create a story

From the owner's AI OS Git root, read `AGENTS.md` and `.ai-os/creating-work.md` and follow its interview, confirmation and filing steps. If the current root is an app, ask for the AI OS checkout or use the explicitly handed-off path. Never use a cached plugin directory as the brain.

- Use `.github/ISSUE_TEMPLATE/story.md`. Ask who needs to do what, why it matters and how to see the difference. Ask for one small invented input and the expected result. When a capability does not exist yet, describe the missing behavior and where the first check will run.
- Name the product, exact target application and branch separately from the tracker. State what stays untouched. Identify dependencies and recovery. A first standalone story needs no parent. Otherwise verify its parent is the appropriate Feature. If the scope spans independently useful outcomes, propose a split and wait.
- Include numbered cases for the missing or failing behavior, an ordinary control, a boundary or adverse input and the real user path. Check the plan against an applicable engineering principle and a product decision. If either is missing, show the gap.
- Preview the whole issue. Follow the shared approval gates for creation, parent and board. Hand back the actual verified URL for `dev-issue` and stop.
