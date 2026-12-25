# Connect the first GitHub Project

Run the following from the owner's separate AI OS checkout. The **tracker** holds the GitHub issues. The **Project** groups those issues for the team. The **application repository** contains code. The Project number, repository name and issue number are independent.

## Discover before creating

Use the account or organization the owner selects. Ask the owner to sign into GitHub CLI and check access to that owner, the intended tracker and its issues. GitHub CLI requires the [`project` scope](https://cli.github.com/manual/gh_project). An owner using personal OAuth can choose to run `gh auth refresh -h github.com -s project` and review the access request themselves. Creating or editing a Project requires write access. Follow organization policy. Never print tokens or change account permissions as part of setup.

Replace OWNER, NUMBER and the example names below. Commands in this section are read-only.

```sh
GH_HOST=github.com gh project list --owner OWNER --format json --limit 100
GH_HOST=github.com gh project view NUMBER --owner OWNER --format json
GH_HOST=github.com gh project field-list NUMBER --owner OWNER --format json
```

Confirm the owner, real project number and URL, who can see the Project, whether it is open and whether it has the built-in Status field. Ask for a direct URL if the list is incomplete. Prefer an existing matching Project. If a product is already mapped, verify and reuse it. Never choose between ambiguous matches. If access is unavailable, leave the mapping pending. Keep any working entries.

## With the owner's approval

Only when the owner has approved a specific new Project, owner and audience, create **one**. The owner can also use [GitHub's New project flow](https://docs.github.com/en/issues/planning-and-tracking-with-projects/creating-projects/creating-a-project) and provide its URL. Check the account's default visibility before creation. If uncertain use the manual flow.

```sh
GH_HOST=github.com gh project create --owner OWNER --title "Dispatch backlog" --format json
```

Confirm the returned URL, owner, **private** visibility, access and fields before adding work. If creation returns an ambiguous result, inspect Projects before retrying. Never broaden visibility. Use a blank Project with Status. Keep existing views and fields. A default Status is sufficient. Existing custom fields belong to the owner. Do not create organization issue types, rename fields or change automations automatically.

## Save the connection

After approval, edit [boards.json](boards.json) in the AI OS checkout. Use the product brief's filename without `.md`, owner login, actual positive Project number and tracker slug. This is a format example only.

```json
{"boards":[{"product":"dispatch","owner":"example","number":3,"tracker":"example/team-ai-os"}]}
```

Keep one row per product. In the [product brief](templates/product.md), give each of these two fields its own line. Use the actual tracker slug and the base Project URL. Keep other links and notes separate.

```md
- **Issue tracker** — example/team-ai-os
- **GitHub Project** — https://github.com/users/example/projects/3
```

For an organization use `https://github.com/orgs/OWNER/projects/NUMBER`. Run `python3 .ai-os/verify.py --brain` to check this mapping against the tree. Never store credentials or local paths here. Verify the configured connection from the AI OS root using `python3 .ai-os/boards.py dispatch` or `/ai-os-board dispatch` in Claude Code with the mod enabled. No argument selects the first board. Each command reads a fresh snapshot of up to 100 items in project order. An empty board is valid. A failed read is a setup gap.

## Put one approved issue on the board

Confirm that the issue URL belongs to the registered tracker, check for an existing entry and get explicit permission to place it on this Project. Use the issue's Projects control in GitHub or the following command. Substitute the actual URL and identifiers.

```sh
GH_HOST=github.com gh project item-add NUMBER --owner OWNER --url "https://github.com/OWNER/TRACKER/issues/ISSUE" --format json
```

Read the board again and confirm the full issue reference. If it falls outside the snapshot, check membership in GitHub. When an item is missing or access fails, keep the issue URL and resolve that step alone. Do not refile it. Project Status is for coordination. A closed issue or a Done column does not prove acceptance or release.
