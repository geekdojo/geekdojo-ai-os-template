# Share custom skills with your company

Keep team routines in a second plugin beside `plugins/geekdojo-ai-os/` in your private or organization-internal AI OS repository. Each plugin has its own name, skill folders and version. Claude Code and Codex share one copy of each skill. Everyone with repository access can read the files. Keep customer data, credentials and private working notes out of them.

## Choose the first routine

During `os-setup`, choose whether to share company skills. Skip it to keep just Geekdojo AI OS. An existing team can start here any time, without running setup again. One company plugin can hold many skills.

Ask for the company's name, a short plugin name, a real task, the input, expected result and actions the assistant must leave to a person. Review these instructions with the owner. Use lowercase letters, numbers and single hyphens for names, up to 64 characters. Pick names distinct from existing plugins and skills.

For example, Dispatch wants a draft for the next shift. Its owner reviews a file called `shift-handoff.md` outside the checkout. Use the team's actual routine in a working brain. Keep this example for practice.

```markdown
---
name: shift-handoff
description: Draft a shift handoff from the dispatch notes I provide.
---

Group open deliveries by depot. For each one, list the delivery ID,
next action, owner and due time. Mark missing details as unknown.
Omit completed deliveries. If none are open, say so.
Use only the notes provided. Return a draft in chat.
Never send messages or update a tracker.
```

## Preview and verify

From the trusted AI OS root, inspect the setup script and preview the changes. Substitute your own names and reviewed file. This command makes no changes to the checkout.

```sh
python3 scripts/company_setup.py dispatch-team --author Dispatch --skill ../shift-handoff.md
```

Review the proposed paths and skill text. The helper creates four files and updates two catalogs.

- `plugins/dispatch-team/skills/shift-handoff/SKILL.md` holds the approved instructions.
- `plugins/dispatch-team/.claude-plugin/plugin.json` and `plugins/dispatch-team/.codex-plugin/plugin.json` both start at `0.1.0`.
- `.ai-os/company-plugin.json` declares `{"name":"dispatch-team","skills":["shift-handoff"]}`.
- `.claude-plugin/marketplace.json` and `.agents/plugins/marketplace.json` each gain a local entry. Keep the team’s marketplace name and every existing registration.

With approval, run the same command with `--apply`. If a plugin or its records already exist, inspect them and follow [Change a skill](#change-a-skill). Never overwrite an existing plugin to resume setup.

```sh
python3 scripts/company_setup.py dispatch-team --author Dispatch --skill ../shift-handoff.md --apply
python3 scripts/verify.py --brain
```

During initial setup, finish the brain before the verification step. Check new files as well as the diff. Review what the skill can read and change, including any scripts it references. Include all six approved paths in the team repository, especially the hidden `.ai-os/company-plugin.json` that turns on company checks. Confirm [CI](setup.md#check-a-plugin-change) reports both plugin names on that revision before asking others to install. It checks both manifests, the declared inventory and the installed copies. It cannot judge the quality of a handoff.

## Install on each computer

First join the team with `welcome` or [connect Geekdojo AI OS](setup.md#install-geekdojo-ai-os). In the trusted team clone, check the repository and GitHub account, then run `git pull --ff-only`. Review the company manifests, instructions and scripts. A team may share the plugin even if you choose to leave it off on your computer.

Preview the connection for your assistant. Replace `claude` with `codex` for Codex.

```sh
python3 scripts/installations.py connect claude --company
```

Review the named marketplace and every affected [project connection](installations.md#connect) for this team. With the user’s consent, repeat with `--apply`. Keep unrelated teams unchanged. Stop if the source or the account differs from the intended one.

Check both plugins are enabled at their expected versions. Start a new session. Try `/dispatch-team:shift-handoff` in Claude Code or `$dispatch-team:shift-handoff` in Codex with these notes.

> North depot. D17 delivered. D18 still open. Call the driver by 17:30.

Expect only D18, with the next action, deadline and an unknown owner. Nothing should be sent or filed. If the skill is missing, check the registered clone, installed version and new session before changing files.

## Change a skill

Edit the company's skill file. For an additional skill, create `plugins/dispatch-team/skills/<name>/SKILL.md` and add that name to the `skills` list in `.ai-os/company-plugin.json`. Keep the folder and the header name identical. Bump both company manifests together, for example to `0.1.1`. Leave `VERSION` and the Geekdojo AI OS plugin alone. Repeat verification, review and team distribution.

After pulling the approved revision, repeat the [connection preview](#install-on-each-computer) for each assistant that already uses these skills. Apply the reviewed refresh, verify both versions and retry the example in a fresh session. Keep the company plugin off wherever the user declined it.

A [Geekdojo AI OS upgrade](updating.md#review-changes) separately checks that the company plugin, its inventory and both registrations survive the merge. Resolve any discrepancy before installation. Keep private experiments and their results in the team repository.
