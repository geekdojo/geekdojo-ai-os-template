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

Only when the owner has approved a specific new Project, owner and audience, create **one**. The owner can also use [GitHub's New project flow](https://docs.github.com/en/issues/planning-and-tracking-with-projects/creating-projects/creating-a-project) and provide its URL. GitHub has no command that shows an account's default visibility, so check the new Project right after you create it.

```sh
GH_HOST=github.com gh project create --owner OWNER --title "Dispatch backlog" --format json
```

Confirm the returned URL, owner, **private** visibility, access and fields before adding work. If creation returns an ambiguous result, inspect Projects before retrying. Never broaden visibility. Use a blank Project with Status. Keep existing views and fields. Existing custom fields belong to the owner. Do not create organization issue types or rename fields.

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

For an organization use `https://github.com/orgs/OWNER/projects/NUMBER`. Run `python3 .ai-os/verify.py --brain` to check this mapping against the tree. Never store credentials or local paths here.

## Give it the eight states

A new Project has only Todo, In Progress and Done. Replace them with the [eight states](knowledge/index.md#backlog) that the skills use. Run this once for each connected product, from the checkout where you added its row.

```sh
python3 .ai-os/states.py setup dispatch
```

An empty Project gets exactly those eight. Done goes away, and with it GitHub's habit of moving every closed issue there. On a Project that already holds items, get the owner's approval first. Todo becomes Backlog, the missing states are added, and any other column stays with its items. If that keeps Done, GitHub also keeps moving closed issues there, so ask the owner to turn off **Item closed** under **Workflows** in the Project's menu. Never edit the Status options another way, because GitHub clears the state of every item in a column it replaces.

Verify the configured connection from that same checkout using `python3 .ai-os/boards.py dispatch` or `/ai-os-board dispatch` in Claude Code with the mod enabled. No argument selects the first board. Each command reads a fresh snapshot of up to 100 open items in project order. Each line ends with the state and whoever the issue is assigned to. Closed issues and anything Shipped, Dropped or Done are left out. An empty board is valid. A failed read is a setup gap.

## Put one approved issue on the board

Confirm that the issue URL belongs to the registered tracker, check for an existing entry and get explicit permission to place it on this Project. Use the issue's Projects control in GitHub or the following command. Substitute the actual URL and identifiers.

```sh
GH_HOST=github.com gh project item-add NUMBER --owner OWNER --url "https://github.com/OWNER/TRACKER/issues/ISSUE" --format json
```

If nobody has claimed it, set it to Backlog as shown below. If you already have, run `claim` again instead. Read the board again and confirm the full issue reference. If it falls outside the snapshot, check membership in GitHub. When an item is missing or access fails, keep the issue URL and resolve that step alone. Do not refile it.

## Show where work stands

The owner has already agreed to these commands and to the short comment that goes with them, so don't ask. If people outside the team can read the tracker, leave customers, people and anything from the brain out of that comment. Use the full issue URL.

```sh
python3 .ai-os/states.py claim "https://github.com/OWNER/TRACKER/issues/ISSUE"
python3 .ai-os/states.py set "https://github.com/OWNER/TRACKER/issues/ISSUE" Built
```

- **Claim before you plan.** `claim` assigns the issue to the signed-in account and moves it to In progress. It changes nothing when the issue is closed, assigned to someone else or already past Backlog. Then stop and say so. One person's chats all use the same account, so go on only if the owner or the person it is assigned to tells you here to resume it.
- **Without a board** only `claim` and `set` to Backlog work, because they change whose name is on the issue. Say every other change on the issue in one line.
- **Move it when the facts change.** Use Built once the change is merged, Validated once you have shown it working where it runs and Shipped once a release that holds it is out. Validate with made-up data. If only production can show it, ask the owner to check it and tell you. If they haven't accepted it by the time it ships, tell them, because the board stops showing Shipped work.
- **Use Blocked only while something outside this work holds it up**, and set In progress again when that ends. Waiting for the owner to approve a plan or a merge is still In progress.
- **With Built, Validated, Shipped or Blocked, say why on the issue in one line.** Name the merge commit, the check and where you ran it, the release or what the work is waiting for.
- **Put it back if you stop.** Backlog also takes your name off the issue. Say on the issue why you stopped, for example that the owner put it off. If you leave unfinished work, name the branch and what still blocks, so the next person doesn't start again. If that branch is only on this computer, say so.
- **Take over someone's story only when the owner says so.** Run `GH_HOST=github.com gh issue edit ISSUE_URL --remove-assignee THEM --add-assignee @me` and set it to In progress.
- **Wait for the owner's word** before Accepted or Dropped, and before you close an issue. With only the eight states, closing it does not change its state, so set both.
