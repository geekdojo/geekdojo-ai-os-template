# Optional CI checks

These examples stay inactive until you copy a workflow into `.github/workflows/`. Keep the scripts in `.ai-os/recipes/`. For an existing project, copy this folder from the trusted starter separately. The standard installer skips it.

## Check the decision index

From the repository root, run `python3 -IB .ai-os/recipes/decisions.py`. In a disposable copy, add a decision under `.ai-os/knowledge/decisions/`. The check should fail until you link the new file from the index with a link such as `[Decision](decisions/0001-title.md)`.

The checker compares literal inline link text with files immediately under `.ai-os/knowledge/decisions/` and requires the Decisions, Backlog and Maintenance headings. Use simple filenames with the lowercase `.md` extension. Subfolders and other extensions are outside this check. The checker treats matching text inside code, comments and image references as links, so keep those examples out of the index. It cannot check anchors or tell whether the text still matches the code.

## Prove a regression test can fail

Run `python3 -IB .ai-os/recipes/regression.py`. The broken export must split the merchant and fail for that reason. The corrected export must pass, and the checker parses all four records independently. A crash, a skipped test or a passing message with changed data fails the job.

For your application, replace the exercise with a fixed, reviewed fixture, one controlled fault, its exact failure and a successful control. Keep both paths isolated from production. The CSV example verifies the exercise alone.

## Enable one check

Review the script and workflow first. Copy only the matching `.yml.example` file to a new `.github/workflows/` path, dropping `.example`. Use a new branch and an unused destination. For the decision index, run the following from the root.

```sh
mkdir -p .github/workflows
cp -n .ai-os/recipes/decisions.yml.example .github/workflows/decisions.yml
```

For the export exercise, use this command instead.

```sh
mkdir -p .github/workflows
cp -n .ai-os/recipes/regression.yml.example .github/workflows/regression.yml
```

The job names are `Decision index` and `Export regression proof`. Confirm the named job runs against the PR head in a disposable repository. Exercise the failing case and the correction before adding the job to the expected checks. Both examples use read-only checkout on hosted runners, consume Actions minutes when enabled and leave merge decisions to people.
