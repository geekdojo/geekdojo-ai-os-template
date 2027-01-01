# Work with more than one team

A contractor can work on Acme’s storefront and Contoso’s billing app at the same time. Both teams can use the name `team-ai-os` and issue number 12. Give each team its own checkout. Open a fresh assistant session for each project and keep it with that team.

## Connect

First [create the team](setup.md#install-geekdojo-ai-os) or [join it](../plugins/geekdojo-ai-os/skills/welcome/SKILL.md). Use a supported CLI with local plugin marketplaces and project activation. Review project trust in the assistant yourself. Check the GitHub account and the repository’s actual origin. Run the commands below from that trusted AI OS root, outside any application. Substitute `codex` for `claude` as needed.

```sh
python3 scripts/installations.py list claude
python3 scripts/installations.py connect claude
```

The connection preview verifies the private or internal repository on GitHub. The owner alone uses `--initialize` on the first connection. The helper names both tracked marketplaces after the stable numeric ID of the brain repository, for example `ai-os-123`. Commit both catalog changes together. Skill names such as `dev-story` and `dev-bug` stay the same across teams. An installation can have its own release and a [company plugin](company-plugins.md). Add `--company` only after the user has approved that plugin for this team's connected projects in the selected assistant.

Connect the brain and any optional company skills before adding individual application folders. Review the versions and every listed path. Repeat the exact preview with `--apply` once approved. Each assistant has its own local registry and routing helpers inside its configuration directory under `geekdojo-ai-os/`. Local settings enable only the team's plugins in the selected projects. Claude Code uses local scope. Codex stages the plugin in a disposable profile, checks the installed files and keeps user activation off. The helper never grants project trust or switches accounts.

After a team update, check [local plugin versions](updating.md#refresh-your-assistant) in this team's trusted root. Reconnect only this team and preserve each person's company plugin choice. Verify the updated version in a fresh session.

To connect an application, first confirm the [product brief](../products/_template.md) lists its GitHub URL in a **Source** field. Use the root of the approved clone. Preview, review and apply separately for each application or linked worktree that needs its own session.

```sh
python3 scripts/installations.py connect claude --project /path/to/storefront
python3 scripts/installations.py connect claude --project /path/to/storefront --apply
python3 scripts/installations.py resolve claude --project /path/to/storefront
```

The helper uses Git’s local exclude file to keep `.claude/settings.local.json` or `.codex/config.toml` out of new commits. It stops on tracked settings. In that case, start in the brain and direct work to the application from there. Never overwrite repository policy. Reconnecting drops missing application folders from the local list after preview, for example completed story worktrees. Inspect stale settings before restoring a folder.

Open a fresh session. Confirm the team, product, GitHub account, full issue reference, board, autonomy level and application target before claiming work. The [board](boards.md) and each worker must use the same team. Confirm activation with `claude plugin list --json` or `codex plugin list --json` in each project. Only the intended team's AI OS plugins should be enabled. In an unrelated folder all AI OS plugins should be inactive.

## Shared repo

If divisions share a repository, ask which team should handle this work before loading either team's context. Use a separate clone per team to work concurrently. Specify `--product SLUG` if several products in the selected brain register the source. A new worktree shares its parent’s Git origin. The manager passes its team and product to the worker and connects the exact new path with approval. An issue number, nearby folder or most recently used team cannot select a brain.

Use separate sessions even when switching folders would be faster. Messages, credentials, storage mounts and tool permissions can outlive a folder change. For clients requiring isolation, use separate accounts and restricted filesystem access. Check the selected team's creative root, development records location and GitHub identity independently.

## Disconnect

Close or hand off the team's sessions. Check `list` for the exact marketplace and source. From a trusted checkout, preview this for **each assistant** you want to disconnect.

```sh
python3 scripts/installations.py disconnect claude --market ai-os-123
```

Review the folders, personal settings, plugin data and any work that needs saving. With explicit approval repeat with `--apply`. The assistant can remove its plugin cache, options and data. Keep the brain, records, applications and other installations. Check the assistant's marketplace and plugin lists. Open a fresh session in another team's folder to confirm its connection still works.

## Missing folder

Moving or deleting a clone leaves registrations behind. From another trusted checkout of this tooling, run `list` and [disconnect](#disconnect) the exact stale marketplace, even when Codex cannot list its plugins. A restored folder can contain old settings. Inspect those before reuse. To rejoin, verify the existing repository and use `welcome` at the new location.

If a command stopped midway, review the local entry marked pending and repeat the same command after resolving the cause. A failed project check restores unchanged prior settings and keeps the new path pending. You can retry that exact path or disconnect. Other connected projects remain available. If a nested folder changes the active plugins, stop and review the local override before continuing. Check for an active setup process before clearing a leftover empty `changing` lock directory. If another installer or an unrelated plugin uses the same marketplace, stop and review the conflict with the owner. Never reset a profile or delete a shared cache to resolve one team.

## Legacy

Before moving a user-wide installation to project activation, inspect the assistant’s marketplace and plugin lists, including sources, scopes and optional company plugins. If the old source or ownership is unclear, stop. Save important data. After approval remove the old company's plugin first if present, using its actual identifier and scope. Then remove the old core plugin and the old marketplace only if it serves no other plugin. For a verified user-wide installation from the original catalog use the appropriate pair below.

```sh
claude plugin uninstall geekdojo-ai-os@geekdojo-ai-os-marketplace --scope user --keep-data
claude plugin marketplace remove geekdojo-ai-os-marketplace --scope user
```

```sh
codex plugin remove geekdojo-ai-os@geekdojo-ai-os-marketplace
codex plugin marketplace remove geekdojo-ai-os-marketplace
```

The owner now [connects](#connect) with `--initialize` once and shares both catalog changes. Everyone else pulls that revision and connects without the flag. Leave the brain and product tree intact. Do not repeat `os-setup`.
