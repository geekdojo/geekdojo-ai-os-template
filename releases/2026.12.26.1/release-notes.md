# Geekdojo AI OS 2026.12.26.1

Choose how much to delegate and how many stories your team can work on at once. A product can span multiple repositories and share one GitHub Project.

- **Work across teams.** [Connect separate client or division projects](../../process/installations.md) in Claude Code and Codex. Each session uses its own brain, board, company skills and review settings.
- **Share private skills.** Add an optional [company plugin](../../process/company-plugins.md) during setup or later. Give it its own version and install it alongside Geekdojo AI OS. CI checks both plugins and upgrades check that the private files and registrations survive.

- **Find your brain in the open.** Start at [index.md](../../index.md). Browse the company, engineering, program, product, branding and decision folders directly. Ordinary repository searches now find your decisions. Only settings and internal metadata stay under `.ai-os/`.
- **Choose which examples become team rules.** During setup, adopt an example in your own words, adapt it or leave it out. The [originals](../../templates/setup-examples.md) stay available for reference. Verification flags duplicate engineering principle IDs and citations to reserved `EXAMPLE-*` IDs. Existing teams review any leftovers with the owner before upgrading.
- **Set the pace.** Assist, Implement, Deliver, Delegate and Direct start with 0, 1, 2, 4 or automatically limited story agents. Set a different limit for your organization or product. Assist keeps implementation with a person.
- **Choose how much detail you hear.** Plans open with the customer outcome and the decision you face. Your preset guides the explanation, from a walkthrough of the code to a choice between customer priorities. Ask for more or less detail without changing approvals.
- **Review work when it’s ready.** Agents open draft PRs by default and check that the PR is still open before pushing fixes. At every autonomy level, you hear about the issue while the PR is in draft. Agents share the PR only after confirming it’s out of draft.
- **Coordinate contributions.** Track GitHub prerequisites, including blocked parent features. Reserve the files, contracts and devices that other people and agents are using. The scheduler accepts [literal paths](../../process/scheduling.md#paths-and-shared-resources) such as `app/customers/[id]/page.tsx`. A shared contract ID can coordinate changes across repositories.
- **Start with an empty decision history.** Setup still needs a decision owner and a concrete engineering rule. Record a lasting choice when it happens. One decision can cover several products or an entire program. The brain check verifies links and scope.
- **See who said what.** New [decision records](../../process/rules.md#record-a-decision) separate the choice, the owner's exact words and any reason they gave or confirmed. A reason can stay unstated. Agents label their own interpretations separately.
- **Keep secret scanning in your repository.** The `gitleaks / scan` check uses the workflow shipped with your copy of AI OS. It downloads a specific Gitleaks release and verifies its checksum. Future scanner changes arrive through `os-update` for your review.
- **Check plugin changes.** GitHub runs Python verification on branch pushes and pull requests. When your plugin, catalogs or verification tools change, the same job also validates the plugin and tests the board. See [how to check a plugin change](../../process/setup.md#check-a-plugin-change).
- **Find missing pages before handoff.** Verification flags unlisted program and product briefs, broken local links and missing Markdown headings. The check runs offline and points to the file to fix.
- **Keep the brain useful.** Browse Markdown or a local DocFX site with `os-view`. The DocFX viewer includes the Content guide. Official template CI now builds the viewer. Ask `os-drift-audit` to report discrepancies. Automatic repairs need a separate owner decision.
- **Choose what comes first.** Use `co-strategy` to define the customers you serve, set an observable goal and decide which requests can wait. Agents can explain those priorities without changing the backlog.
- **Share brand guidance across repositories.** Choose company, product or both during `os-setup`, or skip branding. Existing teams can run `co-branding` in their trusted AI OS root at any time. Products inherit company guidance by default and can extend it or stand alone. Assets stay in place.
- **Browse your design system.** Ask `os-view` for the interactive guide. It uses existing brand profiles and works without a connected library. Use `co-design-system` for an authorized asset comparison or a drift report.
- **Report a bug.** `create-bug` checks for related issues and drafts the reproduction, impact and expected result. Use `dev-issue` and `dev-issue-close` for the fix. A failing acceptance case goes back to its existing issue.
- **Close out work on your schedule.** Ask for `dev-issue-close`, `dev-feature-close` or `dev-epic-close`. The manager checks the children and flags any validation that needs repeating. `dev-issue` can remove clean review copies after saving evidence. Closeout checks for leftovers and handles the builder’s worktree. Keep handoffs in your private evidence location or connect a separate private records repository.
- **Start from the board.** In Claude Code, run `/ai-os-board` and choose **Work** on a story, bug, feature or epic. Refresh after it ships to request **Close**. The matching skill checks the handoff and leaves the GitHub issue open.
- **Keep reading while GitHub responds.** The pane refreshes in the background and keeps the last snapshot visible. If a check takes ten seconds, choose Work or Close again once the board updates. Retry only refreshes the board.
- **Stay current.** Ask `os-update` what has changed. A weekly workflow assigns release notices to the administrators you choose. After your team adopts an upgrade, each assistant checks its plugins against the team’s versions. Only the owner can approve installation.

## For anyone who tried the template before launch

If your brain is under `.ai-os/knowledge/`, follow the [first upgrade procedure](../../process/updating.md#first-upgrade-for-an-older-team) with this release’s updater. Review the relocated files and links in a separate preview. Keep your original checkout intact and skip setup.

This is the first DateVer release. The previous template carried AGPL-3.0. This version includes Apache-2.0 and a NOTICE file. Review both files before adopting the update. If you used a pre-release copy, confirm your product map, GitHub Project settings, process customizations and human checkpoints. Leave current approvals in place until the owner decides otherwise. Keep the team checkout and the application repositories separate.

[Upgrade guide for agents](https://github.com/geekdojo/geekdojo-ai-os-template/blob/2026.12.26.1/releases/2026.12.26.1/upgrade-guide-for-agents.md)

If Geekdojo AI OS saves your team time, [sponsor Geekdojo](https://github.com/sponsors/geekdojo) to help fund maintenance and testing on Claude Code and Codex.
