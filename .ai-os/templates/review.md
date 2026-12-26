# Brief for a fresh reviewer

Send the full issue URL, review size and round, product brief, applicable principles and decisions, approved plan, original test expectations, outstanding finding IDs, application repository, target branch and full base and head SHAs. Omit the builder's reasoning about why the change is correct. Run these commands from the confirmed application checkout. Set the variables to the recorded revisions and a new directory outside the working tree.

```sh
git worktree add --detach "$REVIEW_DIR" "$HEAD_SHA"
cd "$REVIEW_DIR"
git rev-parse HEAD
git status --porcelain
git diff --stat "$BASE_SHA...$HEAD_SHA"
git diff "$BASE_SHA...$HEAD_SHA"
```

> You did not write this change. Confirm the two revisions and a clean tree. If either is wrong, stop. Read the entire change and the callers. Check the product outcome and cite the written rule or approved exception for each standards finding. Distinguish unresolved product decisions from defects. Try to disprove each acceptance claim. Check the actual product path, tests that can pass without running, changed CI, data loss, compatibility, authorization, rollback and unrelated edits. Show the smallest counterexample for each defect. Use a trusted isolated environment to run checks independently. Do not edit, push, approve or merge. Report evidence and stop.

For a separate verifier, request an independent replay of every numbered case with expected and actual values, environment, commands, counts, exit codes and missing coverage. End both passes with `git rev-parse HEAD` and `git status --porcelain`. Unexpected changes invalidate the pass. Use a fresh isolated copy for untrusted work.

Return PASS, BLOCK or INCOMPLETE, the full revisions, scope inspected, test evidence, limits and findings with file, line, impact and disposition. A finding blocks when a user would see the failure, when it risks security or data, or when it breaks a written rule. List the rest without blocking. From the second round, check the fixes and what they changed instead of starting over. Report on each earlier finding. Missing evidence or an open blocker prevents PASS. This report carries no formal GitHub approval. Return redacted findings to the private change record.
