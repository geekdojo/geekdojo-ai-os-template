# Working in this repository

Read [the project rules](.ai-os/rules.md) and [project context](.ai-os/knowledge/index.md) before planning changes. Respect any more specific instructions for the files you touch. Get human approval on the plan before implementation. Leave review and merge to a human by default.

From the root, run `python3 .ai-os/verify.py` on a trusted starter checkout. Application changes require `python3 .ai-os/verify.py --project`. Look in `.agents/skills/` for os-setup, dev-issue, dev-feature and dev-epic. Use the matching SKILL.md directly if skill discovery is unavailable.
