# Release Geekdojo AI OS

This procedure is for the maintainers of `geekdojo/geekdojo-ai-os-template`. Teams using the template should [update their copy](updating.md) with `os-update`. Product decisions and local skill edits leave the installed template version alone.

## Review what the team learned

Before each candidate, ask the maintainers what they tried in their own AI OS since the last release. Review the results privately. Which problems would another team recognize? Keep unproven ideas in the company plugin. For a useful change, describe the problem, evidence, reusable behavior and a regression test with fictional inputs. Ask the owner which proposals to develop upstream.

Implement each approved idea in a clean template checkout. Review it as a new change with tests and upgrade instructions. Check that the public candidate contains no company plugin, opt-in, private registrations, team records, internal links or credentials. Never copy a private plugin or transfer a team’s permissions to new users.

## Test projects together

Run `python3 -B scripts/check_projects.py` with both CLIs. Verify simultaneous teams, shared application origins, a removed worktree, an unrelated folder and recovery after a missing brain. Use a new resolver filename and update the board and skill instructions together whenever shipped routing helpers change. Keep prior helpers available to installations on older releases. Never overwrite another team's active resolver.

## Review the bundled scanner

Compare [the bundled scan](../.github/workflows/secret-scan.yml) with [Geekdojo’s shared scanner](https://github.com/geekdojo/.github/blob/main/.github/workflows/gitleaks.yml) before each candidate. The original source was commit `8a9d6a2711c1658ce79e0bdb8eae83d9b25a43f3`. Record the revision reviewed and any differences. Bring approved fixes into the template through normal review. Keep this comparison out of team CI.

Keep [the caller](../.github/workflows/gitleaks.yml) local and preserve both job IDs for `gitleaks / scan`. When changing Gitleaks, review the version and Linux archive checksum together. Test detection and redaction with fictional data in a disposable repository, including a finding removed from the latest tree. Check the warnings for edits to either workflow and `.gitleaksignore`. Describe changes in the release notes and agent guide so teams can review them through `os-update`.

## Number a candidate

[VERSION](../VERSION) records a [DateVer](https://date-ver.com/) in `YYYY.MM.DD.N` form. Use the UTC publication date and a positive sequence starting at 1. After `2026.12.26.1`, another release that day is `2026.12.26.2`. The next day starts at `2026.12.27.1`. The bare DateVer is the Git tag and update identifier. Both plugin manifests encode the same release as three integers, `YYYYMMDD.N.0`, so the first example installs as `20261226.1.0`.

Before preparing a new candidate, confirm that the previous release is complete. If the current candidate is already for the intended day and has yet to ship, finish that candidate. Otherwise, in the upstream working copy, run this once for the planned release day.

```sh
python3 scripts/datever.py stage YYYY-MM-DD
```

Omit the date to use today in UTC. The command prepares files locally. It updates VERSION and both manifests, and creates two files in a fresh `releases/<DateVer>/` directory. It leaves existing release directories intact and stops if that destination already exists. It makes no Git changes to the index, tags or remotes.

1. Complete `release-notes.md`. Describe user-visible changes, any changed defaults, migration requirements and owner choices. Keep the generated link to the agent guide at the exact tag.
2. Complete `upgrade-guide-for-agents.md`. Under **Upgrade**, list the supported starting points, preservation rules, ordered changes and owner decisions. Under **Verify**, provide commands, expected outcomes and stop conditions. Under **Rollback**, describe how to recover the previous team state. Account for teams skipping versions. Do not include private records.
3. Run the checks below. Review the diff and test the upgrade on disposable copies with customized principles, policies and workflows. Include a team upgrading from the original hidden brain and another already using visible sections. Check for lost records, changed permissions, broken links and path collisions. Run the [plugin checks](setup.md#check-a-plugin-change) with the candidate, then verify both installations below. Send the candidate through normal review and CI.

```sh
python3 scripts/datever.py check
python3 scripts/verify.py
python3 -B scripts/check_hosts.py
```

If the UTC date changes before publication, stage the new date, carry forward the reviewed instructions with updated versions and links, and review the new revision. Preserve published release directories. If a candidate never shipped, leave its draft out of the migration sequence and carry any required migrations into the new guide. A candidate in the repository is only available to the update checker after the owner publishes a stable GitHub Release.

## Test both assistants

Every official template push and pull request runs the Python checks, builds the local brain with DocFX, validates both Claude Code components and runs the offline board tests. Run `python3 -B scripts/view.py --build-only` to check the same temporary site locally. A missing link fails the build. No server starts and no pages are published. The [plugin check action](../.github/actions/plugin-checks/action.yml) uses the CLI versions in its lockfile. On release it also installs the candidate in temporary Claude Code and Codex profiles. `scripts/check_hosts.py` checks the registered checkout, enabled version and installed skill files against this revision. Claude Code also reports the skill names. These tests use no model account and leave personal plugin registrations alone.

Before publishing, confirm that people can use the plugin. Use clean, signed-in test profiles for both assistants, separate from a working team.

1. Check out the exact reviewed commit, confirm the SHA and [install from that checkout](setup.md#install-geekdojo-ai-os) in each profile. Start a fresh session in the checkout. Confirm the installed version matches both manifests and all [core skills](../plugins/geekdojo-ai-os/skills/) are available.
2. In Claude Code invoke `/geekdojo-ai-os:os-view`. In Codex invoke `$geekdojo-ai-os:os-view`. Ask each to show the brain index in Markdown. Verify the assistant invokes the installed skill and links to this checkout’s `index.md`. A previous installation or simply reading the file in chat does not count.
3. Record the SHA, CLI versions and both results with the release review. Stop on a missing skill, stale version or incorrect path. Repeat both checks if the SHA changes. Keep credentials and customer records out of the evidence.

## Publish with owner approval

The [release workflow](../.github/workflows/release.yml) runs only by manual dispatch on the official repository's `main`. Ordinary pushes and team copies cannot publish a release through this workflow. GitHub grants dispatch access to users with repository write access. The owner confirmation is an explicit attestation. For enforced reviewer approval, configure the [release environment](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) with the release owner as required reviewer, restrict deployments to `main` and disable administrator bypass.

1. The release owner reviews the final notes and guide at the exact 40-character SHA on `main`. Check the successful push runs of **AI OS** and **gitleaks** at that SHA.
2. In **Actions → Release Geekdojo AI OS → Run workflow**, select `main`, enter the exact VERSION and reviewed SHA, confirm the two fresh-session checks for that SHA, then confirm publication. Approve any configured release environment checkpoint.
3. Verification uses read-only access. The publication job rechecks the release day, CI and remote branch after the environment gate. It creates a new tag at the approved revision, publishes the notes with the guide attached and checks the resulting tag and release. Confirm the public release URL and its guide before announcing it.

If a step fails, inspect the branch, tag and any draft or published release before retrying. An existing tag stops creation. Never move or replace it. Have the owner resolve a partial publication at that precise revision or prepare a newer release. For a shipped defect, publish a correction under a new DateVer.
