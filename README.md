# Geekdojo AI OS

**For Claude Code and Codex.** If someone asks you to set up Geekdojo AI OS, start with the [assistant setup instructions](process/bootstrap.md). If they’re joining an existing team, start with [welcome](plugins/geekdojo-ai-os/skills/welcome/SKILL.md) in that team’s repository. For an existing team looking for a new release, [update the team copy](#update-a-team-copy). Read the relevant instructions before taking action.

<details>
<summary>Read the full setup guide with GitHub CLI</summary>

If the setup link fails or returns only a summary, run this from any folder. It displays the complete guide for a new team. You can read it before cloning the template or installing the plugin.

```sh
gh api --hostname github.com -H 'Accept: application/vnd.github.raw' repos/geekdojo/geekdojo-ai-os-template/contents/process/bootstrap.md
```

</details>

Give each new coding session the same product context and a shared process for delivering changes. Create a separate AI OS repository from this template for each team. Keep the applications it supports in their own repositories.

- **The brain** records who you are building for, the program and product tree, engineering principles, decisions, exceptions and the map of application repositories. Your agents keep it current as you make decisions. Begin at [the brain index](index.md).
- **The process** supplies the Geekdojo AI OS plugin for Claude Code and Codex, GitHub issue templates, a Project board reader, a dependency scheduler, review and verification scripts and CI for the team repository. Your team chooses how much work to delegate. Each application keeps its own CI policy.

## Where should agents stop and ask?

You might start by asking “How are you going to build this?” Later you might ask “Which customer problem should we solve next?” [Compare the same request at five settings](process/autonomy.md#what-you-hear-first). You can ask for the full plan or a shorter answer at any setting.

Choose a [preset](process/autonomy.md) in setup. You can stay at the same level for years, or change it for one product, repository or story.

| Level | Concurrent story agents | What you keep |
| --- | --- | --- |
| ●○○○○ **Assist** | 0 | You make every change. The agent suggests an approach. |
| ●●○○○ **Implement** | 1 | You approve the plan and inspect the code before commit. |
| ●●●○○ **Deliver** | 2 | You approve the plan, review the PR and merge it. |
| ●●●●○ **Delegate** | 4 | You approve the story plan and handle exceptions. Agents can integrate eligible changes. |
| ●●●●● **Direct** | Automatic | You approve a feature or epic plan. Agents coordinate and integrate the stories it covers. |

At every level, agents keep draft pull requests out of your updates. If they need a decision first, they bring you the story, the question and the evidence. [See when a pull request is ready](process/checks.md#from-draft-to-handoff).

Every feature in a product shares one [story limit](process/autonomy.md#choose-how-many-stories-run-together). You can set a different limit without changing who approves the work. Assist keeps implementation with you.

Deliver is the initial suggestion. Tell your assistant, “Use Delegate for the dashboard. I want to review database migrations myself.” It shows you the change before recording it in the brain. A single story can add oversight. Only you can change the standing policy. Human acceptance, production, release and publication decisions remain yours.

## Get started

1. [Create a GitHub account](https://github.com/signup) if needed. [Install GitHub CLI](https://cli.github.com/), run `gh auth login -s project` and sign in to **GitHub.com**. The last part lets your assistant use your board.
2. Install [Claude Code](https://code.claude.com/docs/en/quickstart) or [Codex CLI](https://developers.openai.com/codex/cli/). Open it in the folder where you keep your projects.
3. Paste this prompt into the assistant.

```text
Set up Geekdojo AI OS for me following the instructions at https://github.com/geekdojo/geekdojo-ai-os-template
```

Your assistant asks whether your team already has one, checks for Git and Python 3.10 or newer, asks about your first product and your preferred level of autonomy, and proposes a private team repository. An existing organization-internal copy also works. You approve the destination, plugin installation and Project. You can start before writing any code or making your first product decision. Agents record lasting choices as you make them. To try it first, [rehearse with Dispatch](process/bootstrap.md#practice-with-dispatch) in chat or use a separate practice repository.

Your assistant can offer [examples during setup](templates/setup-examples.md). You decide what to adopt or change. Before it finishes, the assistant checks that the working pages contain your choices and clears unused setup material. The [setup guide](process/setup.md#what-happens-to-setup-examples) explains what the checks catch.

[Inspect the setup commands](process/setup.md) · [Build your first product](process/setup.md#after-setup)

## Find your way around

Open [index.md](index.md) to read the brain. Each session starts from this same map. If a customer asks why a product works a particular way, follow [programs.md](programs.md) to its product brief and look for the numbered decision behind it.

| What you’re looking for | Where it lives |
| --- | --- |
| Customers, goals and priorities | [Company](company/index.md) |
| Rules for building software | [Engineering principles](engineering/principles.md) and [exceptions](engineering/standard-exceptions.md) |
| Programs, products and the repositories they use | [Tree](programs.md), [program briefs](programs/) and [product briefs](products/) |
| Decisions and the owner’s reasons | [Decision index](index.md#decisions) and [records](decisions/) |
| Brand profiles and design guidance | [Branding](branding/index.md) |
| How agents work | [Process](process/rules.md), [skills](plugins/geekdojo-ai-os/skills/), [scripts](scripts/) and [templates](templates/) |

The hidden `.ai-os/` folder holds internal settings for GitHub Projects, autonomy and viewing or auditing the brain. Application code and frequent development records stay in their own locations.

## View and maintain the brain

Setup asks which view you prefer. Both read the same pages.

- **Markdown** opens [the index](index.md) in GitHub or your editor. It needs no extra software.
- **Local website** uses [DocFX](process/setup.md#view-the-brain) to add navigation and search in your browser. The site stays on your computer.

Ask `os-view` for the whole brain, a product or a decision. You can switch views for one request without changing the team default.

When a request conflicts with a decision already in context, the agent brings the choice back to you. Ask [os-drift-audit](process/drift-audit.md) for a focused comparison of the brain and the code. Start with a report or let the audit push verified factual corrections directly to your brain’s default branch after independent review. Changing a product decision always takes an owner.

### Choose what comes first

The `co-` prefix stands for **Company**. After setup, run [`co-strategy`](plugins/geekdojo-ai-os/skills/co-strategy/SKILL.md) from your team’s AI OS folder to give agents a reason to recommend one customer request over another.

> Use `co-strategy` to weigh a clearer shift sheet against a weekly mileage report. We want drivers to start their shifts without calling dispatch. Show me what should wait and when to reconsider. Draft only.

You decide which customers to serve first and how to judge the result. With your approval, the agent saves the [strategy](templates/strategy.md) in the shared brain. Future planning sessions can explain your priorities. The board stays as you left it.

### Use your brand across repositories

`os-setup` asks once whether to include [branding](process/branding.md) for the company, the product, both or neither. For each one, link existing guidelines, draft a small starter or decide later. Products inherit company guidance by default. They can extend it or stand alone.

A separate [creative storage choice](process/branding.md#creative-storage) lets you connect a library, approve a new private folder outside Git or decide later. You can skip branding and still connect storage. New teammates use `welcome` to connect their own computers.

To add or change guidance later, run [`co-branding`](plugins/geekdojo-ai-os/skills/co-branding/SKILL.md) from the root of your team’s trusted AI OS checkout. Skip setup.

> Use `co-branding` for Dispatch. Keep our company voice. In both the dashboard and the driver app, show the depot name beside each status icon. Show me a draft first.

Agents flag gaps and suggest alternatives. Agents pause the affected use for a written requirement, conflicting approvals or unclear asset permissions. The skill never imports or publishes assets automatically.

Ask `os-view` to “Show me our design system” or run `python3 scripts/design_view.py` from this folder and open the printed local link. The [interactive guide](process/branding.md#browse-the-design-system) uses your team’s profiles. It needs only Python and a browser. With no profiles yet, you can still see what’s missing.

Use [`co-design-system`](plugins/geekdojo-ai-os/skills/co-design-system/SKILL.md) to check actual work against the selected brand profile. Teams can use library IDs alone or [check a file in a local or mounted library](process/branding.md#check-a-local-asset). No asset storage is required in Git.

> Use `co-design-system` to compare the Dispatch print button with our icon catalog and the mark on the printed sheet with the approved proof. Show any drift before we change either one.

### Plan, write and review content

The [Content skills](process/content.md) use your product brief, sources and any approved strategy, voice and design guidance. Start wherever you need help. For example, ask for a review of a page you wrote yourself.

> Use `content-review` on this guide. Could a first-time reader follow it without taking the course? Check the steps against the current release and leave the draft unchanged.

### Share your own skills

Does every shift lead write the same handoff? Teach the team’s assistant how to draft it once. Choose a company plugin during `os-setup` or [add one to your existing brain](process/company-plugins.md). Teammates pull the private repository and can enable those skills for this team in Claude Code or Codex. You decide when to change it, independently of Geekdojo AI OS releases.

## Join a team that already has one

Get write access to your team's AI OS repository, its GitHub Project and the applications. Follow steps 1 and 2 above, then paste this with the address the team's owner gave you in place of `[ADDRESS]`. Never use an address from anyone else, because joining installs a plugin that runs on your computer.

```text
Welcome me to our team's Geekdojo AI OS at [ADDRESS]
```

Your assistant connects your computer, introduces the product and shows which stories are free. It creates nothing on GitHub.

### Work with several teams on one computer

Open Acme’s storefront in one session and Contoso’s billing app in another. After you [connect each project](process/installations.md#connect), the same `dev-story` skill uses that team’s brain, GitHub Project and review rules. Each team chooses its own AI OS version and optional company skills.

Use a fresh session for a different team. If two divisions [share an application](process/installations.md#shared-repo), choose which brain to use before starting work. You can [disconnect one team](process/installations.md#disconnect) without deleting its files or changing the others. For clients that require separate access, use separate credentials and filesystem boundaries too.

## How work moves

| Scope | Start | Next step |
| --- | --- | --- |
| Team | `os-setup` configures the brain, process and first GitHub Project, once | Check the setup in a fresh session |
| Brain | `os-view` opens the index or a named page | `os-drift-audit` checks a topic and can repair verified factual errors |
| Company | `co-strategy` defines customers, goals and priorities. `co-branding` records brand guidelines. | `co-design-system` applies the selected rules and reports design drift. |
| [Content](process/content.md) | `content-plan` maps the audience, purpose and structure | `content-write` drafts or revises copy. `content-review` independently checks the writing and evidence. |
| New engineer | `welcome` connects their computer and introduces the product | They pick a free story |

### Software Development

Choose the work type, then the step you need. You can start with an existing GitHub issue. Closeout always needs a separate request from the owner.

| Work type | Planning | Development | Closeout |
| --- | --- | --- | --- |
| Story | [`dev-story-create`](plugins/geekdojo-ai-os/skills/dev-story-create/SKILL.md) | [`dev-story`](plugins/geekdojo-ai-os/skills/dev-story/SKILL.md) | [`dev-story-close`](plugins/geekdojo-ai-os/skills/dev-story-close/SKILL.md) |
| Bug | [`dev-bug-create`](plugins/geekdojo-ai-os/skills/dev-bug-create/SKILL.md) | [`dev-bug`](plugins/geekdojo-ai-os/skills/dev-bug/SKILL.md) | [`dev-bug-close`](plugins/geekdojo-ai-os/skills/dev-bug-close/SKILL.md) |
| Feature | [`dev-feature-create`](plugins/geekdojo-ai-os/skills/dev-feature-create/SKILL.md) | [`dev-feature`](plugins/geekdojo-ai-os/skills/dev-feature/SKILL.md) | [`dev-feature-close`](plugins/geekdojo-ai-os/skills/dev-feature-close/SKILL.md) |
| Epic | [`dev-epic-create`](plugins/geekdojo-ai-os/skills/dev-epic-create/SKILL.md) | [`dev-epic`](plugins/geekdojo-ai-os/skills/dev-epic/SKILL.md) | [`dev-epic-close`](plugins/geekdojo-ai-os/skills/dev-epic-close/SKILL.md) |

The creation skills record approved [dependencies in GitHub](process/dependencies.md). A blocked feature holds its stories. Planning agents identify the files each story will change and the [shared resources](process/scheduling.md#paths-and-shared-resources) it needs. The scheduler compares those reservations before proposing parallel starts. Two stories can compete for the same API contract even when they change different repositories.

The owner approves filings before they happen. For `dev-story` or `dev-bug`, use `#12` in the current product, `dashboard#12`, `OWNER/REPO#12` or a full issue URL. The agent checks the registered repositories before [claiming the story](process/boards.md#show-where-work-stands). At Assist it gives advice only. Each application PR links to its story or bug. To add a product or record a decision, [say so in plain words](process/setup.md#change-your-brain). For a first standalone story, neither a parent nor a custom issue type is needed. If your assistant cannot launch independent sessions, use the [review brief](templates/review.md) in a fresh session.

### Report a bug

> Use `dev-bug-create` to draft a report for Dispatch. On version 1.4, switch from North to South. The heading changes but the list still shows North’s deliveries. Refreshing the page fixes it. Show me the draft first.

The assistant checks existing issues, asks about impact and proposes a test that would catch the failure. Review the [report](.github/ISSUE_TEMPLATE/work.md) and its destination before filing. Pass the verified URL to `dev-bug` when you want to start the fix.

If a story fails during [combined validation](process/rules.md#when-a-check-fails), the manager sends the failing case back to the original issue. A separate defect becomes a finding for you to review while other checks continue.

## Close out work when you're ready

A later feature can break a story that passed yesterday. The builder’s worktree stays available through validation. The builder can remove a finished reviewer’s or verifier’s temporary copy once the worker has released it and the evidence is saved. Closeout checks again for leftovers.

> Ready to run `dev-epic-close #80` when you are.

Ask for `dev-story-close` for a story, `dev-bug-close` for a fix, [`dev-feature-close`](plugins/geekdojo-ai-os/skills/dev-feature-close/SKILL.md) for its whole feature or [`dev-epic-close`](plugins/geekdojo-ai-os/skills/dev-epic-close/SKILL.md) for the epic. One request covers the children. The manager checks their current results and the combined behavior before removing eligible worktrees. If a story needs another look, you'll see which check failed and who can pick it up.

[Closeout](process/closeout.md) always waits for you, even at Direct. Acceptance and GitHub issue closure stay separate. Keep plans, reviews and test results in your existing private location or an optional [development records repository](process/records.md).

## Update a team copy

Ask Claude Code or Codex in your team AI OS folder.

> Check whether there’s a newer release of Geekdojo AI OS. Show me what would change before installing anything.

The [weekly release check](process/updating.md#weekly-check) opens one issue for the team's administrators when a stable release becomes available. During setup your GitHub login is the default recipient. You can name others too. [`os-update`](plugins/geekdojo-ai-os/skills/os-update/SKILL.md) compares the [installed version](VERSION) with the official release. You can preview the changes in a separate worktree, review local customizations and choose when to install. Only the team owner can approve installation, at every autonomy level. After your team updates, your assistant checks for a local version mismatch and helps you [refresh the connection](process/updating.md#refresh-your-assistant).

Your [company plugin](process/company-plugins.md) has its own version. The preview checks that its files and registrations stay intact. If there’s no stable release yet, there’s nothing to install.

Each [release](https://github.com/geekdojo/geekdojo-ai-os-template/releases) uses calendar versioning (CalVer). The first release in a UTC month ends in `.0`, for example `2026.12.0`. The next one that month is `2026.12.1`. If your team copied the template before the first release, follow the [first upgrade procedure](process/updating.md#first-upgrade-for-an-older-team).

Each release includes notes for your team and a version-specific `upgrade-guide-for-agents.md`. See the [update and rollback procedure](process/updating.md) or [maintainer release process](process/releasing.md).

## What's in the checkout

- [Engineering principles](engineering/principles.md), [program and product tree](programs.md), [decision template](decisions/template.md)
- [Work brief](templates/work.md), [plan](templates/plan.md), [private evidence](templates/record.md), [approval rules](process/rules.md)
- [GitHub Projects and the Claude Code board mod](process/boards.md), [scheduling](process/scheduling.md), [PR checks](process/checks.md) and [optional verification examples](scripts/recipes/README.md)

Run `python3 scripts/verify.py` in a trusted fresh clone. Use `python3 scripts/verify.py --brain` after setup. GitHub also [tests the plugin](process/setup.md#check-a-plugin-change) whenever you change it. A brain-only edit needs no local Claude Code installation. Application checks run in the corresponding application repository.

## Support Geekdojo AI OS

If Geekdojo AI OS saves you time, [sponsor Geekdojo on GitHub](https://github.com/sponsors/geekdojo). Your support helps me maintain the skills, test upgrades on Claude Code and Codex and keep the tutorial current.

## License

[Apache License 2.0](LICENSE). You can use this template, change it and keep your copy private. If you pass any of it on, include the license and the [NOTICE](NOTICE), which names Geekdojo, and mark the files you changed.

The license covers what came from this template. What your team adds is yours. Your team decides who sees it.

If you build something with Geekdojo AI OS, please say "Built with Geekdojo AI OS" and link to [geekdojo.com](https://geekdojo.com/). The license doesn't require it.
