---
name: dev-epic-create
description: Interview the owner about a customer goal, split it into releasable features, file one approved GitHub epic and coordinate feature dependencies for dev-epic.
---

# Create an epic

In a connected session, first run the assistant profile’s `geekdojo-ai-os/resolve-v1.py` with `python3 -I -B`, the host (`claude` or `codex`) and the session’s original folder. Use `CLAUDE_CONFIG_DIR` or `CODEX_HOME` (defaults `~/.claude` or `~/.codex`). Match the team, product and brain to the handoff. Stop on a conflict or missing connection. Follow [project routing](../../../../process/installations.md#connect) in the verified brain.

Find the owner's AI OS Git root or ask for it. Never read product decisions from a plugin cache. Read `AGENTS.md` and follow `process/creating-work.md` through confirmation and filing.

- Use `.github/ISSUE_TEMPLATE/epic.md`. Start with the customer, present workaround, desired outcome and observable success. Question omitted users, permissions, handoffs and tradeoffs before drafting. Identify decisions the owner must make and what can wait.
- Propose domain-specific Features. Name the product, repositories, stakeholders and boundaries. Describe what customers gain after each feature and what still works if development stops there. Resolve dependency cycles, competing resources and rollout risks. Keep Stories and related Bugs under Features. Distinguish proposed work from verified issues.
- Compare [paths and shared resources](../../../../process/scheduling.md#paths-and-shared-resources) across the proposed features. Agree on one resource ID for each shared contract, even across repositories. Pass those IDs to the feature planners. Keep temporary reservations separate from GitHub blockers.
- Own the feature dependency map. Show which features can start together and what each waiting feature needs. File prerequisites first through `dev-feature-create`. For each separately approved child, pass its parent and prerequisites to that skill, then verify the native GitHub **Blocked by** links and Project status using [process/dependencies.md](../../../../process/dependencies.md). Track pending links until both endpoints exist. A hold on a feature covers all its children.
- Include acceptance cases across the outcome and recovery at each release boundary. Ask the owner to challenge missing needs and cut distractions.
- Seek permission to create only this Epic. Return its actual URL. Use `dev-feature-create` for individual approved children with that parent. A filed Epic grants no authority to start a feature. Hand the URL to `dev-epic` separately.
