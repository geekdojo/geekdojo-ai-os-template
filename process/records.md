# Keep the development handoff private

A plan can change several times in a day. Keep the current plan, findings and evidence together outside the brain and application worktrees. The brain holds durable principles and decisions. GitHub issues track scope and status. Restrict evidence to authorized people, redact excerpts and leave out credentials, personal data and raw logs. Never copy private details into a public issue or PR.

## Find the right issue

Read **Private evidence** in the [product brief](../products/_template.md). If the team already has an approved private location, follow its conventions there and omit **Development records**. Otherwise the owner can designate a separate private GitHub repository with a line like `- **Development records** — example/dev-records`. Use a standalone clone outside other checkouts. Keep the records repository out of the lists of issue and application repositories.

From the trusted AI OS checkout, locate the handoff for an issue. Supply a full application commit to find its review or test results.

```sh
python3 scripts/records.py '#12' --product dispatch --records ../dev-records
python3 scripts/records.py 'example/tracker#12' --product dispatch --records ../dev-records \
  --target example/web --sha "$FULL_COMMIT_SHA"
```

The reader resolves the issue against the product, checks the clone's fetch and push URLs and asks GitHub to confirm the exact private origin. It lists local files without printing evidence, fetching changes, writing or publishing. Check that the clone is current with the manager before relying on it. If the location is unknown, the handoff belongs to a different issue, or access fails, resolve that with the owner before recording or claiming a result.

Keep draft PR references private to the working agents. Before presenting a handoff, apply the [user update rule](rules.md#keep-drafts-out-of-user-updates). If any PR is a draft or its status is unknown, summarize the affected story and decision without linking or quoting material that reveals that PR.

## Maintain one handoff per issue

Use the lowercase GitHub issue owner, repository and number, for example `example/tracker/12/`. Keep this location even when the story changes several applications. The manager coordinates edits. Use the [private change record](../templates/record.md) as a checklist.

| File within the issue folder | What to keep |
| --- | --- |
| `README.md` | Begin with `- **Issue** — https://github.com/example/tracker/issues/12` using the exact URL from the reader. Update the outcome, parent, child references, active sessions, targets, branches, PRs, approvals, blockers, validation still owed and next action. |
| `plan.md` and `test-cases.md` | Current complete plan, approval reference and numbered cases. Preserve prior versions in private history. |
| `findings.md` | Stable finding IDs, owners, fixes and rechecks. Keep [PR feedback assessments](checks.md#review-pr-feedback) here so the next session can reuse them. Carry open items across rounds. |
| `reviews/owner/app/code-SHA.md` | Review verdict, reviewer, base and reviewed head, diff and remaining findings for that application. |
| `verification/owner/app/SHA.md` | Tested revision, environment, inputs, cases, expected and observed behavior, CI links, time, results and skips. Include dependent revisions for a combined test. |

Replace `owner/app` with the registered source and `SHA` with its full lowercase commit. Look up the reviewed head and the tested integration separately if they differ. Link a shared feature or epic test from each covered story. Keep the actual results in one place.

Keep a worktree inventory with the handoff. Include the builder branch and each [review or verification copy](../templates/review.md#prepare-the-review), its owner, round, ID, revision and whether the worker released it. Keep local paths on the owning machine. Record what was removed or retained and why. Compare the inventory with Git again at closeout.

A file's presence never proves a pass. Read its verdict and compare it with the current scope, revisions and environment. Retain earlier results as history and mark affected claims stale after a regression or changed inputs. Follow the [review rules](rules.md) for a base refresh. Update the handoff when work resumes. Offer [closeout](closeout.md) when ready and wait for the owner to request it.
