---
name: create-epic
description: Interview the owner about a customer goal, split it into releasable features, and file a single approved GitHub epic for dev-epic.
---

# Create an epic

Find the owner's AI OS Git root or ask for it. Never read product decisions from a plugin cache. Read `AGENTS.md` and follow `.ai-os/creating-work.md` through confirmation and filing.

- Use `.github/ISSUE_TEMPLATE/epic.md`. Start with the customer, present workaround, desired outcome and observable success. Question omitted users, permissions, handoffs and tradeoffs before drafting. Identify decisions the owner must make and what can wait.
- Propose domain-specific Features. Name the product, repositories, stakeholders and boundaries. Describe what customers gain after each feature and what still works if development stops there. Resolve dependency cycles, competing resources and rollout risks. Keep Stories under Features. Distinguish proposed work from verified issues.
- Include acceptance cases across the outcome and recovery at each release boundary. Ask the owner to challenge missing needs and cut distractions.
- Seek permission to create only this Epic. Return its actual URL. Use `create-feature` for individual approved children with that parent. A filed Epic grants no authority to start a feature. Hand the URL to `dev-epic` separately.
