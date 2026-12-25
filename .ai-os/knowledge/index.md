# The project brain

This repository holds the context and process shared by your products. Keep application code and tests in their own repositories.

For the first setup, run `os-setup`. Replace each marked prompt in your working pages with an agreed answer or an explicit open question. Keep the original copy templates. Run `python3 .ai-os/verify.py --brain` from the AI OS root to check the structure. Then open a fresh session and try the steps below.

## Start a session

1. Read the [working rules](../rules.md) and [engineering principles](engineering-principles.md). Check for [approved exceptions](standard-exceptions.md) that apply to this change.
2. Follow the [program and product tree](programs.md) to the product brief. Find the user outcome, product constraints, relevant decisions and repository map.
3. Check the live issue in its tracker. Match the target to the application checkout, its default branch and its own instructions. If two repositories could be the target, ask before editing.

Before proposing work, name the customer, the rule that matters, the repository that will change and any decision that still needs an owner.

## Decisions

Copy the [decision template](decisions/template.md) to a numbered file such as `decisions/0001-view-ownership.md`. Enter the owner and date (YYYY-MM-DD). Link each record here using a relative path beginning with `decisions/` and from its product brief using `../decisions/`. Preserve the reasoning when a choice changes. Mark the earlier record superseded and link the two both ways.

## Backlog

Use the [work brief](../templates/work.md) with `create-story`, `create-feature` or `create-epic`. Review the proposed issue and its destination before authorizing that one filing. Keep current ownership, priority and state in the product's tracker. A board can show that same work. Keep the reason for it here.

| State | Evidence needed |
| --- | --- |
| Backlog | Agreed outcome and acceptance cases |
| In progress | Named owner, application worktree and reserved scope |
| Blocked | Prerequisite, owner and evidence that would unblock it |
| Built | Confirmed integration commit in the target repository |
| Validated | Behavior demonstrated in the target environment |
| Accepted | Explicit human sign-off |
| Shipped | Confirmed availability in the intended release |
| Dropped | Owner's decision and reason |

These are working definitions. You can start with ordinary GitHub Issues. Closing an issue and accepting a feature are separate decisions.

## Maintenance

Compare the design and run instructions with the integrated product. Correct stale guidance. Periodically give a fresh session just this index and an issue, then check whether it can find the right product, constraint and test. Keep sensitive evidence in its approved private location.
