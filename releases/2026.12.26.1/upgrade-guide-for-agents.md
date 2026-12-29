# Upgrade to Geekdojo AI OS 2026.12.26.1

Apply this guide only in a separate preview of a team AI OS checkout. Follow the [update procedure](../../process/updating.md) for the exact approved release. The public template, customer apps and development records stay untouched. This guide grants no permission to change GitHub, install software or change policy.

## Upgrade

1. **Inventory first.** Identify the team owner, original team commit and template baseline. Record the existing product list, principle and decision file paths, repository associations, Project URLs, approval rules, customized skills, hooks and CI. Keep that inventory private. Use the [older team procedure](../../process/updating.md#first-upgrade-for-an-older-team) if the team predates DateVer or still stores its brain in `.ai-os/knowledge/`. Use this release’s reviewed updater with `--team` even if the team already has an older update skill. Never initialize a new brain over an existing one.
2. **Review the preview.** Compare the staged changes against the original team commit. Review incoming scripts, workflow permissions and plugin hooks before running them. Show the owner the differences in LICENSE and NOTICE. Preserve any team-specific terms and ask about conflicts. Keep the team's brain, board map and custom work. Reconcile process conflicts one at a time with the owner. If a previous local skill shadows a plugin skill, compare and migrate the team's changes before retiring either copy.
   **Moving a hidden brain.** The preview moves team records and settings byte for byte. Unmodified starter pages receive the updated defaults. Compare `git ls-tree -r --name-only ORIGINAL_TEAM_COMMIT -- .ai-os` with `git diff --cached --name-status ORIGINAL_TEAM_COMMIT`. Account for every team file, including custom notes and preview artwork. Check the following paths relative to the former `.ai-os/knowledge/` directory.

   | Former entry | New path from the repository root |
   | --- | --- |
   | `index.md`, `programs.md` | `index.md`, `programs.md` |
   | `engineering-principles.md`, `standard-exceptions.md` | `engineering/principles.md`, `engineering/standard-exceptions.md` |
   | `strategy.md` | `company/strategy.md` |
   | `company/`, `engineering/`, `branding/`, `programs/`, `products/`, `decisions/`, `notes/` | Same folders at the root |
   | `autonomy.json`, `preferences.json` | `.ai-os/autonomy.json`, `.ai-os/preferences.json` |
   | Other team files | `notes/` followed by the original relative path |

   The board map stays at `.ai-os/boards.json`. If a destination already belongs to the team, two files map to the same path, or an entry is hidden or redirected, stop. Preserve both versions and agree on safe names and links before attempting the move again. Check untracked or ignored local material separately. Never copy secrets into the wiki.

   Compare customized pages with their incoming counterparts using `git show MERGE_HEAD:PATH`. Carry forward the team's meaning and approved policies. Update relative links in the preview, including the index link to [principles](../../engineering/principles.md), the product links to exceptions and strategy links to `../products/` or `../programs/`. Restore missing `## Branding` and `## Company strategy` headings in a customized index so the new section pages can link back. Leave unconfigured options open.

   Check old references in agent instructions, workflows, skills and tooling. Guides now live in `process/`, commands in `scripts/` and reusable forms in `templates/`. Program and product forms live beside their briefs as `_template.md`. Resolve each conflicting policy with the owner before staging the reviewed paths. Do not adopt a new policy by removing the old file.

   **Review setup examples in either layout.** Check that [setup examples](../../templates/setup-examples.md) and the [blank exception form](../../templates/exception.md) arrived separately. Compare working pages against the original starter and team history. Look for the saved-settings illustration in `engineering/principles.md`, the blank `EX-NNNN` entry in `engineering/standard-exceptions.md`, the delivery example and sample paths in `programs.md`, and copied examples in briefs, decisions, company strategy and brand profiles. Check for hidden comments containing sample product links in decisions. A real team may use `TEST-01`, call a product Dispatch or document a test case or brand phrase. Those alone are no reason to remove anything.

   Confirm each leftover with the owner. Keep adopted content as a real team record. Preserve valid IDs and replace only confirmed sample references. For duplicate IDs or a team rule using the reserved `EXAMPLE-*` prefix, agree on distinct permanent IDs and trace every citation to its intended rule before editing. Remove only confirmed setup material from the working pages. Keep decision history and original quotes intact. If ownership or meaning is unclear, leave the preview pending. Never rerun `os-setup` or bulk-rename rules.

3. **Map each product.** Check the existing program tree and briefs against the [product form](../../products/_template.md). Confirm one default issue repository and every additional issue or application repository. Match the one connected Project where present. Preserve existing products and decision history. Ask about missing associations. No repository creation, transfers or board writes are part of this step.

   Compare the [decision form](../../decisions/template.md) and the index with the approved release commit. With owner approval, merge any missing attribution fields and [guidance](../../process/rules.md#record-a-decision) into the preview, retaining team extensions. Stage the reviewed files and verify the form still has a blank placeholder for each of Applies to, Decision, Owner's words and Rationale.

   Keep a genuinely empty history empty. Review each existing **Applies to** with the owner if coverage is unclear. For legacy `## Decision and consequences` records, a single name that exactly matches one product or program filename stem still works. A legacy record without a scope can keep its existing single-product link. Records with `## What the owner decided` require explicit links, even when an earlier preview used a plain name. Before adding a second product, resolve any such ambiguity with the owner. Never assign a scope from a passing mention in the text.

   For missing, mixed or ambiguous scope, get approval before editing. Preserve the original wording and any repository limits in the body. Put direct product or program links on one **Applies to** line, separated by commas. Link the record in the index and from each named brief. Verify membership in **Products** and **Program and owner** for inherited choices. For older briefs without those fields, check both directions of each program and product link. Add the explicit fields with owner approval if the links include unrelated references. Remove unrelated citations only after checking intent. Never create extra decisions to pass verification.

   Preserve the contents of existing `## Decision and consequences` records. If a custom record fails, review it with the owner before adapting the format. Use `Not recorded` for unavailable quotes and `Not stated` for missing reasons. Never reconstruct either from commentary.

   Check for unlisted briefs and broken local links. Confirm whether an unlisted file is a current program or product before registering it. Preserve drafts outside the brief folders with the owner's approval. Fix paths and heading references against the actual pages. Never create an empty page to make the check pass.

4. **Preserve controls.** Map existing approval requirements into [autonomy](../../process/autonomy.md). Keep any stronger human stops and prior concurrency limits. The starter's Deliver preset is a suggestion. If settings are missing, show the owner the proposed operating policy and wait for a decision. Preserve the team's existing checks. Never enable automated repairs as an upgrade side effect.
5. **Check optional settings.** If there are no existing viewer or audit preferences, keep Markdown and report-only. Offer local DocFX separately. For connected boards compare the existing Status field with the [eight states](../../process/boards.md). Separately approve and verify any necessary board changes after installation. Hold affected starts until the board and dependency links agree.

6. **Preserve handoffs.** Keep existing [private evidence](../../process/records.md) where it is. The optional Development records field takes one confirmed private repository name. Omit it otherwise. Leave active worktrees and sessions in place. Never run a [closeout](../../process/closeout.md) as part of an update.

7. **Check bug reporting.** Preserve any team-specific fields in [Development work](../../.github/ISSUE_TEMPLATE/work.md) and any existing bug process. Confirm how `create-bug` should work with them. Use a draft only. Never file, reopen or reclassify existing issues during migration.

8. **Preserve optional [branding](../../process/branding.md).** Keep company and product guidance, inheritance choices, approvals, asset references and rights intact across upgrades and retries. Preserve team-owned preview icons and the creative library reference. The optional interactive viewer reads existing profiles without migrating records or connecting storage. Honor skips and deferrals. Leave unconfigured teams as they are. Never rerun `os-setup`, import assets or publish them during an upgrade. After installation, the owner can run [`co-branding`](../../plugins/geekdojo-ai-os/skills/co-branding/SKILL.md) in the trusted team AI OS root to add or change guidance.

9. **Keep company priorities intact.** Preserve the team’s strategy, links and history. Leave this optional step unconfigured if the team has no strategy. After installation, the company owner can use [`co-strategy`](../../plugins/geekdojo-ai-os/skills/co-strategy/SKILL.md) to review a draft. Never invent priorities or change the backlog during an upgrade.

10. **Protect each installation.** Keep the team’s numeric marketplace name in both catalogs. After approval and integration follow [the migration guide](../../process/installations.md#legacy) for any user-wide registration. Verify a connected project and an unrelated project in new sessions. Repeat separately per assistant. Leave other teams untouched.

11. **Keep [company skills](../../process/company-plugins.md) separate.** Run the [company plugin comparison](../../process/updating.md#review-changes) after resolving conflicts and again before installation. Preserve the team's choice, plugin version, files and both registrations. Never add a company plugin as part of an update.

12. **Review release notices.** Show the owner the weekly `.github/workflows/update-notices.yml` workflow, its issue permission and its default-branch behavior. Preserve `.ai-os/administrators.json` if present. If missing, keep automatic notifications off until the owner separately [chooses administrators](../../process/updating.md#manage-administrators). After adoption, [check local versions](../../process/updating.md#refresh-your-assistant) in each connected assistant.

Review any custom PR or board reporting with the [draft handoff procedure](../../process/checks.md#from-draft-to-handoff). The checks helper now expects a non-draft PR by default. Use `--draft` for internal verification of a draft only. Keep drafts out of user updates at every autonomy level. Leave existing PRs and board entries untouched during the upgrade.

When combining custom plan templates, keep the [owner briefing](../../process/autonomy.md#brief-the-owner) and full technical record together. Preserve the team's existing approval steps. No settings migration is needed for the briefing.

## Verify

- Resolve all merge conflicts. Compare the inventory with the result. Confirm each original product, principle and decision is present and each intended change to team-owned files is approved.
- Follow each changed citation to the intended approved rule. Verify no unadopted setup examples remain in working pages. Include any changed IDs and their old and new references in the owner's review.
- Run `git ls-files -- .ai-os` and confirm the three settings files, plus any approved internal metadata, are the only entries. Verify that a search from the root can find a known team rule and decision, if one exists. Open the brain from `index.md` through `os-view` and follow the links into an existing product. Stop if a record is missing or you encounter an outdated path.
- Run `python3 scripts/datever.py check` and `python3 scripts/verify.py --brain` in the reviewed preview. Confirm VERSION reads `2026.12.26.1` and both Geekdojo AI OS manifests use `20261226.1.0`.
- Review [the caller](../../.github/workflows/gitleaks.yml) and [the bundled scanner](../../.github/workflows/secret-scan.yml) together. Keep the local reference, team-specific branch settings and reviewed exceptions. Confirm `gitleaks / scan` runs successfully on the intended revision. A missing check is pending.
- Review the [plugin checks](../../process/setup.md#check-a-plugin-change) and `.github/actions/plugin-checks/` alongside any team workflow changes. Confirm Actions permits the pinned Node setup action and npm downloads on plugin changes. Preserve required branch protections. Verify the plugin step passes on the upgraded commit before reporting success. A skipped or missing run is pending.
- Run `python3 scripts/design_view.py --check` after reviewing the viewer code. It should prepare the local snapshot without serving it. A team that skipped branding needs no new profile.
- For each product, run `python3 scripts/autonomy.py --product PRODUCT` and check a representative application and story with its actual identifiers. Compare approvals and limits with the owner's decision. Run `python3 scripts/preferences.py`. Check any team tests. A failed check stops installation.
- Review any custom [scheduling instructions](../../process/scheduling.md#paths-and-shared-resources). Keep current reservations. Use actual repository-relative filenames and stable shared resource IDs. If a team has been substituting a URL or wildcard for a path, confirm the files with the owner of that work before scheduling another worker.
- Check the `Owner briefing` against the effective preset and any mandatory human implementation or plan requirement. A request for a shorter summary must leave those stops intact.
- Present the differences, pending external steps and original commit to the owner. Install only the exact approved result. Refresh the plugin on each machine and confirm all 21 core skills load in new sessions. Verify one existing product and its brand guidance if configured. Follow its product and program decisions in the team checkout, or confirm the session reports that none apply.

## Rollback

Before integration, leave the team branch untouched. Save any work worth keeping from the preview. Follow the [cleanup instructions](../../process/updating.md#rollback) for that worktree only. After integration, revert the upgrade on the team repository with owner approval, retest the result and refresh plugins from the restored team copy. Inspect later edits before resolving conflicts. Restore any separately changed Project settings from the pre-upgrade record with explicit approval. Never reset a shared branch or discard subsequent team decisions.
