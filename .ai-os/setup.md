# Set up one project

Use Python 3.10 or newer and Git. The starter needs no Python packages, account, model API key, plugin or global installation. The optional [PR checker](checks.md) uses an authenticated GitHub CLI. Review files and commands before trusting any checkout. Use a disposable working copy with no production access.

## Start a new repository

Make a private copy using GitHub's template action, or copy the starter files into an empty working tree. Include the dot directories. Review organization-wide automations before the first push. Check the new repository's own settings. Disable **Auto-close issues with merged linked pull requests** in Settings → General, leave auto-merge off and confirm no publication triggers are attached. Settings and protections must be checked for each copy.

A full template copy includes the AGPL-3.0 license and two read-only workflows. The project job is `AI OS verification`. The `gitleaks / scan` job calls a pinned [public workflow](https://github.com/geekdojo/.github/blob/8a9d6a2711c1658ce79e0bdb8eae83d9b25a43f3/.github/workflows/gitleaks.yml) to scan Git history on pull requests and pushes to main. Check your Actions policy and verify both jobs on a pull request before requiring them. Adapt the push branch if needed.

Open the root and run `python3 .ai-os/verify.py`. The starter checks only the bundle. It cannot verify application work. Run `$os-setup` in Codex or `/os-setup` in Claude Code. Start with a preview. If the picker has not refreshed, reopen the project or ask the agent to read `.agents/skills/os-setup/SKILL.md` directly.

## Add to an existing repository

Use a **pristine starter** in a separate directory. Never use an adopted project as a distribution source. Review the installer and its fixed file list. In a clean project branch with no concurrent writers, substitute the actual path below.

```sh
python3 /path/to/starter/.ai-os/install.py .
# Review every proposed addition first.
python3 /path/to/starter/.ai-os/install.py . --apply
git status --short --untracked-files=all
```

Add `--with-ci` to **both** commands to include the project verification workflow. The existing-project installer leaves secret scanning to the project and copies the starter's AGPL-3.0 license to `.ai-os/LICENSE`. It never replaces a root license. The installer skips README, issue templates, ignore files and all unrelated files. It keeps existing root instructions and project configuration, and stops before writing on other file conflicts or unsafe links. It never stages or commits. A filesystem error during creation may leave some new files. Inspect them before retrying. Review ignored files too, especially if your project ignores dot directories.

For retained AGENTS.md, propose a pointer to `.ai-os/rules.md` and `.ai-os/knowledge/index.md`. For retained CLAUDE.md, check that it imports AGENTS.md with `@AGENTS.md` or supplies equivalent guidance. Reconcile conflicts with the owner. Then invoke os-setup. The installer creates an empty **project** command list that deliberately fails until configured.

## Connect the real checks

1. Record the project map, owner, evidence home, expected check names and deployment boundaries in [project context](knowledge/index.md). Keep the tracker authoritative for current work. Never insert credentials into JSON or test commands.
2. Set `.ai-os/project.json` to the project profile and list actual commands in order. For example, use this only if the named test module exists in your project.

```json
{
  "profile": "project",
  "commands": [
    ["python3", "-m", "unittest", "-v", "tests.test_export"]
  ]
}
```

3. Run `python3 .ai-os/verify.py --project`. Each argument is literal, with no shell expansion. The working directory is the repository root. A failed command, missing executable or ten-minute command timeout fails verification. Use a reviewed project script for complex builds or test-count checks. Inspect the logs for zero tests or skips. A successful process alone cannot prove a test ran.
4. In the approved workflow, install any required runtimes and dependencies, update the push branch if needed, and use **`python3 .ai-os/verify.py --project`** so returning to starter mode fails CI. The included workflow checks the actual PR head with read-only contents permission and no persisted checkout credentials. It also runs on pushes to main and manual dispatch. Test integration with the current base separately. For another CI provider, run the same strict command and verify provider evidence directly.
5. In a disposable non-deploying branch, inject a known regression and verify that the intended check fails for that reason. Restore the fix, record the new revision and inspect the passing run. Check that the human reviewer knows the expected jobs, source workflows and branch rules. Only the owner can authorize changes to repository settings or protections. A template check cannot enforce hosted policy.

## Maintain the bundle

The [Codex skills](https://developers.openai.com/codex/skills/) live under `.agents/skills/`. The [Claude Code skills](https://code.claude.com/docs/en/skills) use matching files under `.claude/skills/` so clones work without symlinks. Edit both copies of the affected skill together. The bundle check rejects differences. Compare later starter changes on a branch and bring over only reviewed changes. The installer never overwrites a customized file.
