# Prepare one backlog item

Read the product brief. Confirm the problem, decision owner, issue tracker and target application repositories. Check for related work in the tracker before drafting anything. The product’s GitHub Project tracks work across repositories. A story may live in the AI OS repository while code changes land elsewhere.

## Choose the size of the request

| Need | Skill and issue template | Decision before filing |
| --- | --- | --- |
| A new behavior someone can verify | `dev-story-create` · [Story](../.github/ISSUE_TEMPLATE/story.md) | What should a user be able to do? Which application and branch own it? |
| A failure outside existing work | `dev-bug-create` · [Development work](../.github/ISSUE_TEMPLATE/work.md) | What failed, on which version, and what should have happened? |
| A capability that takes several stories | `dev-feature-create` · [Feature](../.github/ISSUE_TEMPLATE/feature.md) | How will the pieces work together? What can proceed independently? |
| A customer goal that takes several features | `dev-epic-create` · [Epic](../.github/ISSUE_TEMPLATE/epic.md) | What remains usable and releasable after each feature? |
| Investigation, technical task or decision | [Development work](../.github/ISSUE_TEMPLATE/work.md) | What failure, result or decision would conclude the work? |

A story or bug can stand alone. For a [failure during validation](../process/rules.md#when-a-check-fails), check the current scope before opening a new issue. For larger efforts, group stories and related bugs under a feature and features under an epic. Use verified parent references. For every real prerequisite, show which issue waits for which, the evidence needed to release it and the [native GitHub link](../process/dependencies.md) to verify. Keep temporarily shared files, contracts and test devices in the scheduling plan. Leave open design questions in the brain until someone needs an answer to proceed.

## Review the draft

- Show the exact destination, type, title, body and existing parent if applicable. Use an ordinary Markdown issue when a tracker lacks a matching native type.
- For customer-facing changes, describe the result to check against the brand. Keep restricted guidance and asset references with the private evidence.
- Include concrete acceptance cases, exclusions, dependencies, recovery, the relevant decision and the location of private evidence. Check what the issue's audience may see.
- Ask the owner to approve this issue before filing it. One approval covers one issue. A list of proposed children is a draft for later discussion.
- Return the actual URL and confirm its product and target repository. Keep changing state in the tracker. Give that URL to `dev-story` for a story or `dev-bug` for a defect. Identify the approved scope and [autonomy settings](../process/autonomy.md) before any implementation.

For implementation, use the [plan](plan.md), [independent review brief](review.md) and [private change record](record.md).
