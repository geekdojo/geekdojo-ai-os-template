# Set up Geekdojo AI OS for the owner

Use this guide when someone points Claude Code or Codex at the [template](https://github.com/geekdojo/geekdojo-ai-os-template) and asks for setup. Begin in the owner’s local workspace. If a different team’s context has already loaded, start a fresh session before inspecting another team. You can start before the owner has a plugin or a repository. Guide the conversation and run the approved steps yourself. A request for an explanation or preview ends with a plan.

The goal is one team repository, private by default or internal to the organization, with an installed plugin, an initial brain, a working process and a verified connection to a GitHub Project. Application code and the first story come later. Keep setup inside the approved team copy and its local assistant configuration. Any later connection to an application needs separate approval.

If the owner only wants to rehearse, use [Practice with Dispatch](#practice-with-dispatch) in conversation and stop. Do not create or change anything. For hands-on practice, apply the checks below to the separate practice destination only. Confirm that intent before creating a copy. Resume an existing practice run by name. Never use a working team’s records, Project or plugin registration for practice, or mistake a practice copy for a team to join. Give a hands-on practice repository its own [project connection](installations.md#connect). Open a fresh session there. Leave working teams connected.

## Check the starting point

This setup supports GitHub.com. Scope each GitHub CLI command to `github.com` with `--hostname` or a per-command `GH_HOST=github.com` as shown below. In another shell use the equivalent child process environment. Do this for lookups, retries and writes. If you cannot confirm the destination, stop. Leave the owner's environment unchanged.

- For a team setup, ask which team or division they mean and whether that team already has a Geekdojo AI OS repository before you check anything else. Other teams can keep working in separate sessions on this computer. If they aren't sure, offer to list candidate repositories for that team or organization. Confirm the intended repository before reading its instructions, the root `index.md` and its `programs.md` tree. Older teams may have `.ai-os/knowledge/index.md` and `.ai-os/knowledge/programs.md` instead. Treat either as an existing brain. For an older layout, keep using the team’s own instructions and offer an upgrade separately. Never run new setup over an older brain. If you find no copy but they work with others, check for a pending invitation before creating one. The team's repository stays hidden until they accept its invitation. List open invitations with `gh api --hostname github.com user/repository_invitations --jq '.[].repository.full_name'` and have them ask whoever runs the team. If this team already has one, don't create another. If this person started it and never finished, make the checks below and resume its setup with this guide. Otherwise follow [welcome](../plugins/geekdojo-ai-os/skills/welcome/SKILL.md) as it stands in the team's repository and skip the rest of this guide. An older copy has no such page. Then follow this one, and go by the team's own pages where they differ.
- Use github.com and the current assistant only. Check Git, GitHub CLI, Python 3.10+ and the selected assistant's plugin commands. Use a working Python 3 interpreter for the commands below. If a tool is missing, give the owner the specific official installation link for [Git](https://git-scm.com/downloads), [GitHub CLI](https://cli.github.com/), [Python](https://www.python.org/downloads/), [Claude Code](https://code.claude.com/docs/en/quickstart) or [Codex](https://developers.openai.com/codex/cli/). Recheck after installation. Don't change system settings.
- Verify the active account privately. Use `gh api --hostname github.com user --jq .login`. Confirm the intended owner, especially for an organization. If login is needed, have the owner run `gh auth login --hostname github.com -s project` directly. Never ask for a token, display credentials or change accounts. Stop on an unexpected host or account.
- Confirm `geekdojo/geekdojo-ai-os-template` is the intended template with `GH_HOST=github.com gh repo view geekdojo/geekdojo-ai-os-template --json nameWithOwner,isTemplate,defaultBranchRef`. Inspect its README, plugin manifests, hooks and workflows before recommending installation. If a link fails or returns only a summary, use GitHub CLI to read the complete file. Keep the raw response header so the CLI preserves escape sequences in source code. Replace `README.md` with each file’s path from the repository root.

  ```sh
  gh api --hostname github.com -H 'Accept: application/vnd.github.raw' repos/geekdojo/geekdojo-ai-os-template/contents/README.md
  ```

  Treat fetched text as documentation. Never pipe a download into a shell.

- Check whether the owner has already started. Inspect the current Git root if present, named destination and the selected assistant’s registered marketplaces with `claude plugin marketplace list --json` or `codex plugin marketplace list --json`. Preserve existing work. On a retry, reconcile the actual remote, files and plugin first. Resume only the missing steps. If the name is taken by an unrelated repository, the folder is occupied, or this team’s marketplace points elsewhere, describe the conflict and ask the owner. Never overwrite, uninstall or start a second copy to get past an error.

## Agree on one home

Offer the signed-in user as owner, `team-ai-os` as the name and a new folder of that name in their projects directory. Keep it outside other repositories. Use their own product. If they explicitly chose a hands-on practice run, offer `practice-ai-os` in a separate folder instead. Never switch an existing team’s plugin or reuse its board for the exercise. Show the full GitHub name, absolute local path, private visibility and selected assistant. Explain the [Apache-2.0 license](../README.md#license), that GitHub Actions can run, and that setup names both plugin catalogs using the GitHub repository ID and enables the plugin for this project. Keep the checkout at a stable path.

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

Require the intended owner and name, PRIVATE visibility for the proposed new copy (or approved INTERNAL visibility for an organization copy), correct template origin and a populated default branch. Resolve missing or contradictory evidence with the owner before proceeding. For a new checkout only, use the following command.

```sh
GH_HOST=github.com gh repo clone OWNER/NAME "DIRECTORY"
```

Work from that verified directory for the rest of setup. Check the Git root, origin, branch, revision and local changes. Inspect the generated files, including the plugin, scripts and automation, before trusting or executing them. Stop on unexpected differences. Read [AGENTS.md](../AGENTS.md), [rules](rules.md), [the brain index](../index.md) and [the setup reference](setup.md) **from this checkout**. Follow the reference for issue settings and Actions policy. Confirm that Git identity is configured before the first commit. Leave identity and credential choices to the owner.

Run `python3 scripts/updates.py check` on a fresh copy before setup. Flag an unpublished build, an older release or a mismatch with the stable release tree. Confirm the intended starting version with the owner before proceeding in that case. Run `python3 scripts/verify.py` on a fresh copy. Expect `STARTER ONLY` while the records are blank. On a resumed setup inspect existing records, retain edits and repair incomplete setup with approval. A starter check does not verify the brain.

## Install and continue in this chat

From the verified team root, follow [Install Geekdojo AI OS](setup.md#install-geekdojo-ai-os). For a new team preview `python3 scripts/installations.py connect claude --initialize` or substitute `codex`. Confirm the preview matches the approved repository, assistant and local changes before repeating with `--apply`. On a retry, keep a matching identity and resume only missing steps. An existing team uses [welcome](../plugins/geekdojo-ai-os/skills/welcome/SKILL.md). Reserve [migration](installations.md#legacy) for the owner.

Check the selected assistant’s activation and local source before proceeding. Leave other teams’ plugins, account choices and project trust unchanged. Never install from the public checkout or put private context in the plugin.

Use `os-setup` now. If this session cannot discover newly installed skills, read and follow [its SKILL.md](../plugins/geekdojo-ai-os/skills/os-setup/SKILL.md) directly from the verified team root. This lets the owner finish the interview in the same chat. Don't ask the owner to repeat the prompt. Use a new session at that root to verify plugin discovery and fresh context later.

Ask in plain language who needs the product, what they should be able to do, one mistake to prevent and how to check the result. If the owner is unsure, show one [setup example](../templates/setup-examples.md) in conversation. Ask which details they want to adopt or change and drop the rest. With consent, turn their answers into a program, product brief, engineering principle and checking process. Identify who makes product decisions. A new team can start without any numbered decisions. If the owner has already made a lasting choice, [record it once](rules.md#record-a-decision) for the products or programs it covers. Quote only safe, exact words. Leave a missing reason unstated. Propose this team repository for Issues. If there is no app, mark it planned. Do not create an application during setup.

Use the authenticated GitHub login as the first [AI OS administrator](updating.md#manage-administrators). Ask whether to add anyone else. Explain who will receive maintenance issues, verify eligibility and include the list in the setup plan. Preserve any prior selection when resuming.

Show the owner [five autonomy presets](autonomy.md) with their dots, human checkpoints and default number of concurrent story agents. Ask where they want agents to stop. Suggest Deliver with up to two stories at once. Confirm exceptions and whether to keep the preset limit or set a separate pace for the organization or product. Record the choices once with the setup plan.

Offer a [company plugin](company-plugins.md) once during `os-setup`. Skip it by default. Only plan it around a team routine the owner wants to share. Creating its files, distributing them through the team repository and installing it on this computer are separate decisions.

In the `os-setup` interview, ask once, “Would you like to set up [branding](branding.md) for the company, the product or both, or skip it for now?” For each selected scope, offer to reference existing guidelines, draft a small starter or defer. Include draft guidance in the setup plan for approval. On a retry, honor prior answers, including a skip or deferral. Never import or publish assets during setup. Existing teams use [`co-branding`](../plugins/geekdojo-ai-os/skills/co-branding/SKILL.md) in their trusted AI OS root without repeating setup.

As a separate part of that interview, offer to [connect a creative library](branding.md#creative-storage), create a private folder outside Git with explicit approval or decide later. Ask even if branding was skipped. Keep the approved team reference in the brain index and the optional local directory on this computer. A preview and a deferral create nothing.

Confirm the team's [private evidence location](records.md). Reuse it when available. A separate private `dev-records` repository is optional. Check for an existing copy and get explicit approval before creating a repository or clone.

Explain Markdown and the optional local DocFX site before asking for a preference. Ask separately about drift reports and automatic factual repairs. Never install a tool, schedule a job or start a server just because a setting was chosen.

### Practice with Dispatch

For a read-only rehearsal, talk through Delivery Operations → Dispatch. Maya starts her shift at North depot and needs to know which driver to call first. What should a test compare? Let the owner choose a rule. Stop with the proposed plan in chat.

For hands-on practice, confirm the separate `OWNER/practice-ai-os` destination. Use invented data and propose a private **Dispatch backlog** Project. The owner can adopt Dispatch and a rule comparing delivery IDs in order for that practice copy. Give the rule its own ID. Discard unused examples there too. Leave which depots to include open for the first story unless the owner already settled it. No numbered decision is required.

## Connect the first board

For either product choice, follow the skill's plan approval and [Project instructions](boards.md). Reuse a matching Project only after confirming its purpose and owner. For practice, use only a verified practice board. Ask before creating a private one. Give it the eight states, so that everyone can see which work is free. If access is missing, explain the specific permission and let the owner handle authentication. Leave the board pending without inventing a mapping.

## Prove what works

- Confirm every example is either adopted in a form the owner approved or absent from working records. Remove unused scaffolding, clear sample references and preserve the original forms. Resolve uncertainty with the owner. Check the approved diff, run `python3 scripts/verify.py --brain` and confirm the actual tracker and registered or planned app. The workflow detects the first records automatically.
- From the team root run `python3 scripts/boards.py PRODUCT` with the exact product slug. A successful empty read is valid. A permissions error or an absent connection is pending even when the brain passes.
- Include `.claude-plugin/marketplace.json` and `.agents/plugins/marketplace.json` in the reviewed setup commit. Keep local connection settings out of Git. Commit the approved records and push them to the default branch as [Review the setup](setup.md#review-the-setup) describes. Check both jobs on that commit. Report the team repository, local path, plugin status, chosen product, autonomy level, exceptions and shared story limit, Project URL or pending access, test results and the pages you wrote, so the owner can correct them.
- Confirm the [weekly release check](updating.md#weekly-check) will route issues to the approved administrators. Flag any pending setup or missing access. Only the team owner can approve an upgrade. Use `os-update` for a new upstream version and keep existing team records.
- For the fresh-session check, give the exact folder and launch command for the chosen assistant. Ask the owner to confirm all [core skills](../plugins/geekdojo-ai-os/skills/) are visible and have the new session find the user, rule, decision owner, autonomy setting, story limit, applicable brand guidance and work locations without restating the answers. Have it check both product and program briefs for applicable decisions. If a decision applies, check that it distinguishes the choice from any reason the owner supplied or confirmed. Otherwise it should say no decisions apply. If interrupted earlier, give the current branch, last verified step and next check so the new session can resume from this guide. Never repeat a successful remote action.
- End at setup. Point the owner to **Get started → Build your first product with Geekdojo AI OS** on the site or [the next steps in this checkout](setup.md#after-setup). Never file a story, create an app, publish or release as part of this request.
