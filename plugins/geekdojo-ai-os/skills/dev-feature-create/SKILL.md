---
name: dev-feature-create
description: Shape one independently useful feature, identify its proposed stories and dependencies, then file the approved GitHub feature for dev-feature.
---

# Create a feature

In a connected session, first run the assistant profile’s `geekdojo-ai-os/resolve-v1.py` with `python3 -I -B`, the host (`claude` or `codex`) and the session’s original folder. Use `CLAUDE_CONFIG_DIR` or `CODEX_HOME` (defaults `~/.claude` or `~/.codex`). Match the team, product and brain to the handoff. Stop on a conflict or missing connection. Follow [project routing](../../../../process/installations.md#connect) in the verified brain.

Use the owner's AI OS Git root. Ask for it if unknown. Never use the plugin cache. Read `AGENTS.md` and follow `process/creating-work.md` through confirmation and filing.

- Use `.github/ISSUE_TEMPLATE/feature.md`. Confirm the product, domain, target repositories, beneficiary and one observable outcome. Ask what customers can still do if the feature is disabled. Check an existing Epic parent where applicable.
- Propose stories that can be checked separately. For each, name the user path, owner and actual prerequisites. Inspect each repository’s conventions to identify likely edits, generated files and shared test resources. Record [paths and shared resources](../../../../process/scheduling.md#paths-and-shared-resources) in the private plan. Reuse the epic’s contract IDs and flag uncertain scope. Separate priorities from dependencies. Identify independent work and resolve cycles. Mark any unfiled stories as proposals.
- Check incoming dependencies from the epic and own the story dependency map. For each waiting item identify its direct prerequisites and the integration, test or owner decision that releases it. Order proposed children prerequisite first. Have `dev-story-create` or `dev-bug-create` apply each approved relationship as the children are filed. Verify actual GitHub **Blocked by** links and Project status with [process/dependencies.md](../../../../process/dependencies.md). Keep temporary file and test resource conflicts in the scheduling plan.
- Ask how to prove the whole result on integrated code, including the previous behavior, rollback and any feature toggle. Cite the relevant product decision and engineering rule.
- Preview and seek permission for this one Feature only. Return its verified issue URL. Use `dev-story-create` for a new capability and `dev-bug-create` for a separate defect. File each child separately with approval or link verified existing issues with permission. When ready, hand the URL to `dev-feature`. Never start the work here.
