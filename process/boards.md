# Connect the first GitHub Project

Run these commands from the team's AI OS checkout. One **GitHub Project** tracks a product's work across repositories. GitHub numbers issues within each repository, so the product also has a **default issue repository** for references like `#12`. The code for that story may live in another **application repository**.

## Discover before creating

Use the account or organization the owner selects. Ask the owner to sign into GitHub CLI and check access to that owner, the intended repository and its issues. GitHub CLI requires the [`project` scope](https://cli.github.com/manual/gh_project). An owner using personal OAuth can choose to run `gh auth refresh -h github.com -s project` and review the access request themselves. Creating or editing a Project requires write access. Follow organization policy. Never print tokens or change account permissions as part of setup.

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

After approval, edit [boards.json](../.ai-os/boards.json) in the AI OS checkout. Use the product brief's filename without `.md`, Project owner login and actual Project number. The `tracker` field names the product's default issue repository. For example, Dispatch uses the team's AI OS repository for its backlog.

```json
{"boards":[{"product":"dispatch","owner":"example","number":3,"tracker":"example/team-ai-os"}]}
```

Keep one row per product. In the indexed [product brief](../products/_template.md), give each of these two fields its own line. The `Issue tracker` field must match `tracker` in the board row.

```md
- **Issue tracker** — example/team-ai-os
- **GitHub Project** — https://github.com/users/example/projects/3
```

For an organization use `https://github.com/orgs/OWNER/projects/NUMBER`. Run `python3 scripts/verify.py --brain` to check this mapping against the tree. Never store credentials or local paths here.

Each **Source** field in that brief also registers a repository. Start the field with the base GitHub URL. For any additional repository used only for issues, add an **Issue repository** line. For example, the following product accepts issues in both the dashboard and the support queue.

```md
- **Source** — https://github.com/example/dashboard (main)
- **Issue repository** — example/support
```

## Give it the eight states

A new Project has only Todo, In Progress and Done. Replace them with the [eight states](../index.md#backlog) that the skills use. Run this once for each connected product, from the checkout where you added its row.

```sh
python3 scripts/states.py setup dispatch
```

An empty Project gets exactly those eight. Done goes away, and with it GitHub's habit of moving every closed issue there. On a Project that already holds items, get the owner's approval first. Todo becomes Backlog, the missing states are added, and any other column stays with its items. If that keeps Done, GitHub also keeps moving closed issues there, so ask the owner to turn off **Item closed** under **Workflows** in the Project's menu. Never edit the Status options another way, because GitHub clears the state of every item in a column it replaces.

Verify the configured connection from that same checkout using `python3 scripts/boards.py dispatch` or `/ai-os-board dispatch` in Claude Code with the mod enabled. In a connected application the Claude Code pane selects only that product and displays its team. In the brain, select a product by name or omit it to see the first board. If the [project connection](installations.md#connect) changes during the session, start a fresh session before using Work or Close. Both show up to 100 open items in project order with their state and assignee. Open Shipped issues and draft issues stay visible. Both readers omit closed items, Dropped, Done and draft pull requests. An empty board is valid. Confirm a successful read before declaring setup complete.

The Claude Code pane shows the last snapshot for this project in the current session while it refreshes. After three seconds it shows progress. After ten seconds it flags the delay. Repeating the command shares the pending read. If it fails, **Retry** requests a fresh snapshot. Treat stale rows as read-only. If Claude Code can only show text, repeat the command to see the result.

The standalone Python command waits for GitHub. Each GitHub CLI call can take up to 210 seconds to allow for sign-in renewal. If a request times out, check connectivity and run `gh auth status` privately. After an interrupted write, check the actual result in GitHub before trying again.

## Work and Close in Claude Code

Choose **Work** to request the development skill for that row. Once an open issue reaches **Shipped**, refresh the board and **Close** takes its place. Only the owner can request [manual closeout](closeout.md). Shipping alone starts nothing. Closing the GitHub issue takes separate approval.

| Issue | Work | Close |
| --- | --- | --- |
| Story | `dev-story` | `dev-story-close` |
| Bug | `dev-bug` | `dev-bug-close` |
| Feature | `dev-feature` | `dev-feature-close` |
| Epic | `dev-epic` | `dev-epic-close` |

If there’s no button, check the issue type and Project status. A [recognized type and title prefix](develop-one.md#check-the-work-type) must agree. For repositories without issue types, keep the [title prefix](creating-work.md) such as `[Feature]`. Use `[Bug]` when reporting a defect with the general work form.

The pane checks the board again when you press **Work** or **Close**. If that check takes ten seconds or the action changes, the refresh continues and the request expires. Read the updated row and choose again. **Retry** never repeats a Work or Close request. The skill receives the full issue reference and product. The usual repository, dependency and approval checks still apply. With a text snapshot, ask for the skill directly.

## Put one approved issue on the board

Confirm that the issue URL belongs to a repository registered for this product, check for an existing entry and get explicit permission to place it on this Project. Use the issue's Projects control in GitHub or the following command. Substitute the actual URL and identifiers.

```sh
GH_HOST=github.com gh project item-add NUMBER --owner OWNER --url "https://github.com/OWNER/TRACKER/issues/ISSUE" --format json
```

Read back the full issue reference. If a newly added card is missing, wait a few seconds and check again before reporting a failure. For a new unclaimed item, use **Blocked** for direct [dependencies](dependencies.md) or unresolved external holds. Use **Backlog** for free work. A blocked parent holds its children even if their own cards say Backlog. If you already claimed the issue, check its links and assignee before using `claim` to bring a newly added card up to date. If it falls outside the snapshot, check membership in GitHub. When an item is missing or access fails, keep the issue URL and resolve that step alone. Do not refile it.

## Show where work stands

In Assist or when a human owns implementation, leave work unclaimed and give advice only. For assigned development work at other levels, the owner has already agreed to these commands and their brief progress comments. Keep customer details and private brain content out of comments.

Use `#12` for the product's default issue repository, `dashboard#12` for a specific repository, or `example/dashboard#12` if two owners use the same name. A full GitHub issue URL works too. Quote the reference so the shell passes the `#` to the command. For example, these two commands refer to the same Dispatch story.

```sh
python3 scripts/states.py claim '#12' --product dispatch --expect story
python3 scripts/states.py set 'example/team-ai-os#12' Built --product dispatch
```

When claiming for a development skill, pass its work type with `--expect` (`story`, `bug`, `feature` or `epic`). A mismatch stops the claim before assignment. Pass the active product's slug for a bare number. Omit `--product` only when there is a single match. If two products use the same repository, select the product whose board should change. The command checks the indexed brief and GitHub's actual issue identity before assigning anyone or changing a card. If the issue is ambiguous, has moved, or belongs to an unregistered repository, stop and check with the owner. Never infer the implementation repository from an issue reference.

- **Check readiness before you claim.** Use the [live work queue](scheduling.md) and confirm the worker reservation. `claim` checks native dependencies, ancestor holds and decisions before assignment and checks them again before moving the card. `claim` assigns the issue to the signed-in account and moves it to In progress. It changes nothing when the issue is closed, assigned to someone else or already past Backlog. Then stop and say so. One person's chats all use the same account, so go on only if the owner or the person it is assigned to tells you here to resume it.
- **Without a board** only `claim` and `set` to Backlog work, because they change whose name is on the issue. Say every other change on the issue in one line.
- **Move it when the facts change.** Use Built once the change is integrated, Validated once you have shown it working where it runs and Shipped once a release that holds it is out. Validate with made-up data. If only production can show it, ask the owner to check it and tell you. If the release goes out before the owner accepts the work, tell them that acceptance is still pending.
- **Use Blocked for a prerequisite or an external hold.** Keep the [GitHub links and the card](dependencies.md) together. Check every remaining hold before returning unclaimed work to Backlog or resuming the current owner's work. An ordinary plan or merge review stays In progress. A temporary collision on a file or device waits in the [scheduler](scheduling.md).
- **With Built, Validated, Shipped or Blocked, say why on the issue in one line.** Name the integrated commit, the check and where you ran it, the release or what the work is waiting for.
- **Put it back if you stop.** Backlog also takes your name off the issue. Say on the issue why you stopped, for example that the owner put it off. If you leave unfinished work, name the branch and what still blocks, so the next person doesn't start again. If that branch is only on this computer, say so.
- **Take over someone's story only when the owner says so.** Run `GH_HOST=github.com gh issue edit ISSUE_URL --remove-assignee THEM --add-assignee @me` and set it to In progress.
- [Manual closeout](closeout.md) checks the handoff. It never closes a GitHub issue or marks it Accepted. A regression can return work to development, even after a successful check.
- **Wait for the owner's word** before Accepted or Dropped, and before you close an issue. With only the eight states, closing it does not change its state, so set both.
