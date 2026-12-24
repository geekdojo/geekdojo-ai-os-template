---
name: os-setup
description: Inspect a new or existing repository and configure its agent instructions, project context and verification commands. Start here before the first issue.
---

# Configure one project

1. Identify the intended Git root, current branch, upstream default branch and local changes. Read existing AGENTS.md, CLAUDE.md, contribution instructions, manifests, tests, workflows, release triggers and [.ai-os/setup.md](../../../.ai-os/setup.md). Inspect configuration as data before running project code. Never print secret values.
2. Give a read-only inventory. Separate discovered facts from missing choices. Identify the owner for decisions, source of work state, authoritative docs, affected runtimes, real build and test commands, expected CI names, release side effects and boundaries for external actions. Ask only for consequential missing choices. For a preview or an empty starter, give exact next steps and stop without edits.
3. Propose the smallest patch and checks. Preserve existing instructions, CI, project metadata and license. Show conflicts for human resolution. Keep human plan approval, review and merge. Wait for approval of these edits. Never change remotes, settings, credentials, permissions, installed tools or publication behavior as part of setup.
4. On approval, fill the project context, integrate missing instruction pointers and configure project commands as argument arrays in `.ai-os/project.json`. Keep any existing test workflow. For an approved new workflow, use read-only access, no secrets, and run the strict project check on the reviewed head. Do not substitute example checks for project tests.
5. Run `python3 .ai-os/verify.py --project` from the root in a trusted environment. Check counts and evidence of a meaningful failure and recovery in an isolated copy. Report the diff, exact commands and outcomes, what remains local, missing CI evidence and the first small issue to try. If there are no real commands or no suitable environment, mark setup incomplete and say what would unblock it.
