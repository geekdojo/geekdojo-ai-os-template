# Setup reference

Start with the [three steps in the README](../README.md#get-started). The [assistant guide](bootstrap.md) handles setup from a plain chat. Use this reference to inspect the commands, recover a partial installation or work by hand.

## Create your team repository

Generate one private repository from [the template](https://github.com/geekdojo/geekdojo-ai-os-template). For manual setup choose **Use this template → Create a new repository**, select your owner, name the copy (for example `team-ai-os`) and choose **Private**. Keep the team repository separate from every application. No application is required yet.

Review the [Apache-2.0 license](../README.md#license), permissions, included workflows and organization automations. Use Git, Python 3.10 or newer, GitHub CLI and the CLI for your chosen assistant. Check the active GitHub account privately. Clone only **your own copy** and skip any steps the assistant has completed. Substitute your owner and repository name.

```sh
GH_HOST=github.com gh repo clone OWNER/team-ai-os
cd team-ai-os
python3 .ai-os/verify.py
```

An untouched copy reports `STARTER ONLY`. Protect an existing checkout and resolve unexpected changes before continuing.

## Confirm GitHub settings

In the chosen tracker check **Settings → General**. Enable Issues, keep auto-merge off and clear **Auto-close issues with merged linked pull requests**. Otherwise GitHub closes a story when its change is merged and the board stops showing it, before anyone has seen it work. Only the owner can change that last one, because GitHub has no command for it. The owner approves changes to settings. Where an administrator is needed, report what remains. Until automatic closing is disabled, avoid closing keywords and links that would close work on merge.

Check that GitHub Actions can run the pinned checkout and reusable Gitleaks workflow. Your brain goes straight to the default branch, so both check every push to `main`. If your default branch has another name, tell the owner that its pushes go unchecked. Do not rename a branch or change workflows during setup.

## Install Geekdojo AI OS

Run the block for each assistant you use from **the root of your AI OS clone**. Both catalogs reference one plugin in this checkout. Review the manifests and hooks first. The CLI commands register the local marketplace and install the plugin for your user. Keep this clone at a stable path. Use `claude plugin marketplace list --json` or `codex plugin marketplace list --json` to check the registered source. Reuse a matching registration. Stop if the name belongs to a different source. For partial installs, run only missing steps.

### Claude Code

```sh
claude plugin marketplace add ./
claude plugin install geekdojo-ai-os@geekdojo-ai-os-marketplace
claude plugin details geekdojo-ai-os@geekdojo-ai-os-marketplace
```

Expect eight skills. `Hooks (0)` is normal, because that count leaves out the board command. Try `/ai-os-board` in a new session to check it.

### Codex

```sh
codex plugin marketplace add ./
codex plugin add geekdojo-ai-os@geekdojo-ai-os-marketplace
codex plugin list --marketplace geekdojo-ai-os-marketplace
```

If you are installing by hand, start a **new session** from the AI OS root. During assisted setup, the assistant can follow [the skill file](../plugins/geekdojo-ai-os/skills/os-setup/SKILL.md) in this checkout until the next session loads the plugin. Both tools should expose the eight skills. Claude Code uses `/geekdojo-ai-os:os-setup`. Codex uses `$geekdojo-ai-os:os-setup`. The cache holds the plugin. The team's actual decisions stay in the checkout. Never place private brain content inside `plugins/`.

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

The assistant commits the approved records and pushes them to the default branch. There is no pull request. Read the pages it lists and correct anything that is wrong. Verify the actual `AI OS verification` and `gitleaks / scan` jobs on that commit. In a blank session, ask for the user, rule, decision, tracker and app without restating them. Check the links in the answer.

## After setup

When you are ready to build your first product, ask your assistant to create an ordinary private application repository with a README and clone it alongside your AI OS folder. Confirm the name and location first. Then ask it to record the verified repository and default branch in the product brief.

For [Dispatch](bootstrap.md#practice-with-dispatch), ask for a command that lists overdue deliveries at one depot. Put North delivery N17 (35 minutes late) before N42 (12 minutes late). Keep South’s S03 (60 minutes late) out of the North result. Require a test that checks the actual IDs in order.

1. From AI OS, run `create-story` with one user outcome. Inspect the issue title, permissions, [acceptance cases](../.github/ISSUE_TEMPLATE/story.md), tracker and application destination. Authorize that one issue and its board placement only when satisfied. Keep its actual URL. You can also use **Issues → New issue → Story** and add it to the Project by hand.
2. Run `dev-issue` with the returned URL and explicitly identify the separate application checkout. The agent should present a numbered plan and wait. Approve that version only after checking the cases. A README-only application can receive its first implementation, tests and approved CI in this story. Confirm the new test command and the application pull request job name with the owner. If required CI is missing, stop at the local demonstration.
3. Check application behavior, application CI and a fresh review of the exact change. The AI OS checks only cover the team repository. Review and merge the app separately, then tell the same session. It moves the story to Built, and to Validated once it has shown it working. Run `git pull` in the application folder to try it yourself. Say when you accept the result and when you release it. Keep acceptance, closure and publication deliberate.

## Change your brain

`os-setup` runs once. After that, open a session in your AI OS folder and say what you want in plain words. For example:

- "Add a second product called Returns. Its code is in OWNER/REPO."
- "Connect this GitHub Project to Returns."
- "Each depot sees only its own deliveries. Record that and why."

The assistant asks for anything you left out. It updates every page the change touches in [the product tree](knowledge/programs.md), [the principles](knowledge/engineering-principles.md), [the decisions](knowledge/index.md#decisions) and [the board list](boards.md), runs the checks and pushes to the default branch. There is no pull request to approve. Sessions doing other work [keep the brain current](rules.md#keep-the-brain-current) in the same way. Git keeps every version, so ask for any change to be undone.

## Welcome an engineer

Give them write access to the AI OS repository, its GitHub Project and the applications. They install the same tools and sign in with steps 1 and 2 of [Get started](../README.md#get-started). In the folder where they keep their projects, they open Claude Code or Codex and paste this with your repository's address in place of `[ADDRESS]`.

```text
Welcome me to our team's Geekdojo AI OS at [ADDRESS]
```

The assistant follows [`welcome`](../plugins/geekdojo-ai-os/skills/welcome/SKILL.md). It clones the repository, installs the plugin, introduces the product and shows which stories are free. It creates nothing on GitHub.

## Maintain the two halves

Fresh sessions read the brain directly from the checkout. Run `git pull --ff-only` there before you start work. Change shared skill instructions in [the plugin](../plugins/geekdojo-ai-os/skills/) once, update both manifest versions together, validate the catalogs and push. Then everyone pulls and starts a new session. Claude Code reads the plugin from the checkout. Codex keeps its own copy, so after the pull each person on Codex also runs `codex plugin add geekdojo-ai-os@geekdojo-ai-os-marketplace` again. A plugin update is unnecessary for a product decision.
