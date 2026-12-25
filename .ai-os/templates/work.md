# Prepare one backlog item

Read the product brief. Confirm the problem, decision owner, issue tracker and target application repositories. Check for related work in the tracker before drafting anything. The tracker may be the private AI OS repository while code changes land in a different repository.

## Choose the size of the request

| Need | Skill and issue template | Decision before filing |
| --- | --- | --- |
| A single change someone can verify | `create-story` · [Story](../../.github/ISSUE_TEMPLATE/story.md) | What should a user be able to do? Which application and branch own it? |
| A capability that takes several stories | `create-feature` · [Feature](../../.github/ISSUE_TEMPLATE/feature.md) | How will the pieces work together? What can proceed independently? |
| A customer goal that takes several features | `create-epic` · [Epic](../../.github/ISSUE_TEMPLATE/epic.md) | What remains usable and releasable after each feature? |
| Defect, investigation, technical task or decision | [Development work](../../.github/ISSUE_TEMPLATE/work.md) | What failure, result or decision would conclude the work? |

A first story can stand alone. For larger efforts, group stories under a feature and features under an epic. Use verified parent references. Record a dependency only when it really prevents a start. Leave open design questions in the brain until someone needs an answer to proceed.

## Review the draft

- Show the exact destination, type, title, body and existing parent if applicable. Use an ordinary Markdown issue when a tracker lacks a matching native type.
- Include concrete acceptance cases, exclusions, dependencies, recovery, the relevant decision and the location of private evidence. Check what the issue's audience may see.
- Ask the owner to approve this issue before filing it. One approval covers one issue. A list of proposed children is a draft for later discussion.
- Return the actual URL and confirm its product and target repository. Keep changing state in the tracker. Hand an approved story to `dev-issue` with that URL. The builder still needs plan approval before coding.

For implementation, use the [plan](plan.md), [independent review brief](review.md) and [private change record](record.md).
