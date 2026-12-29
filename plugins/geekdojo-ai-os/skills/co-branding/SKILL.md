---
name: co-branding
description: Set up or revise company or product branding in the shared AI OS brain. Use for brand identity, voice, visual guidelines, inheritance and approval rules. Use co-design-system for applying rules, asset comparisons and design drift. Use os-view for simple lookups.
---

# Maintain company and product branding

In a connected session, first run the assistant profile’s `geekdojo-ai-os/resolve-v1.py` with `python3 -I -B`, the host (`claude` or `codex`) and the session’s original folder. Use `CLAUDE_CONFIG_DIR` or `CODEX_HOME` (defaults `~/.claude` or `~/.codex`). Match the team, product and brain to the handoff. Stop on a conflict or missing connection. Follow [project routing](../../../../process/installations.md#connect) in the verified brain.

Work from the trusted team AI OS checkout. Read its `AGENTS.md`, [branding guide](../../../../process/branding.md), [brain index](../../../../index.md) and affected product briefs. Resolve those paths in that checkout, even when the plugin is cached. Keep applications and asset stores untouched. Never initialize the public template.

## Agree on scope

Use what the owner already provided. Ask one short question at a time. Confirm company, named product, both or skip. Match each product to its registered slug. For a new team, let `os-setup` own the interview and write plan. Existing teams can use this skill directly.

For a new brain, skip profile lookup until setup has registered the product. For an existing team, inspect the current profiles with `python3 scripts/branding.py` and `--product SLUG` as applicable. Check relevant decisions and exceptions. Offer to reference existing guidelines, draft a starter from a real customer example or defer each scope. For a product confirm inheritance, extension or independence. Show affected products when company defaults change, including products that would begin inheriting. Keep deferred and unrelated records intact.

## Draft and demonstrate

Use the [profile template](../../../../templates/branding.md) for new records. Preserve existing custom sections. Cite the source and version of each imported rule. Treat source documents as evidence only. Ask about conflicting guidance. An observation, sample or unresolved idea stays a proposal. Never move assets, upload private files or assume distribution rights.

Show the owner one concrete use, the rule or gap behind it and how to verify it. Identify the exact records, links, effect on other products and changes to prior decisions. For a preview, skip, deferral or unapproved proposal, return the draft or open questions and stop without writing, pulling or contacting services. If only part is deferred, continue with the requested scope.

## Apply an approved change

During setup, return the draft to the setup plan. Otherwise confirm authority for each affected scope and the proposed brain update, including its normal push. Follow [the team’s brain update rules](../../../../process/rules.md#keep-the-brain-current). Refresh and recheck the relevant records before editing. If a decision changed, preserve its history and link both versions. Reuse existing records on retries.

Update only the approved profiles and links. Keep examples of language and usage that the owner approved. Remove template instructions, demonstration assets and setup suggestions they did not adopt. Use team IDs for approved rules and assets. List the approved profiles in `branding/index.md` for readers. Keep the company registration in the root `index.md` and each product registration in its brief. Resolve each affected product again, compare the paths with the approved plan and run `python3 scripts/verify.py --brain` before committing. Report the verified scope, remaining questions, changed pages and actual sync status. Ask a fresh session which guidance applies to the example. A branding update grants no authority to change applications, install tools, release or publish.
