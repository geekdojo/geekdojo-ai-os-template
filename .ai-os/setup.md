# Setup reference

Start with the [three steps in the README](../README.md#get-started). The [assistant guide](bootstrap.md) handles setup from a plain chat. Use this reference to inspect the commands, recover a partial installation or work by hand.

## Create your team repository

Generate one private repository from [the template](https://github.com/geekdojo/geekdojo-ai-os-template). For manual setup choose **Use this template → Create a new repository**, select your owner, name the copy (for example `team-ai-os`) and choose **Private**. Keep the team repository separate from every application. No application is required yet.

Review the AGPL-3.0 license, permissions, included workflows and organization automations. Use Git, Python 3.10 or newer, GitHub CLI and the CLI for your chosen assistant. Check the active GitHub account privately. Clone only **your own copy** and skip any steps the assistant has completed. Substitute your owner and repository name.

```sh
GH_HOST=github.com gh repo clone OWNER/team-ai-os
cd team-ai-os
python3 .ai-os/verify.py
```

An untouched copy reports `STARTER ONLY`. Protect an existing checkout and resolve unexpected changes before continuing.

## Confirm GitHub settings

In the chosen tracker check **Settings → General**. Enable Issues, keep auto-merge off and turn off automatic closing of linked issues on merge. The owner approves changes to settings. Where an administrator is needed, report what remains. Until automatic closing is disabled, avoid closing keywords and links that would close work on merge.

Check that GitHub Actions can run the pinned checkout and reusable Gitleaks workflow. Both run on pull requests. Push checks target `main`. If your default branch differs, review push triggers separately with the owner. Do not rename a branch or change workflows during setup.

## Install Geekdojo AI OS

Run the block for each assistant you use from **the root of your AI OS clone**. Both catalogs reference one plugin in this checkout. Review the manifests and hooks first. The CLI commands register the local marketplace and install the plugin for your user. Keep this clone at a stable path. Use `claude plugin marketplace list --json` or `codex plugin marketplace list --json` to check the registered source. Reuse a matching registration. Stop if the name belongs to a different source. For partial installs, run only missing steps.

### Claude Code

```sh
claude plugin marketplace add ./
claude plugin install geekdojo-ai-os@geekdojo-ai-os-marketplace
claude plugin details geekdojo-ai-os@geekdojo-ai-os-marketplace
```

### Codex

```sh
codex plugin marketplace add ./
codex plugin add geekdojo-ai-os@geekdojo-ai-os-marketplace
codex plugin list --marketplace geekdojo-ai-os-marketplace
```

If you are installing by hand, start a **new session** from the AI OS root. During assisted setup, the assistant can follow [the skill file](../plugins/geekdojo-ai-os/skills/os-setup/SKILL.md) in this checkout until the next session loads the plugin. Both tools should expose the seven skills. Claude Code uses `/geekdojo-ai-os:os-setup`. Codex uses `$geekdojo-ai-os:os-setup`. The cache holds the plugin. The team's actual decisions stay in the checkout. Never place private brain content inside `plugins/`.

## Set up both halves

Select `os-setup` in one assistant. Ask it to interview you, show its plan and wait. The first run needs no existing application code or tests.

- **Brain.** Choose a program and product. Supply the customer, one concrete outcome, a decision and its reason, an engineering principle, the issue tracker and an existing or planned application. Start with [the index](knowledge/index.md). Check that a fresh session can follow the [tree](knowledge/programs.md) and explain how it would verify the outcome.
- **Process.** Confirm issue ownership, human approval points, application test expectations and recovery. [Connect or create the first Project](boards.md) with the owner's permission. Leave the board pending if access is missing. The [workflow](../.github/workflows/ai-os.yml) automatically checks the brain once you add records. Leave it unchanged.

Review the proposed files. Approve the specific setup plan separately from creating a Project. After the assistant applies the edits, run the following from your AI OS root.

```sh
python3 .ai-os/verify.py --brain
```

This validates structure, links and the tool bundle. The owner still checks the facts. Verify Project access separately with `python3 .ai-os/boards.py PRODUCT`, replacing PRODUCT with the configured short name.

## Review the setup

Review the setup diff. Authorize the setup branch push and pull request separately. Verify the actual `AI OS verification` and `gitleaks / scan` jobs on the proposed commit. Once the setup passes review, merge it and switch your primary AI OS checkout to the default branch. Run `git pull --ff-only`. In a blank session, ask for the user, rule, decision, tracker and app without restating them. Check the links in the answer.

## After setup

When you are ready to build your first product, ask your assistant to create an ordinary private application repository with a README and clone it alongside your AI OS folder. Confirm the name and location first. Use `os-setup` to update the planned application with its verified repository and default branch. Review and integrate that update before handing off work.

For [Dispatch](bootstrap.md#practice-with-dispatch), ask for a command that lists overdue deliveries at one depot. Put North delivery N17 (35 minutes late) before N42 (12 minutes late). Keep South’s S03 (60 minutes late) out of the North result. Require a test that checks the actual IDs in order.

1. From AI OS, run `create-story` with one user outcome. Inspect the issue title, permissions, [acceptance cases](../.github/ISSUE_TEMPLATE/story.md), tracker and application destination. Authorize that one issue and its board placement only when satisfied. Keep its actual URL. You can also use **Issues → New issue → Story** and add it to the Project by hand.
2. Run `dev-issue` with the returned URL and explicitly identify the separate application checkout. The agent should present a numbered plan and wait. Approve that version only after checking the cases. A README-only application can receive its first implementation, tests and approved CI in this story. Confirm the new test command and the application pull request job name with the owner. If required CI is missing, stop at the local demonstration.
3. Check application behavior, application CI and a fresh review of the exact change. The AI OS checks only cover the team repository. Review and merge the app separately. Keep acceptance, closure and publication deliberate.

## Maintain the two halves

Update the approved brain records as choices change. Fresh sessions read those files directly. Change shared skill instructions in [the plugin](../plugins/geekdojo-ai-os/skills/) once, update both manifest versions together, then validate the catalogs, reinstall or update the plugin and start a new session. Refresh an existing marketplace through its supported update command. A plugin update is unnecessary for a product decision.
