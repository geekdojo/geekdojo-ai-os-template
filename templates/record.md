# Private change record

Keep a private copy outside every reviewed application worktree so updating evidence cannot change the commit. Redact sensitive data. Link only to evidence the intended audience may access.

## Scope and approval

- Full tracker URL, parent if applicable, program, product, decision owner, manager and builder
- For branded work, system version, profile, rule and asset IDs, intended use, variant, accessible name and actual-size proof where relevant. Include source or render hashes when available, approval status, usage rights and any unverified medium
- Brain revision, product brief, rule IDs, exceptions and decision references used for the plan
- Target application repository, base branch, full start revision and reserved worktree for each change
- [Plan](plan.md) version with the opening shown to the owner, rationale, paths, exclusions, recovery and [review size](../process/rules.md#choose-how-much-review-a-change-needs)
- Independent plan objections and dispositions
- Autonomy level, policy source, active exceptions and outstanding human checkpoints
- Human plan approval reference, time and approved version, including parent scope when applicable

## Cases and evidence

| ID and user behavior | Environment and command | Expected | Observed before and after | Result and evidence |
| --- | --- | --- | --- | --- |
| T1 regression | | | | |
| T2 control | | | | |
| T3 user path | | | | |

Use PASS, FAIL or NOT RUN with reason for every case. Record the test count and any skips. Include full revision, time, exit status and a short redacted output. A missing or skipped required case blocks handoff.

## Review round

- For each application PR, record the repository, target branch tip, full reviewed head, reviewer and separate verifier if used
- For each reviewer and verifier, record the session, application clone, local worktree ID, path, role and exact SHA before dispatch. Record release by the worker, saved evidence and removal or reason retained after each round. Keep machine-specific paths private.
- Clean checkout proof before and after, diff range, fresh session verdict and independent rerun
- Application CI policy, actual run URLs, logs, revisions and status
- For [PR feedback](../process/checks.md#review-pr-feedback), keep the repository and PR, comment ID, edit time or content fingerprint, thread state, relevant code or test, reviewed revision, conclusion and blocker status in `findings.md`. Link to the finding here.
- For carried review, original verdict, previous and current commit pairs, clean refresh proof, identical diff and new CI results
- PR state, when it was verified and the story link. Add the issue-side link only after confirmed readiness. For a direct integration record the commit.
- One high-risk claim the manager reproduced and the result

| Finding ID | Evidence and impact | Blocking? | Owner and resolution | Rechecked on |
| --- | --- | --- | --- | --- |

Retain earlier rounds as history. A revision with fixes starts another round. Stop after three. Carry unresolved findings forward.

## Handoff

Use the [team’s private evidence location](../process/records.md). Include the active session or manager, complete tracker references, worktrees created for this scope and any reservations still in use. At a [manual closeout](../process/closeout.md) record which integrated revision and child outcomes were covered, which earlier results no longer apply, the next action and who can safely retire each remaining resource.

- Human decisions still required, known limits and next action
- After integration, record merge SHA, combined validation and remaining release conditions in the tracker

Private child report for the managing agent. Apply the [user update rule](../process/rules.md#keep-drafts-out-of-user-updates) before sharing any part with a person.

```text
Issue URL / parent / target application / reserved paths and resources
Event / branch / PR / base SHA / head SHA / integration SHA if known
Evidence / unresolved findings / review status
Decision needed / recommendation / who is blocked / next safe action
```
