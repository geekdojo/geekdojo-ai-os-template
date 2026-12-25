# Check a reviewed pull request

Run this from a trusted copy of the helper, outside the PR worktree. It uses the GitHub CLI locally with read access on github.com to pull requests, contents, checks, commit statuses and Actions. The workflow itself needs no token for this helper. Never run untrusted PR code with your personal credentials.

Record the target branch and its **tip** and the full PR **head** before review. For example, inspect both sources and resolve any discrepancy.

```sh
GH_HOST=github.com gh pr view 7 --repo OWNER/REPO --json baseRefName,baseRefOid,headRefOid,state
gh api --hostname github.com repos/OWNER/REPO/git/ref/heads/main --jq .object.sha
```

After an independent review, substitute the two recorded 40-character IDs below. Keep the reviewed values fixed even if GitHub now shows different ones.

```sh
python3 .ai-os/checks.py --repo OWNER/REPO --pr 7 --base-ref main \
  --base REVIEWED_BASE_SHA --head REVIEWED_HEAD_SHA \
  --expect 'AI OS verification'
```

Use the AI OS job names only for the AI OS repository. For an application, use its own approved job names instead. For example, the Dispatch walkthrough uses `--expect 'Dispatch CLI tests'` on the application pull request. For a new app, agree on the jobs and commands before implementation. Leave handoff pending until the required jobs run.

For this template, add `--expect 'gitleaks / scan'` to the command above. Repeat `--expect` for each additional uniquely named Actions PR job. Include `--expect-status NAME` for each required legacy commit status. Take the complete expected list from trusted project policy before looking at results. Missing jobs cannot identify themselves. Check other required providers separately in GitHub.

- The helper requires an open PR, unchanged head and target, a matching live target branch, and a current test merge with those parents. It checks the PR and branch again before returning.
- The expected jobs must come from completed, successful GitHub Actions `pull_request` runs associated with this PR and revision. A same-name commit status or manual run cannot fill in. Some fork runs lack a PR association. Ambiguous or unavailable evidence puts the handoff on hold.
- It checks GitHub's [latest check runs](https://docs.github.com/en/rest/checks/runs#list-check-runs-for-a-git-reference) and [combined commit statuses](https://docs.github.com/en/rest/commits/statuses#get-the-combined-status-for-a-specific-reference) at the head. Only success counts. A checks-only project can have zero legacy statuses. GitHub may also report [results on a temporary merge commit](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks). Any reported there must pass too. Those results cannot replace the head checks.
- A nonzero exit means hold. Resolve skipped, stale, partial, failing or unreported checks. If either revision changes, repeat review and verification. Do not substitute newer SHAs into an earlier verdict.

A green result is a point-in-time CI observation. Inspect each run link, the expected workflow path (here `.github/workflows/ai-os.yml`), checkout revision, actual commands and logs. Confirm source trust, branch protections, pending checks, other providers, review findings and required decisions in GitHub. The helper cannot prove that tests are meaningful, detect a weakened workflow or grant GitHub approval. Keep the evidence with the review and recheck immediately before any human merge.
