# Brief for a fresh reviewer

Send the full issue URL, review size and round, product brief, applicable principles and decisions, approved plan, original test expectations, outstanding finding IDs, application repository, target branch and full base and head SHAs. Omit the builder's reasoning about why the change is correct. Use a fresh isolated copy for untrusted work.

## Prepare the review

The coordinating `dev-story` or `dev-bug` session confirms the registered application's primary checkout (`APP_ROOT`), canonical `ISSUE_URL`, full `BASE_SHA` and `HEAD_SHA`. Check that both commits are present with `git -C "$APP_ROOT" cat-file -e "${SHA}^{commit}"` for each recorded SHA. If one is missing, verify the application remote and fetch the relevant branch or PR ref with `git -C "$APP_ROOT" fetch --no-tags --no-recurse-submodules origin "$VERIFIED_REF"`. Recheck both original IDs. If unavailable or the proposed PR head has changed, stop and reconcile the brief. Never substitute the latest tip.

Use one new absolute path outside existing checkouts for each reviewer or verifier. From AI OS, set `ROLE` to `reviewer` or `verifier` and run

```sh
python3 scripts/review_worktree.py create --repo "$APP_ROOT" --issue "$ISSUE_URL" \
  --role "$ROLE" --path "$REVIEW_DIR" --sha "$HEAD_SHA"
```

Save the returned ID, role, revision and path with the session and review round in the [private record](record.md#review-round) before handing off the directory. The helper records the same ID inside Git's local worktree metadata. If creation is interrupted, inspect the registration before trying again.

## Independent review

The reviewer runs these checks inside the assigned checkout. Stop if any command fails, HEAD differs from the recorded revision or the tree is dirty.

```sh
cd "$REVIEW_DIR" || exit 1
git rev-parse HEAD
git status --porcelain
git diff --stat "$BASE_SHA...$HEAD_SHA"
git diff "$BASE_SHA...$HEAD_SHA"
```

> You did not write this change. Confirm the two revisions and a clean tree. If either is wrong, stop. Read the entire change and the callers. Check the product outcome and cite the written rule or approved exception for each standards finding. Distinguish unresolved product decisions from defects. Try to disprove each acceptance claim. Check the actual product path, tests that can pass without running, changed CI, data loss, compatibility, authorization, rollback and unrelated edits. Show the smallest counterexample for each defect. Use a trusted isolated environment to run checks independently. Do not edit, push, approve or merge. Report evidence and stop.

For customer-facing work, check the [applicable brand](../process/branding.md) in the same trusted brain revision. Verify the intended wording, asset ID, permitted variant and evidence at actual size or in the target medium. Distinguish an advisory gap from a broken written requirement. Report unavailable proofs honestly.

For a separate verifier, request an independent replay of every numbered case with expected and actual values, environment, commands, counts, exit codes and missing coverage. End both passes with `git rev-parse HEAD` and `git status --porcelain`. Unexpected changes invalidate the pass. Direct test caches and output outside the checkout where possible. For Python use `PYTHONDONTWRITEBYTECODE=1`.

Return PASS, BLOCK or INCOMPLETE, the full revisions, scope inspected, test evidence, limits and findings with file, line, impact and disposition. A finding blocks when a user would see the failure, when it risks security or data, or when it breaks a written rule. List the rest without blocking. From the second round, check the fixes and what they changed instead of starting over. Report on each earlier finding. Missing evidence or an open blocker prevents PASS. This report carries no formal GitHub approval. Return redacted findings and confirm when you have released the checkout. The coordinator saves the verdict and evidence outside this worktree.

## Retire a review worktree

After each round, the coordinating session rechecks the exact head and clean status before accepting evidence. Once the worker has released its checkout and the verdict and evidence are safely recorded, remove this temporary copy. Keep the builder's worktree for validation and [manual closeout](../process/closeout.md). A BLOCK verdict still requires a fix. Removing the review copy never clears a finding.

From AI OS, list the local review and verification worktrees associated with the issue in this clone.

```sh
python3 scripts/review_worktree.py list --repo "$APP_ROOT" --issue "$ISSUE_URL"
```

Match each ID, path, role, issue and SHA to the owning session’s handoff. Check the worker has stopped using it and no other session, test or device needs it. If ownership, evidence or release is uncertain, retain it. A read-only readiness check stops here. For a confirmed match, set `REVIEW_ID` to that one ID from the handoff. The flags attest to those checks. The helper cannot verify conversations or saved test results.

```sh
python3 scripts/review_worktree.py remove --repo "$APP_ROOT" --issue "$ISSUE_URL" \
  --id "$REVIEW_ID" --evidence-saved --released
```

The original detached checkout must be clean, including ignored files. A branch, remote-tracking ref or tag must still preserve the commit. An active Git operation, lock or different revision in the worktree’s HEAD history also stops removal. If it refuses, record the reason and leave the checkout in place. Never force removal or clear a directory to make the check pass. Record successful removals in the handoff. [Issue closeout](../process/closeout.md#handoff-and-safe-cleanup) repeats the inventory to catch leftovers.
