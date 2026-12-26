# The project brain

This repository holds the context and process shared by your products. Keep application code and tests in their own repositories.

For the first setup, run `os-setup`. Replace each marked prompt in your working pages with an agreed answer or an explicit open question. Keep the original copy templates. Run `python3 .ai-os/verify.py --brain` from the AI OS root to check the structure. Then open a fresh session and try the steps below. From then on agents keep these pages current and push their changes straight to the default branch. [The rules](../rules.md#keep-the-brain-current) say how.

## Start a session

1. Read the [working rules](../rules.md) and [engineering principles](engineering-principles.md). Check for [approved exceptions](standard-exceptions.md) that apply to this change.
2. Follow the [program and product tree](programs.md) to the product brief. Find the user outcome, product constraints, relevant decisions and repository map.
3. Check the live issue in its tracker. Match the target to the application checkout, its default branch and its own instructions. If two repositories could be the target, ask before editing.

Before proposing work, name the customer, the rule that matters, the repository that will change and any decision that still needs an owner.

## Decisions

Copy the [decision template](decisions/template.md) to a numbered file such as `decisions/0001-view-ownership.md`. Enter the owner and date (YYYY-MM-DD). Link each record here using a relative path beginning with `decisions/` and from its product brief using `../decisions/`. Preserve the reasoning when a choice changes. Mark the earlier record superseded and link the two both ways.

## Backlog

Use the [work brief](../templates/work.md) with `create-story`, `create-feature` or `create-epic`. Review the proposed issue and its destination before authorizing that one filing. Keep current ownership, priority and state in the product's tracker. A board can show that same work. Keep the reason for it here.

| State | What it says | Who says it |
| --- | --- | --- |
| Backlog | Agreed outcome and acceptance cases. Nobody is on it | The session that files or releases it |
| In progress | Someone is working on it right now | The session that claims it, before planning |
| Blocked | Something outside the work holds it up, and the issue says what | The session that is stuck |
| Built | Merged in the target repository. Not yet shown working where it runs | The session that built it |
| Validated | Behavior demonstrated where it runs | The session that showed it |
| Accepted | Explicit human sign-off | The owner, never an agent alone |
| Shipped | In a release its users have | The session that confirms the release is out |
| Dropped | Not doing it, and the issue says why | The owner |

`os-setup` gives your GitHub Project these states and the development skills [keep them true](../boards.md#show-where-work-stands). On a board with only these states, closing an issue does not change its state. Closing an issue and accepting a feature are separate decisions.

## Maintenance

Compare the design and run instructions with the integrated product. Correct stale guidance. Periodically give a fresh session just this index and an issue, then check whether it can find the right product, constraint and test. Keep sensitive evidence in its approved private location.
