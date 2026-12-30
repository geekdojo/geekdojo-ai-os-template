# Update Geekdojo AI OS

Ask your assistant to **check for Geekdojo AI OS updates**. The [os-update skill](../plugins/geekdojo-ai-os/skills/os-update/SKILL.md) explains the release and protects your team's existing work. No autonomy level grants permission to install an upgrade. Ordinary pulls bring in your teammates’ changes. An upgrade brings a published Geekdojo release into your team copy.

Each team can run a different version. Confirm the team, GitHub account and primary checkout before checking or changing an installation. For a session in an application, [resolve the project](installations.md#connect) first. If the team is unclear, ask before opening a brain. Never upgrade every team on this computer as a group.

## Weekly check

Your team’s copy checks for a stable Geekdojo AI OS release every Monday using the **AI OS release notices** workflow in GitHub Actions. It works even if nobody opens an assistant. With the owner's approved administrator list, the workflow files a single maintenance issue in the team AI OS repository and assigns it to those people. The issue links to the release notes and agent guide and includes an `os-update` prompt. It never installs anything or adds the issue to a product board. Exclude these notices from any automatic Project imports you manage.

Record the decision in the issue. Closing it keeps the same release from being proposed again. A later release gets its own issue. If a release has the same version number as your copy but its source is missing from team history, review the starting revision with the owner. If there is no stable release, the workflow files nothing.

For an immediate read-only check, ask `os-update` or run `python3 scripts/updates.py check` from your trusted team root. The release lookup sends no team files or installed version. Only the owner can authorize preparation or installation. Administrators receive notices and help maintain the brain. This designation grants no GitHub permissions or additional authority.

## Manage administrators

During `os-setup`, your assistant proposes the authenticated GitHub user and asks who else should receive notices. Confirm that this is the intended account. The team needs Issues and GitHub Actions enabled in its private or internal AI OS repository. The workflow needs read access to contents and write access to issues. The two marketplace catalogs must already identify the team. See [project connections](installations.md#connect).

To change the list later, ask your assistant in your team’s AI OS folder. For example, “Add Sam as an administrator for release notices.” Use Sam’s actual GitHub login. For manual changes, preview the relevant command.

```sh
python3 scripts/administrators.py configure
python3 scripts/administrators.py configure --add LOGIN
python3 scripts/administrators.py configure --remove LOGIN
```

The first preview proposes the signed-in login for a new installation and preserves an existing list. Combine or repeat `--add` and `--remove` to keep one to ten eligible individuals. Check the repository and proposed recipients. With explicit owner approval, repeat that command with `--apply`, review `.ai-os/administrators.json` and commit that file through your team's normal process. The new list applies to future issues. A team without this file receives no automatic notices. Older teams can configure it after upgrading without repeating setup.

On the default branch check **Actions → AI OS release notices**. A failed check leaves availability unknown. Verify the issue settings, workflow permissions and assignee access. Inspect existing maintenance issues for an incomplete assignment before retrying. Running the workflow manually against the default branch can create a real issue.

## Refresh your assistant

After the owner integrates an update, pull the team's approved changes. In a development session the assistant checks only the plugins this team enabled on this computer. To check manually from the connected team root, run `python3 scripts/installations.py check-local claude` or substitute `codex`. Compare the installed version with the team’s plugin manifests. For a release such as `2027.01.0`, the manifests and assistants use `2027.1.0`. A match produces no message. This local comparison requires no GitHub release lookup.

If versions differ, preview `python3 scripts/installations.py connect claude` or substitute `codex`. Confirm the same team, plugin choices and paths. Apply the reviewed refresh with `--apply` only after approval. Repeat for the other assistant if you use both. Start a fresh session and verify one familiar product, its board and a known decision. When sessions cannot start due to a version difference, perform these checks from the trusted team root first. For an uncertain source or conflicting team, resolve the [connection](installations.md#connect) before making changes.

## First upgrade for an older team

Use this procedure if your team copied the template before the first stable release, your brain still lives in `.ai-os/knowledge/` or your team has no update skill. This includes the unpublished `2026.12.26.1` snapshot. Its updater expects four numbers and cannot read a CalVer tag. Keep the team’s original VERSION intact so the reviewed updater can verify its source. You can ask an assistant to follow the [template README](https://github.com/geekdojo/geekdojo-ai-os-template#update-a-team-copy). **Do not run os-setup again.**

1. Read the [latest stable release](https://github.com/geekdojo/geekdojo-ai-os-template/releases/latest) from the official repository. If there is none, stop. Confirm the published tag and full commit. Review the release notes and guide.
2. With the owner's agreement, check out that exact release in a separate temporary directory. Verify the commit against the official release. Inspect the updater, its imports and the instructions before running them. Do not install this temporary checkout as a plugin.
3. From the reviewed release checkout run `python3 scripts/updates.py --team "/absolute/path/to/team-ai-os" check`. When preparing the preview for a copy generated from the template, the helper checks the original template tree. An ambiguous or missing baseline needs the owner's help. Never guess a starting revision or replace the team checkout.

## Prepare a preview

Use the signed-in team owner's approved release. Verify the team checkout is on its default branch with no pending changes, the intended origin is private or organization-internal and the local branch matches the remote. Keep any uncommitted user work safe. Record the original team commit and any pending upgrades. If a preview already exists, inspect it before retrying. If Git has a custom merge driver, pause and review that setup with the owner before any manual merge.

Read each version's notes and agent guide from the official release commit, including intermediate releases since the installed version. Compare CalVer numbers by year, month and release number. For example, `2026.12.10` follows `2026.12.9`, and the first release of January is `2027.01.0`. For a team using an unpublished snapshot, start at the first stable release’s guide. Discuss the impact on local settings and extensions. With owner agreement to preview the named release, substitute the exact version and commit from the check.

If the installed updater lacks `check-company`, or for an older team, run these commands from the **reviewed release checkout**.

```sh
git -C "/absolute/path/to/team-ai-os" rev-parse HEAD
python3 scripts/updates.py --team "/absolute/path/to/team-ai-os" prepare VERSION --sha APPROVED_RELEASE_COMMIT
```

For teams already using the visible brain layout and current updater, run these commands in the **team checkout**.

```sh
git rev-parse HEAD
python3 scripts/updates.py prepare VERSION --sha APPROVED_RELEASE_COMMIT
```

The helper checks the release again, fetches its exact tag and verifies the commit. On a first import it can connect the template and team histories with a local ancestry commit that has the same team tree. It stages an uncommitted merge in a separate sibling worktree. Future updates can use the recorded ancestry. Review in that worktree only. Neither checkout is a place to run installation scripts taken on trust from a release.

## Review changes

- Preserve `.ai-os/administrators.json` unchanged. A team without a list can opt in separately after the upgrade. Review `.github/workflows/update-notices.yml` and the permissions it requests.
- Compare new core names with your company plugin and its skills. The [Content domain](content.md) reserves `content-plan`, `content-write` and `content-review`. If a name collides, leave the private files intact. Agree on a distinct name with the owner, make that separate change in the original team checkout and prepare a fresh preview. Other `content-` names remain available.
- Inspect `git status`, `git diff`, `git diff --cached ORIGINAL_TEAM_COMMIT` and `git ls-files -u`. Compare against the original inventory. Verify the staged merge parent with `git rev-parse MERGE_HEAD`. Inspect any new scripts, workflows, permissions or hooks before execution.
- Review the release's migration instructions against each existing product, board, approval rule, preference, decision, custom skill and workflow. Existing team records take precedence. New defaults need the owner's decision if they would change behavior. Only migrate a team record when the guide calls for it and the owner agrees. A clean merge can still alter behavior.
- For an older layout, the preview moves team records without rewriting their contents. Follow the release guide to compare the old and new paths, restore links and reconcile any customized process pages. A path collision stops preparation. Preserve both files and agree on distinct names with the owner before retrying. Never delete an existing page to make room for the update.
- Review changes to `.github/workflows/gitleaks.yml` and `.github/workflows/secret-scan.yml` together. Confirm the caller still uses the team’s local scanner. Compare the version, archive checksum, permissions, triggers and any team exceptions in `.gitleaksignore`. Bring conflicts to the owner before installation.
- Check for setup examples left in working pages. Compare them with the original starter and the team's own history. Ask the owner which choices they adopted before changing text, IDs or references. Keep reusable examples in `templates/setup-examples.md` and the blank exception form in `templates/exception.md`. Leave the upgrade pending if a rule or citation is ambiguous.
- If Git stops with conflicts, do not restart preparation. Review both versions of each affected file with the owner. Keep the customized behavior and incorporate the relevant fix. Stage only reviewed paths. Never use a blanket choice of one side. A partially failed operation without the expected merge parent requires investigation before proceeding.
- Check [company skills](company-plugins.md) from the original team checkout with `python3 scripts/updates.py check-company /absolute/path/to/preview` after staging resolutions. If the installed updater lacks this check, use `python3 scripts/updates.py --team /absolute/path/to/team-ai-os check-company /absolute/path/to/preview` from the separately reviewed release checkout. Never rely on the preview’s own script to check itself. Preparation checks a clean merge automatically. The offline recheck protects the team’s marketplace name in both catalogs, even for teams without private skills. It also compares the opt-in, private plugin files and both registrations and detects unexpected enrollment. When using an older updater, check both names manually too. Keep the upgrade pending on any discrepancy.

- Run the guide's verification steps, `python3 scripts/verify.py --brain`, and applicable team tests. Check for untracked files, unstaged edits and unresolved entries. Run `git diff --cached --check` and record `git write-tree`. Present the exact proposed tree, test results, conflicts resolved, remaining actions and rollback commit for approval.

## Install the reviewed result

Only after the owner explicitly authorizes this result, check that the team default branch and origin still match the recorded original commit, the stable release still has the approved SHA and the preview's `MERGE_HEAD` and `git write-tree` still match. Stop if anything moved. Reconcile, retest and renew approval for any changed result.

Repeat the [company plugin check](#review-changes) against the final staged result. In the preview commit the reviewed merge, retaining both parents. Confirm the tree and parent revisions. Follow the team's branch rules. On a direct branch, push only the approved fast-forward to the confirmed team origin and default branch. With required review, submit the approved branch through the team's review process and retain merge ancestry. Never force, squash away the template history, bypass checks or push to the public template. Wait for required CI and confirm the integrated revision. Run `git pull --ff-only` in the original clean team checkout and verify the installed VERSION and brain. Retain the original and integrated commits in the handoff.

Have each teammate pull the approved revision in the original team repository. For each assistant they use with this team, repeat the [connection preview](installations.md#connect) from that root. Run `python3 scripts/installations.py connect claude` or substitute `codex`. Retain `--company` for existing company plugin users only. Review the paths and versions together before applying the refresh with `--apply`. A team still using the original shared marketplace needs a separate [owner-led migration](installations.md#legacy).

Start a fresh session in a connected project. Check the active team, the upgraded core version, any company plugin at its own version and a known product. Follow decisions from the product and its program. If none apply, verify the session says so. Leave every other installation at its previous version. Remove only the clean, integrated preview worktree when it is no longer needed.

## Rollback

- **Before integration**, keep the team branch unchanged. The preview can remain for inspection. To discard it with the owner's agreement, save any manual resolutions, abort the pending merge inside that worktree only and remove the clean worktree. Stop if it contains unexpected edits.
- **After integration**, identify the actual upgrade merge on the team branch and its first parent. With the owner's approval, prepare a revert in another clean worktree, ordinarily `git revert -m 1 MERGE_COMMIT` for a merge. Check the resulting tree against the original inventory and preserve later changes. Run the restored version's checks. Follow the same review and delivery rules. Refresh this team’s previously enabled plugins and verify one product again. Separately undo any explicitly authorized external changes if needed.
- A revert leaves merge ancestry in Git. Before a future upgrade, review whether the earlier revert must itself be reversed or the missing changes reapplied. Do not fake a VERSION change, reset shared history or rerun setup.
