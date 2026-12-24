# Project context

Replace the prompts below during setup. Link to canonical project documents wherever possible. Keep this index short enough to read at the start of a new session.

| Question | Record here |
| --- | --- |
| What should a user be able to do? | Product boundary, intended users and key user journeys |
| Where does a request go? | Entry points, package ownership, data flow, external contracts |
| Which constraints matter? | Standards, trust boundaries, sensitive data, compatibility and approved exceptions |
| How is the result proved? | Runtime setup, required test commands, expected job names and providers, integration environment and rollback |
| Where is work tracked? | Board or tracker, default branch, evidence location, decision owner and release owner |

## Decisions

Create a dated, numbered page from the [decision template](decisions/template.md) when a choice changes behavior, compatibility, cost or risk. Link it here and from the relevant issue. Preserve old reasoning. Mark a reversed decision superseded and link both ways. For example, a purchase on December 31 can post on January 2. Choosing the purchase date for monthly exports belongs here with its rationale and boundary tests.

## Backlog

Use [one work brief](../templates/work.md) per tracked item. Keep state in exactly one tracker. GitHub Issues and an optional board work, as does a private local queue. Order by priority and record only genuine dependencies. Use epic → feature → issue. A spike ends with evidence for a decision. An open design question needs a ticket only when it blocks real work.

| State | Minimum evidence |
| --- | --- |
| Backlog | Agreed outcome and criteria |
| In progress | Named owner, worktree and reserved scope |
| Blocked | Specific prerequisite or decision, owner and release condition |
| Built | Confirmed integration commit |
| Validated | Recorded proof of the intended behavior in the target environment |
| Accepted | Explicit human sign-off |
| Shipped | Verified availability in the intended release |
| Dropped | Human decision and reason |

Closing an issue is separate from this progression. Use plain references such as `Refs OWNER/REPO#42`. Check the repository's auto-close settings on every new copy. Human owners close deliberately.

## Maintenance

For each change, compare the design and run instructions with the merged behavior. Correct drift and link the evidence. Periodically ask a fresh session to plan a task with the docs alone. Turn repeated missing facts into short, verified guidance. Keep raw or sensitive evidence in an approved private location. Check links and run verification on edits.
