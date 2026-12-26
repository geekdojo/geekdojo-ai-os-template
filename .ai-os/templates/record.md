# Private change record

Keep a private copy outside every reviewed application worktree so updating evidence cannot change the commit. Redact sensitive data. Link only to evidence the intended audience may access.

## Scope and approval

- Full tracker URL, parent if applicable, program, product, decision owner, manager and builder
- Brain revision, product brief, rule IDs, exceptions and decision references used for the plan
- Target application repository, base branch, full start revision and reserved worktree for each change
- [Plan](plan.md) version, rationale, paths, exclusions, recovery and [review size](../rules.md#choose-how-much-review-a-change-needs)
- Independent plan objections and dispositions
- Human plan approval reference, time and approved version

## Cases and evidence

| ID and user behavior | Environment and command | Expected | Observed before and after | Result and evidence |
| --- | --- | --- | --- | --- |
| T1 regression | | | | |
| T2 control | | | | |
| T3 user path | | | | |

Use PASS, FAIL or NOT RUN with reason for every case. Record the test count and any skips. Include full revision, time, exit status and a short redacted output. A missing or skipped required case blocks handoff.

## Review round

- For each application PR, record the repository, target branch tip, full reviewed head, reviewer and separate verifier if used
- Clean checkout proof before and after, diff range, fresh session verdict and independent rerun
- Expected job list and providers, actual run URLs, logs, revision, review comments and status
- One high-risk claim the manager reproduced and the result

| Finding ID | Evidence and impact | Blocking? | Owner and resolution | Rechecked on |
| --- | --- | --- | --- | --- |

Retain earlier rounds as history. A revision with fixes starts another round. Stop after three. Carry unresolved findings forward.

## Handoff

- Human decisions still required, known limits and next action
- After integration, record merge SHA, combined validation and remaining release conditions in the tracker

Short child report to copy back to the manager

```text
Issue URL / parent / target application / reserved paths and resources
Event / branch / PR / base SHA / head SHA / integration SHA if known
Evidence / unresolved findings / review status
Decision needed / recommendation / who is blocked / next safe action
```
