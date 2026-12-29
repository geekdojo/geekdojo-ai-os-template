# Proposed plan · Issue and version

## For the owner

Write the opening in the [owner’s preferred detail](../process/autonomy.md#brief-the-owner). Use plain language. Include the plan version when asking for approval.

- What can the customer do after this change? Which part of the request stays out, and why?
- What could go wrong? Name the check that would catch it. Flag material risks, uncertainty and any decision that prevents work.
- What do you recommend and why? Ask only for the decision due now. For already covered work, cite the approval and explain when you would come back.

State the effective human stops and exceptions. Offer the full plan and evidence. Keep the opening and the technical detail together as one version. After a challenge or a scope change, reconcile both before presenting the plan.

## Technical record

Record the exact issue URL, product, target application repository, base branch and full starting revision. Identify the product owner and builder. Include the [autonomy setting](../process/autonomy.md), applicable exceptions, any covering feature or epic approval and the actions that still need a human. Include expected branch refreshes and the repository’s CI and integration procedure.

## Proposed change

- Which user action is missing or wrong? Give a small example and expected result.
- For a bug, which affected build and steps reproduce it? Which regression check will catch it next time? Flag any part you could not confirm.
- Which engineering rules apply? Cite any relevant product or program decisions. If none apply, say so.
- For customer-facing work, which [brand guidance](../process/branding.md) and approved assets apply? How will you verify the words or visuals in the intended medium?
- Trace the user entry point to the affected code. List paths, shared contracts, work held by others and exclusions.
- Explain any change to existing data, permissions or compatibility. Identify the recovery step and what must keep working.

## Cases to run

| ID | User action and input | Expected before | Expected after | Environment and test command |
| --- | --- | --- | --- | --- |
| T1 | Failing or missing behavior | | | |
| T2 | Existing behavior to protect | | | |
| T3 | Mistake the first two tests might miss | | | |

Include at least one check through the actual user entry point. Identify any required environment you cannot exercise yet.

## Review and approval

Choose the [review size](../process/rules.md#choose-how-much-review-a-change-needs), small, standard or high risk, and give the reason. For the last two, give a fresh helper the issue and proposed cases once. Fix what blocks. Record objections, answers and unresolved product choices. Obtain approval for this exact plan or cite the approved Direct parent plan and the precise scope it covers. Return with a revised plan if scope, risk or interface changes.
