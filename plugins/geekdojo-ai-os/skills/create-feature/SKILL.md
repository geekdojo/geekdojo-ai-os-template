---
name: create-feature
description: Shape one independently useful feature, identify its proposed stories and dependencies, then file the approved GitHub feature for dev-feature.
---

# Create a feature

Use the owner's AI OS Git root. Ask for it if unknown. Never use the plugin cache. Read `AGENTS.md` and follow `.ai-os/creating-work.md` through confirmation and filing.

- Use `.github/ISSUE_TEMPLATE/feature.md`. Confirm the product, domain, target repositories, beneficiary and one observable outcome. Ask what customers can still do if the feature is disabled. Check an existing Epic parent where applicable.
- Propose stories that can be checked separately. For each, name the user path, owner, affected files or contracts, shared test resources and actual prerequisites. Separate priorities from dependencies. Identify independent work and resolve cycles. Mark any unfiled stories as proposals.
- Ask how to prove the whole result on integrated code, including the previous behavior, rollback and any feature toggle. Cite the relevant product decision and engineering rule.
- Preview and seek permission for this one Feature only. Return its verified issue URL. Use `create-story` separately for each approved child with this parent, or link verified existing stories with permission. When ready, hand the URL to `dev-feature`. Never start the work here.
