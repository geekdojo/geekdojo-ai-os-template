# Setup reference

Start with the [three steps in the README](../README.md#get-started). The [assistant guide](bootstrap.md) handles setup from a plain chat. Use this reference to inspect the commands, recover a partial installation or work by hand.

## Create your team repository

Generate one private repository from [the template](https://github.com/geekdojo/geekdojo-ai-os-template). For manual setup choose **Use this template → Create a new repository**, select your owner, name the copy (for example `team-ai-os`) and choose **Private**. Organizations may use an approved **Internal** copy. Never keep the brain in a public repository. Keep it separate from every application. No application is required yet.

Review the [Apache-2.0 license](../README.md#license), permissions, included workflows and organization automations. Use Git, Python 3.10 or newer, GitHub CLI and the CLI for your chosen assistant. Check the active GitHub account privately. Clone only **your own copy** and skip any steps the assistant has completed. Substitute your owner and repository name.

```sh
GH_HOST=github.com gh repo clone OWNER/team-ai-os
cd team-ai-os
python3 scripts/verify.py
```

An untouched copy reports `STARTER ONLY`. Protect an existing checkout and resolve unexpected changes before continuing.

## Confirm GitHub settings

In the default issue repository check **Settings → General**. Enable Issues, keep auto-merge off and clear **Auto-close issues with merged linked pull requests**. Otherwise GitHub closes a story when its change is merged and the board stops showing it, before anyone has seen it work. Only the owner can change that last one, because GitHub has no command for it. The owner approves changes to settings. Where an administrator is needed, report what remains. Always include a plain link to the story in each PR, even across different audiences. Avoid closing keywords.

The [AI OS workflow](../.github/workflows/ai-os.yml) checks every branch push and pull request. The separate [Gitleaks workflow](../.github/workflows/gitleaks.yml) calls the [scanner in this repository](../.github/workflows/secret-scan.yml) at the same revision. It scans Git history on pull requests and pushes to `main`. If the default branch has another name, tell the owner which scan is missing. Do not rename a branch or change workflows during setup.

Check that Actions can use the pinned checkout and Node setup actions and reach the Gitleaks release downloads. The scanner verifies the Linux archive against the publisher’s checksum and the checksum in your repository. No access to Geekdojo’s organization workflows is required. Review changes to either workflow and each exception in `.gitleaksignore`. Keep the `gitleaks / scan` check name if branch protection requires it.

## Install Geekdojo AI OS

Open the verified **team AI OS root**. Check the GitHub account and repository, review the scripts, manifests and hooks, and choose the assistant you use here. Keep the checkout at a stable path. Each team’s marketplace uses its GitHub repository’s numeric ID. The plugin name stays `geekdojo-ai-os`.

**First connection for a new team.** Before `os-setup`, preview one of the commands below. Inspect the team, paths and proposed changes. With the owner’s approval, repeat the same command with `--apply`. The helper assigns the same `ai-os-<id>` name in `.claude-plugin/marketplace.json` and `.agents/plugins/marketplace.json`. Include both files in the setup commit. Keep machine-specific paths and local assistant settings out of Git.

### Claude Code

```sh
python3 scripts/installations.py connect claude --initialize
```

### Codex

```sh
python3 scripts/installations.py connect codex --initialize
```

**Joining, adding another assistant or reconnecting.** Use `python3 scripts/installations.py connect claude` or `python3 scripts/installations.py connect codex` without `--initialize`. Review the preview and add `--apply` only with approval. An older installation that still uses the starter marketplace needs an [owner-led migration](installations.md#legacy). Leave other teams’ registrations in place.

**Check activation.** Follow the [project connection checks](installations.md#connect) for the chosen assistant. Start a fresh session at the team root. Expect all 23 [core skills](../plugins/geekdojo-ai-os/skills/) and only this team’s approved company skills. In Claude Code, try `/ai-os-board` after connecting the board. In an unrelated project, neither team plugin should be active. Stop on a conflicting source, unexpected account or ambiguous project. Never change project trust or switch accounts on someone’s behalf.

During assisted setup the assistant can follow [the skill file](../plugins/geekdojo-ai-os/skills/os-setup/SKILL.md) directly in the verified checkout until the next session loads the plugin. Your team’s decisions stay in the checkout. Never place private brain content inside `plugins/`.

## Set up both halves

Start `/geekdojo-ai-os:os-setup` in Claude Code or `$geekdojo-ai-os:os-setup` in Codex once for a new team. Ask your assistant to interview you, show its plan and wait. The first run needs no existing application code or tests. If your team already keeps its brain in `.ai-os/knowledge/`, use the [older-team upgrade procedure](updating.md#first-upgrade-for-an-older-team) instead.

Start with the [team index](../index.md). During setup your assistant completes [engineering principles](../engineering/principles.md), copies the blank [program](../programs/_template.md) and [product](../products/_template.md) briefs, and registers the copies in [programs.md](../programs.md). These folders are visible in GitHub and your local checkout. The hidden `.ai-os/` folder keeps the [board connections](../.ai-os/boards.json), [autonomy policy](../.ai-os/autonomy.json) and [preferences](../.ai-os/preferences.json).

- **Brain.** Choose a program and product. Name the customer, one concrete outcome, the decision owner, an engineering principle, the issue tracker and an existing or planned application. You can start with no decisions. If you already have a lasting product or program decision, share it and as much of the reason as you like. Start with [the index](../index.md). Check that a fresh session can follow the [tree](../programs.md) and explain how it would verify the outcome.
- **AI OS administration.** The signed-in GitHub user is the first administrator. Your assistant asks whether to include anyone else and checks that they can receive issues in the team repository. Review the [administrator list](updating.md#manage-administrators) with the owner and include it in the approved setup commit. A weekly workflow can then assign release notices without interrupting other developers.
- **Optional [branding](branding.md).** Choose company, product, both or skip. For each one you choose, point to existing guidelines, draft a small starter or defer. A product inherits company guidance by default. It can extend those rules or stand alone. If setup resumes, keep your answers and finish only the missing steps.
- **[Creative storage](branding.md#creative-storage).** Even if you skip branding, connect an existing library, approve creating a private folder outside Git or decide later. The team shares a library reference. Each computer can set its own `AI_OS_CREATIVE_ROOT`. A hosted library needs no mount.
- **Autonomy.** [Compare all five presets](autonomy.md) and choose one for the organization. The initial suggestion is Deliver with up to two story agents at once. See [what each conversation sounds like](autonomy.md#what-you-hear-first). Ask for a longer explanation or a shorter summary without changing permissions. Decide which actions always need a human, which products or repositories use another preset and when you want exceptions. The assistant saves the approved policy in [the brain](../.ai-os/autonomy.json). Run `python3 scripts/autonomy.py` to see what the default means.
- **Concurrency.** Keep the [preset’s story limit](autonomy.md#choose-how-many-stories-run-together) or set your own for the organization or this product. For example, a team can delegate integration and run one story at a time. Every feature in a product shares that limit. Agents still check dependencies and available resources before starting.
- **Optional [company skills](company-plugins.md).** Describe one routine to share and review the new plugin’s name, instructions and files. You can skip this and add it later without running setup again.

- **Development records.** Keep plans, reviews and test results in an approved private location. You can connect an existing private repository or approve creating a separate `dev-records` repository. Products with the same access needs can share one. [See how to find a handoff](records.md).
- **Viewing and maintenance.** Ask how the team wants to [view the brain](#view-the-brain), then whether it wants [reports or automatic repairs](#check-for-drift). These choices are independent of application autonomy. Set them in [preferences.json](../.ai-os/preferences.json) and check them with `python3 scripts/preferences.py`.
- **Process.** Confirm issue ownership, human approval points, the application's own CI policy and recovery. [Connect or create the first Project](boards.md) with the owner's permission. Leave the board pending if access is missing. The [workflow](../.github/workflows/ai-os.yml) automatically checks the brain once you add records. Leave it unchanged.

### What happens to setup examples?

If you need a starting point, ask to see a [setup example](../templates/setup-examples.md). Tell the assistant which parts fit your team. It records your approved version under a unique team ID where needed and removes the rest from your working pages. Test cases and brand wording you chose stay. The original examples remain in `templates/` for future reference. You can also [practice with Dispatch](bootstrap.md#practice-with-dispatch) in conversation or in a separate practice repository.

Review the proposed files. Approve the specific setup plan separately from creating a Project. After the assistant applies the edits, run the following from your AI OS root.

```sh
python3 scripts/verify.py --brain
```

Run this check before committing a brain change at any autonomy level. CI checks the starter automatically and includes the brain once setup begins. It checks the tool bundle, the brain and the local links in the Markdown pages. External URLs are skipped. It rejects duplicate principle IDs, links to setup illustrations and reserved `EXAMPLE-*` references. The owner still checks the facts. If an ID was used twice, confirm what each citation meant before correcting it.

If a brief is unlisted, add the suggested link to [the program and product tree](../programs.md). For a broken link, follow the file and line number in the error. Correct the path, capitalization or heading, or restore the missing destination. Run the check again.

Verify Project access separately with `python3 scripts/boards.py PRODUCT`, replacing PRODUCT with the configured short name.

## Set company priorities

After setup, ask [`co-strategy`](../plugins/geekdojo-ai-os/skills/co-strategy/SKILL.md) which customers to prioritize and what to defer. Claude Code uses `/geekdojo-ai-os:co-strategy`. Codex uses `$geekdojo-ai-os:co-strategy`. You can skip this entirely.

> Help me decide whether the next shift needs a clearer first stop on the printed sheet or a weekly report for the manager. Ask me one question at a time. Draft only.

Review the goal, tradeoffs, affected products and review trigger. With the company owner’s approval, the agent saves the [strategy](../templates/strategy.md) as `company/strategy.md` and links it from both [the brain](../index.md) and [Company](../company/index.md). Ask a fresh session which request should wait and why. Actual work stays on each product’s board.

## Add or change branding

After setup, run [`co-branding`](../plugins/geekdojo-ai-os/skills/co-branding/SKILL.md) in the root of your trusted team AI OS checkout, even if you skipped branding. Leave `os-setup` for new teams.

> Draft guidance for Dispatch. Use our company voice. Show “35 minutes late” beside the warning icon so Maya can read the delay without relying on color.

Review the brand identity, voice, visual identity, design system, asset catalog and usage rights. Name who approves changes and exceptions. Agents apply approved guidance across repositories. Agents pause the affected use for a written requirement, conflicting approvals or unclear asset permissions. For other gaps, agents flag what’s missing and suggest alternatives. Linking a catalog leaves the assets in place and grants no permission to publish.

Use [`co-design-system`](../plugins/geekdojo-ai-os/skills/co-design-system/SKILL.md) to review actual uses, check asset revisions and report drift. [Local asset checks](branding.md#check-a-local-asset) are optional. Ask `co-design-system` to revisit the [creative library](branding.md#creative-storage) at any time.

After setup or on a new computer, ask `os-view` to “Show me our design system” or run `python3 scripts/design_view.py`. The [local design system](branding.md#browse-the-design-system) opens separately from the brain viewer. It works without a connected library, brand profiles, DocFX or another setup step.

## Work with content

The [Content domain](content.md) uses the `content-` prefix. Choose `content-plan` for an outline, `content-write` for a draft or `content-review` for an independent assessment. Supply the audience and sources you already have. You can use these skills even if you skipped strategy and branding.

## View the brain

You have two ways to browse the same Markdown pages. Setup asks which one `os-view` should use by default.

- **Markdown** (`markdown`, default). Open [the brain index](../index.md) in GitHub or your editor. Follow links to principles, products and decisions. There’s nothing else to install.
- **Local website** (`docfx`). DocFX turns the same pages into a searchable site with a table of contents in your browser. It runs on your own computer. The rendered pages stay out of Git. You need the .NET SDK and DocFX on each machine that builds the site.

Ask “Show me the brain” or “Show me the Dispatch product brief.” Use `/geekdojo-ai-os:os-view` in Claude Code or `$geekdojo-ai-os:os-view` in Codex. For a one-off request, say which view you prefer. No one has to change the team default.

For DocFX, check `dotnet --list-sdks` and `docfx --version`. If needed, follow the [DocFX quick start](https://dotnet.github.io/docfx/) for the .NET SDK and run `dotnet tool install -g docfx` with the computer owner's approval. If the tool is unavailable, use Markdown for now. Other skills and your team’s CI do not need DocFX. The official template’s CI builds the viewer before changes reach teams.

From the AI OS folder, these commands show the home page in the saved mode, locate one existing Markdown page and explicitly request a local site. Substitute an actual product filename for the example.

```sh
python3 scripts/view.py
python3 scripts/view.py products/dispatch.md --mode markdown
python3 scripts/view.py --mode docfx
```

Use the printed loopback link. Stop a foreground viewer with Ctrl+C. Run it again after editing to see the latest content. To check a build without starting a server, run `python3 scripts/view.py --mode docfx --build-only`.

## Check for drift

Every preset checks a request against relevant decisions already in context. For a broader comparison, ask [os-drift-audit](drift-audit.md) to inspect one product or topic. The team can use **Report** (`report`, default) or **Automatic repair** (`repair`). When at least two of three reviewers agree on the evidence, repair commits verified factual corrections and pushes them directly to the brain’s default branch. Product decisions always come back to the owner. No audit runs on a timer unless you arrange one.

## Review the setup

The assistant commits the approved records and pushes them to the default branch. There is no pull request. Read the pages it lists and correct anything that is wrong. Verify the actual `AI OS verification` and `gitleaks / scan` jobs on that commit. Report any missing job separately. In a blank session, ask for the user, rule, decision owner, autonomy setting, story limit, tracker and app without restating them. Ask which decisions apply through this product or its program. Check the links in the answer. “No decisions yet” is a valid answer.

## After setup

If you have an existing app, start with a real change you want in that app. Confirm its entry in the product brief. For a new app, ask your assistant to create an ordinary private application repository with a README and clone it alongside your AI OS folder. Confirm the name and location first. Then ask it to record the verified repository and default branch in the product brief.

To start sessions directly in an application or a linked worktree, first verify its **Source** in the indexed product brief. From the AI OS root, preview `python3 scripts/installations.py connect claude --project /path/to/app` or replace `claude` with `codex`. Add `--product SLUG` if needed. Ask separately before applying local settings to each checkout. For a [shared repository](installations.md#shared-repo), establish which team owns this work first. After approval, repeat the command with `--apply` and [verify the connection](installations.md#connect) in a fresh session. You can always start from the team AI OS root instead.

For [Dispatch](bootstrap.md#practice-with-dispatch), decide which depots Maya can see. For example, as the owner you might choose to show only the selected depot so she calls the right driver. Check the program for an existing rule first. If this is a new choice, [record it once](rules.md#record-a-decision) for Dispatch. Ask for a command that puts North delivery N17 (35 minutes late) before N42 (12 minutes late). Keep South’s S03 (60 minutes late) out of the North result. Require a test that checks the actual IDs in order.

This example uses **Deliver**. Follow your own [settings](autonomy.md) for actual handoffs.

1. From AI OS, run `dev-story-create` with one user outcome. Inspect the issue title, permissions, [acceptance cases](../.github/ISSUE_TEMPLATE/story.md), tracker and application destination. Authorize that one issue and its board placement only when satisfied. Keep its actual URL. You can also use **Issues → New issue → Story** and add it to the Project by hand.
2. Run `dev-story` with the returned URL and explicitly identify the separate application checkout. The agent should show the preset and the human checkpoints, claim the issue, present a numbered plan and wait. Approve that version only after checking the cases. A README-only application can receive its first implementation, tests and approved CI in this story. Confirm the new test command and the application job names for pushes and pull requests with the owner. If required CI is missing, stop at the local demonstration.
3. Check application behavior, application CI and a fresh review of the exact change. The AI OS checks only cover the team repository. When a PR is used, the agent waits until it is out of draft before bringing it to you. If the merge is yours, review and merge the app separately, then tell the same session. It moves the story to Built, and to Validated once it has shown it working. Run `git pull` in the application folder to try it yourself. Say when you accept the result and when you release it. Keep acceptance, closure and publication deliberate.

If you’re starting with a customer report, ask [`dev-bug-create`](../plugins/geekdojo-ai-os/skills/dev-bug-create/SKILL.md) to check for related issues and draft a [Development work](../.github/ISSUE_TEMPLATE/work.md) report. Describe the affected version if known, how to trigger the failure and what the user expected. Confirm the issue and board changes before filing. Use the returned URL with `dev-bug`.

## Change your brain

`os-setup` runs once. After that, open a session in your AI OS folder and say what you want in plain words. Use `co-strategy` for [company priorities](#set-company-priorities) and `co-branding` for [brand guidelines](#add-or-change-branding).

- "Use the local DocFX website as our default view. Leave the audit on report only."
- "Enable automatic repairs for verified factual errors in the brain."
- "Show me where the agents stop for approval. For this story only, I want to review the code before commit."
- "Use Delegate for Dispatch, except that I merge changes to sign-in."
- "Keep our approvals as they are and limit Dispatch to three stories at a time."
- "Add a second product called Returns. Its code is in OWNER/REPO."
- "Connect this GitHub Project to Returns."
- "Each depot sees only its own deliveries."

Returns can start without decisions of its own. It inherits any that cover its program. In the last example, the assistant checks which products or programs you mean, records your exact words once and marks the [rationale](rules.md#record-a-decision) `Not stated`. It might later need to know whether this is an access rule or the default view. That's when it should ask.

The assistant asks for any missing details it needs to act. It updates every page the change touches in [the product tree](../programs.md), [the principles](../engineering/principles.md), [the decisions](../index.md#decisions) and [the board list](boards.md), runs the checks and pushes to the default branch. There is no pull request to approve. Sessions doing other work [keep the brain current](rules.md#keep-the-brain-current) in the same way. Git keeps every version, so ask for any change to be undone.

## Welcome an engineer

Give them write access to the AI OS repository, its GitHub Project and the applications. They install the same tools and sign in with steps 1 and 2 of [Get started](../README.md#get-started). In the folder where they keep their projects, they open Claude Code or Codex and paste this with your repository's address in place of `[ADDRESS]`.

```text
Welcome me to our team's Geekdojo AI OS at [ADDRESS]
```

The assistant follows [`welcome`](../plugins/geekdojo-ai-os/skills/welcome/SKILL.md). It connects that repository to their assistant, introduces the product and shows which stories are free. It offers to [connect your computer](branding.md#connect-one-computer) to the team’s creative library if needed. It creates nothing on GitHub.

## Check a plugin change

The [AI OS verification job](../.github/workflows/ai-os.yml) always runs the Python checks. An edit to a brief, decision or board setting normally ends there. You can work on the brain in Codex without installing Claude Code.

If you edit `plugins/`, `.ai-os/company-plugin.json`, the Claude Code or Codex marketplace catalog, or the files that run these checks, the same job also tests the plugin. GitHub Actions provisions a pinned Claude Code CLI on the runner. No model sign-in is required. Before merging a plugin customization, check that this step passed on the revision you intend to keep.

To reproduce that step in a trusted checkout with Claude Code, run these commands from the root.

```sh
claude plugin validate --strict .
claude plugin validate --strict ./plugins/geekdojo-ai-os
claude plugin test ./plugins/geekdojo-ai-os
```

The first two commands validate the marketplace and plugin. The third runs the board against simulated GitHub responses. A valid manifest alone cannot tell you whether the board works.

GitHub compares the entire push or the pull request since its branch point. A first push that adds the plugin, an uncertain comparison and a manual **Actions → AI OS → Run workflow** all run the full plugin checks. Geekdojo’s official template always runs them. For the official template, a configured company plugin or the [release process](releasing.md), the plugin step also runs `python3 scripts/check_hosts.py` and `python3 scripts/check_projects.py`. The second command exercises two teams, application worktrees, updates and disconnection. With both CLIs available, this checks clean installs in disposable profiles. It compares the enabled versions and skill files for each plugin. The board tests apply only to Geekdojo AI OS.

## Maintain the two halves

Fresh sessions read the brain directly from the checkout. Run `git pull --ff-only` there before you start work. A product decision needs no plugin refresh. Put company routines in [your own plugin](company-plugins.md). Follow the team’s review process, then [refresh the approved connections](company-plugins.md#change-a-skill) on each computer. Keep Geekdojo AI OS and its manifest versions tied to the upstream release.

To stop using one team on this computer, find its marketplace with `python3 scripts/installations.py list claude` and preview `python3 scripts/installations.py disconnect claude --market ai-os-123`. Substitute the actual ID and assistant. Review the [disconnect steps](installations.md#disconnect) before approving `--apply`. If the local clone is already gone, use [missing folder recovery](installations.md#missing-folder).

## Get product updates

Ask `os-update` to check for a published release or review an update in isolation. The team's [weekly check](updating.md#weekly-check) uses the official template's stable release metadata. Change administrators later with the owner's approval. After a team update, [refresh existing assistant connections](updating.md#refresh-your-assistant). Installation always needs the owner’s approval. See [updates and rollback](updating.md) for the manual command, customized teams and releases that predate this skill.
