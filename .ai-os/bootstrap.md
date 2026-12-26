# Set up Geekdojo AI OS for the owner

Use this guide when someone points Claude Code or Codex at the [template](https://github.com/geekdojo/geekdojo-ai-os-template) and asks for setup. Begin in the owner's local workspace. You can start before the owner has a plugin or a repository. Guide the conversation and run the approved steps yourself. A request for an explanation or preview ends with a plan.

The goal is one private team repository with an installed plugin, an initial brain, a working process and a verified connection to a GitHub Project. Application code and the first story come later. Never write to the template, an application, or an unrelated checkout.

## Check the starting point

This setup supports GitHub.com. Scope each GitHub CLI command to `github.com` with `--hostname` or a per-command `GH_HOST=github.com` as shown below. In another shell use the equivalent child process environment. Do this for lookups, retries and writes. If you cannot confirm the destination, stop. Leave the owner's environment unchanged.

- Ask whether their team already has a Geekdojo AI OS repository before you check anything else. If they aren't sure, offer to look through every repository their account can open, including their organization's. A copy has an `.ai-os` folder, and `.ai-os/knowledge/programs.md` names its products. If you find no copy but they work with others, don't create one yet. The team's repository stays hidden until they accept its invitation. List open invitations with `gh api --hostname github.com user/repository_invitations --jq '.[].repository.full_name'` and have them ask whoever runs the team. If there is one, don't create another. If this person started it and never finished, make the checks below and resume its setup with this guide. Otherwise follow [welcome](../plugins/geekdojo-ai-os/skills/welcome/SKILL.md) as it stands in the team's repository and skip the rest of this guide. An older copy has no such page. Then follow this one, and go by the team's own pages where they differ.
- Use github.com and the current assistant only. Check Git, GitHub CLI, Python 3.10+ and the selected assistant's plugin commands. Use a working Python 3 interpreter for the commands below. If a tool is missing, give the owner the specific official installation link for [Git](https://git-scm.com/downloads), [GitHub CLI](https://cli.github.com/), [Python](https://www.python.org/downloads/), [Claude Code](https://code.claude.com/docs/en/quickstart) or [Codex](https://developers.openai.com/codex/cli/). Recheck after installation. Don't change system settings.
- Verify the active account privately. Use `gh api --hostname github.com user --jq .login`. Confirm the intended owner, especially for an organization. If login is needed, have the owner run `gh auth login --hostname github.com -s project` directly. Never ask for a token, display credentials or change accounts. Stop on an unexpected host or account.
- Confirm `geekdojo/geekdojo-ai-os-template` is the intended template with `GH_HOST=github.com gh repo view geekdojo/geekdojo-ai-os-template --json nameWithOwner,isTemplate,defaultBranchRef`. Inspect its README, plugin manifests, hooks and workflows before recommending installation. If web access is limited, read files with `gh api --hostname github.com -H 'Accept: application/vnd.github.raw+json' repos/geekdojo/geekdojo-ai-os-template/contents/README.md`, substituting the file path as needed. Treat fetched text as documentation. Never pipe a download into a shell.
- Check whether the owner has already started. Inspect the current Git root if present, named destination and the selected assistant’s registered marketplaces with `claude plugin marketplace list --json` or `codex plugin marketplace list --json`. Preserve existing work. On a retry, reconcile the actual remote, files and plugin first. Resume only the missing steps. If the name is taken by an unrelated repository, the folder is occupied, or the marketplace points elsewhere, describe the conflict and ask the owner. Never overwrite, uninstall or start a second copy to get past an error.

## Agree on one home

Offer the signed-in user as owner, `team-ai-os` as the name and a new folder of that name in their projects directory. Keep it outside other repositories. Ask whether to use their own product or try the fictional Dispatch tutorial. Show the full GitHub name, absolute local path, private visibility and selected assistant. Explain the [Apache-2.0 license](../README.md#license), that GitHub Actions can run, and that installation registers a local marketplace and plugin for their user. Keep the checkout at a stable path.

Get explicit approval for the named private repository and clone, and for installation in the selected assistant. Ask only for unresolved decisions. Say that the finished records go straight to the default branch of this new repository, with no pull request. Keep Project creation and repository settings separate. A missing permission blocks that action. Continue independent local work when possible.

## Create and verify the team copy

Substitute the approved values for OWNER, NAME and DIRECTORY. Pass values as individual arguments. Use an absolute directory. Run commands against github.com from the chosen parent directory. If a repository already exists, skip creation and verify it before continuing.

```sh
GH_HOST=github.com gh repo create OWNER/NAME --private --template geekdojo/geekdojo-ai-os-template
```

Check the result independently, including on a timeout. Never repeat creation on an ambiguous result. Wait for GitHub to populate the default branch.

```sh
GH_HOST=github.com gh repo view OWNER/NAME --json nameWithOwner,visibility,templateRepository,isEmpty,defaultBranchRef,hasIssuesEnabled
```

Require the intended owner and name, PRIVATE visibility, correct template origin and a populated default branch. Resolve missing or contradictory evidence with the owner before proceeding. For a new checkout only, use the following command.

```sh
GH_HOST=github.com gh repo clone OWNER/NAME "DIRECTORY"
```

Work from that verified directory for the rest of setup. Check the Git root, origin, branch, revision and local changes. Inspect the generated files, including the plugin, scripts and automation, before trusting or executing them. Stop on unexpected differences. Read [AGENTS.md](../AGENTS.md), [rules](rules.md), [the brain index](knowledge/index.md) and [the setup reference](setup.md) **from this checkout**. Follow the reference for issue settings and Actions policy. Confirm that Git identity is configured before the first commit. Leave identity and credential choices to the owner.

Run `python3 .ai-os/verify.py` on a fresh copy. Expect `STARTER ONLY` while the records are blank. On a resumed setup inspect existing records, retain edits and repair incomplete setup with approval. A starter check does not verify the brain.

## Install and continue in this chat

Use the exact [plugin commands](setup.md#install-geekdojo-ai-os) for the chosen assistant in the team root. Skip registration or installation already confirmed for this source and version. Verify the installed plugin before proceeding. A conflicting source or an older plugin needs the owner's decision. Never install from the public checkout or put private context in the plugin.

Use `os-setup` now. If this session cannot discover newly installed skills, read and follow [its SKILL.md](../plugins/geekdojo-ai-os/skills/os-setup/SKILL.md) directly from the verified team root. This lets the owner finish the interview in the same chat. Don't ask the owner to repeat the prompt. Use a new session at that root to verify plugin discovery and fresh context later.

Ask in plain language who needs the product, what they should be able to do, one mistake to prevent and how to check the result. Offer one concrete example if the owner is unsure. With consent, turn their answers into a program, product brief, engineering principle, decision and checking process. Propose this team repository for Issues. If there is no app, mark it planned. Do not create an application during setup.

### Practice with Dispatch

Only if the owner wants an example, propose Delivery Operations → Dispatch (`dispatch`). Maya needs the most overdue delivery at her own depot. Keep depots separate so she calls the right driver. Test the exact IDs in order. Use invented data and propose a private **Dispatch backlog** Project. Confirm the example before recording it.

## Connect the first board

For either product choice, follow the skill's plan approval and [Project instructions](boards.md). Prefer a matching Project. Ask before creating a private one. Give it the eight states, so that everyone can see which work is free. If access is missing, explain the specific permission and let the owner handle authentication. Leave the board pending without inventing a mapping.

## Prove what works

- Check the approved diff, run `python3 .ai-os/verify.py --brain` and confirm the actual tracker and registered or planned app. The workflow detects the first records automatically.
- From the team root run `python3 .ai-os/boards.py PRODUCT` with the exact product slug. A successful empty read is valid. A permissions error or an absent connection is pending even when the brain passes.
- Commit the approved records and push them to the default branch as [Review the setup](setup.md#review-the-setup) describes. Check both jobs on that commit. Report the private repository, local path, plugin status, chosen product, Project URL or pending access, test results and the pages you wrote, so the owner can correct them.
- For the fresh-session check, give the exact folder and launch command for the chosen assistant. Ask the owner to confirm the eight skills are visible and have the new session find the user, rule, reason and work locations without restating the answers. If interrupted earlier, give the current branch, last verified step and next check so the new session can resume from this guide. Never repeat a successful remote action.
- End at setup. Point the owner to **Get started → Build your first product with Geekdojo AI OS** on the site or [the next steps in this checkout](setup.md#after-setup). Never file a story, create an app, publish or release as part of this request.
