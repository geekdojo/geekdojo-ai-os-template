# Geekdojo AI OS

**For Claude Code and Codex.** If someone asked you to set up Geekdojo AI OS, start with the [assistant setup instructions](.ai-os/bootstrap.md). Read them before taking action. You can start without a plugin or a clone. If links are unavailable, read `.ai-os/bootstrap.md` from this repository using GitHub CLI.

Give each new coding session the same product context and a shared process for delivering changes. Create **one separate repository** from this template for your team. Keep the applications it supports in their own repositories.

- **The brain** records who you are building for, the program and product tree, engineering principles, decisions, exceptions and the map of application repositories. Begin at [the brain index](.ai-os/knowledge/index.md).
- **The process** supplies the Geekdojo AI OS plugin for Claude Code and Codex, GitHub issue templates, a Project board reader, a dependency scheduler, review and verification scripts and CI for the team repository. The owner approves plans, reviews changes, merges and decides what to release.

## Get started

1. [Create a GitHub account](https://github.com/signup) if needed. [Install GitHub CLI](https://cli.github.com/), run `gh auth login` and sign in to **GitHub.com**.
2. Install [Claude Code](https://code.claude.com/docs/en/quickstart) or [Codex CLI](https://developers.openai.com/codex/cli/). Open it in the folder where you keep your projects.
3. Paste this prompt into the assistant.

```text
Set up Geekdojo AI OS for me following the instructions at https://github.com/geekdojo/geekdojo-ai-os-template
```

Your assistant checks for Git and Python 3.10 or newer, asks about your first product and proposes a private team repository. You approve the destination, plugin installation and Project. You can start before writing a line of application code. Ask for the [Dispatch example](.ai-os/bootstrap.md#practice-with-dispatch) if you want a practice product.

[Inspect the setup commands](.ai-os/setup.md) · [Build your first product](.ai-os/setup.md#after-setup)

## How work moves

| Scope | Define and file | Deliver |
| --- | --- | --- |
| Team | `os-setup` configures the brain, process and first GitHub Project | Check the setup in a fresh session |
| Story | `create-story` drafts one GitHub issue with acceptance cases | `dev-issue` proposes a plan and works in the registered application |
| Feature | `create-feature` identifies stories and shared constraints | `dev-feature` coordinates issue sessions and checks the combined result |
| Epic | `create-epic` breaks a customer goal into useful releases | `dev-epic` coordinates approved feature starts and brings decisions back to you |

The owner approves filings and board changes before they happen. The matching development skill takes a verified issue URL. For a first standalone story, neither a parent nor a custom issue type is needed. If your assistant cannot launch independent sessions, use the [review brief](.ai-os/templates/review.md) in a fresh session.

## What's in the checkout

- [Engineering principles](.ai-os/knowledge/engineering-principles.md), [program and product tree](.ai-os/knowledge/programs.md), [decision template](.ai-os/knowledge/decisions/template.md)
- [Work brief](.ai-os/templates/work.md), [plan](.ai-os/templates/plan.md), [private evidence](.ai-os/templates/record.md), [approval rules](.ai-os/rules.md)
- [GitHub Projects and the Claude Code board mod](.ai-os/boards.md), [scheduling](.ai-os/scheduling.md), [PR checks](.ai-os/checks.md) and [optional verification examples](.ai-os/recipes/README.md)

Run `python3 .ai-os/verify.py` in a trusted fresh clone. Use `python3 .ai-os/verify.py --brain` after setup. Application checks run in the corresponding application repository.

## License

[GNU Affero General Public License v3.0](LICENSE).
