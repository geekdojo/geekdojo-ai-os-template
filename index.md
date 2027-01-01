# Team brain

Start here to understand your team’s products and the decisions behind them. Each product can have several application repositories and one GitHub Project.

| What do you need to know? | Where to look |
| --- | --- |
| Who are we building for? | [Company and strategy](company/index.md) |
| Which product and repositories does this involve? | [Program and product tree](programs.md) |
| Which rules and exceptions apply? | [Engineering principles](engineering/principles.md) and [approved exceptions](engineering/standard-exceptions.md) |
| What has the owner already decided? | [Numbered decisions](#decisions) |
| How should this product look and sound? | [Branding and design system](branding/index.md) |

## Using this repository

For the first setup, run `os-setup`. Replace each marked prompt in your working pages with an agreed answer or an explicit open question. Keep only the examples the owner has adopted as team guidance. Keep the blank forms available for future records. Run `python3 scripts/verify.py --brain` from the AI OS root to check the structure. The check validates declared scope and links. Confirm the meaning with the owner. Then open a fresh session and try the steps below. From then on agents keep these pages current and push their changes straight to the default branch. [The rules](process/rules.md#keep-the-brain-current) say how.

Ask `os-view` to show the brain as Markdown or a searchable local DocFX site. Use `os-drift-audit` for a separate, focused comparison of the brain and the product. Viewing or opening a session never starts an audit. A [weekly workflow](process/updating.md#weekly-check) routes release notices to team administrators. Your assistant checks your local plugins against the version your team adopted. Ask `os-update` to explain it. Only the owner can approve installation.

## Start a session

1. Read the [working rules](process/rules.md) and [engineering principles](engineering/principles.md). Check for [approved exceptions](engineering/standard-exceptions.md) that apply to this change.
2. Follow the [program and product tree](programs.md) to the product and its program. Find the user outcome, product constraints and repository map. Check both briefs for relevant decisions. If none apply, say so and continue.
3. Read [autonomy](process/autonomy.md). Start with the team's default in [autonomy.json](.ai-os/autonomy.json). Resolve product, application and story before announcing who will implement, review and merge. Mention any exception that could apply.
4. Check the live issue in its tracker. Match the target to the application checkout, its default branch and its own instructions. If two repositories could be the target, ask before editing.

[Check the request against the decisions already in context](process/rules.md#check-for-a-conflicting-decision). Before proposing work, name the customer, the rule that matters, the repository that will change and any decision that still needs an owner.

For work already in progress, check the product’s private evidence location for the current handoff. Keep daily plans, reviews, test results and worktree details there. Preserve lasting decisions here.

## Company strategy

Use `co-strategy` to agree on customers, goals and priorities across products. This step is optional. Use the [strategy template](templates/strategy.md) for a draft. When the company owner approves it, link `company/strategy.md` here and from [Company](company/index.md). When weighing competing requests, use the approved priorities to explain what can wait and when to revisit the choice. Check the board for the current order of work.

## Branding

Company and product [brand profiles](process/branding.md) are optional. Use `co-branding` to add them or revise approved guidance. Ask `os-view` to [show the interactive design system](process/branding.md#browse-the-design-system) from this checkout. Use `co-design-system` to check asset variants against the selected profile and report design drift. For customer-facing work, read the applicable voice, visual identity, design system and asset permissions. A product can have its own profile across all its repositories.

## Creative storage

[Connect a creative library](process/branding.md#creative-storage) with the owner’s approval. Keep the shared library reference here and local paths on each machine. Check file access separately from asset approval.

## Decisions

This list can start empty. When the owner makes a lasting choice, copy the [decision template](decisions/template.md) to the next numbered file in `decisions/` using four digits, a hyphen and a short name. Enter the owner and date (YYYY-MM-DD). [Separate the choice, the owner's words and the reason](process/rules.md#record-a-decision). A missing reason can stay unstated. Keep an agent's inference separate whenever you explain or apply the decision.

Add each record below these instructions, before Backlog, using a link beginning with `decisions/`. Link back to it from each product or program named in **Applies to** using `../decisions/`. Products inherit program decisions through their program brief. Remove any stale “No decisions yet” note. When a choice changes, preserve the reasoning, link both records to each other and mark the earlier entry here “superseded by” with the new number.

## Backlog

Use the [work brief](templates/work.md) with `dev-story-create`, `dev-bug-create`, `dev-feature-create` or `dev-epic-create`. Return failures of an existing acceptance case to that issue before proposing a new one. Review the proposed issue and its destination before authorizing that one filing. Use the product’s GitHub Project and live issues for current ownership, priority and state. Keep the reason for it here.

| State | What it says | Who says it |
| --- | --- | --- |
| Backlog | Agreed outcome and acceptance cases. Nobody is on it | The session that files or releases it |
| In progress | Someone is working on it right now | The session that claims it, before planning |
| Blocked | Another issue or outside event must happen first | The session filing or managing the work |
| Built | Integrated in the target repository. Not yet shown working where it runs | The session that built it |
| Validated | Behavior demonstrated where it runs | The session that showed it |
| Accepted | Explicit human sign-off | The owner, never an agent alone |
| Shipped | In a release its users have | The session that confirms the release is out |
| Dropped | Not doing it, and the issue says why | The owner |

`os-setup` gives your GitHub Project these states and the development skills [keep them true](process/boards.md#show-where-work-stands). A dependency holds the waiting issue and all its children. A story in Backlog can start only after its parent is clear and the manager has reserved a slot, files and shared resources. On a board with only these states, closing an issue does not change its state. Closing an issue and accepting a feature are separate decisions.

## Maintenance

Keep additional team notes in `notes/`. Link each page from the section where a reader would look for it. Search from the repository root for a phrase, then check the product’s scope, decision status and any replacements before relying on a match.

Compare the design and run instructions with the integrated product. Correct stale guidance. Periodically give a fresh session just this index and an issue, then check whether it can find the right product, constraint and test. Keep sensitive evidence in its approved private location.
