# Brief for a fresh reviewer

Send the issue, approved plan, constraints, original test expectations, outstanding finding IDs, target branch and full base and head SHAs. Omit the builder's reasoning about why the change is correct. Replace the shell variables below with the recorded revisions and a new directory outside the working tree.

```sh
git worktree add --detach "$REVIEW_DIR" "$HEAD_SHA"
cd "$REVIEW_DIR"
git rev-parse HEAD
git status --porcelain
git diff --stat "$BASE_SHA...$HEAD_SHA"
git diff "$BASE_SHA...$HEAD_SHA"
```

> You did not write this change. Confirm the two revisions and a clean tree. If either is wrong, stop. Read the entire change and the callers. Try to disprove each acceptance claim. Check the actual product path, tests that can pass without running, changed CI, data loss, compatibility, authorization, rollback and unrelated edits. Show the smallest counterexample for each defect. Use a trusted isolated environment to run checks independently. Do not edit, push, approve or merge. Report evidence and stop.

For a separate verifier, request an independent replay of every numbered case with expected and actual values, environment, commands, counts, exit codes and missing coverage. End both passes with `git rev-parse HEAD` and `git status --porcelain`. Unexpected changes invalidate the pass. Use a fresh isolated copy for untrusted work.

Return PASS, BLOCK or INCOMPLETE, the full revisions, scope inspected, test evidence, limits and findings with file, line, impact and disposition. Report on each earlier finding. Missing evidence or an open blocker prevents PASS. This report carries no formal GitHub approval.
