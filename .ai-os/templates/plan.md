# Proposed plan · Issue and version

Record the exact issue URL, product, target application repository, base branch and full starting revision. Identify the product owner and builder.

## Proposed change

- Which user action is missing or wrong? Give a small example and expected result.
- Which product decision and engineering rule apply? Where did you find them?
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

Give a fresh reviewer the issue and proposed cases. Record objections, answers and unresolved product choices. Ask the owner to approve this exact version before implementation. Return with a revised plan if scope, risk or interface changes.
