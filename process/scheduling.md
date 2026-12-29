# Which sessions can start together?

Two stories can both be ready and still need the same test account. Keep lasting [prerequisites in GitHub](dependencies.md). Reserve shared files, contracts, environments and devices only while someone is using them.

A bug counts as one story for scheduling. Include the fix in the same product queue, with its own blockers, file reservations and test resources.

Pass each worker the team's installation ID, trusted brain checkout and revision, product, application and verified GitHub identity. If a worker or reviewer will open a separate session in a linked worktree, [connect that path](installations.md#shared-repo) to the same installation first. Get approval for the planned local settings when agreeing on the worktree plan. A previously approved plan can cover these connections. Stop on a mismatch. Account for agents working for other teams when estimating available machine capacity.

## Read the live queue

From the AI OS checkout, use the actual product slug and issue reference.

```sh
python3 scripts/frontier.py '#10' --product dispatch
```

The command reads the issue, children, direct blockers and ancestor holds. It checks for circular dependencies. An issue in Backlog can wait on a blocked feature or epic. A decision goes to its owner. Verify the breakdown against the result and investigate any missing relationships. An eligible item still needs approval, available capacity and a safe scope.

## Paths and shared resources

Before proposing parallel work, inspect each application’s layout, routing conventions and build steps. Check package boundaries and trace the change to the files each worker expects to write, including generated outputs. For a new file, check neighboring files for the intended location. Never derive a filename from a request URL.

- **Paths.** Use the registered lowercase repository name as the key in `targets`. List literal paths relative to its root. The scheduler compares paths case-insensitively within that repository. A directory covers its descendants. Use `.` for the whole repository. Reserve the containing directory if the exact file is uncertain.
- **Names.** Keep punctuation such as `[id]`, `(group)`, `{id:int}`, `$id`, `@slot` and `+page` exactly as it appears on disk. The scheduler never expands patterns. Use forward slashes and omit leading `./`, repeated or trailing slashes. Absolute paths, drive paths, backslashes, `..` components and wildcard expressions using `*` or `?` are invalid.
- **Shared resources.** Agree on one identifier per contract, schema, account or device that needs exclusive access. Reuse it across features and repositories in `resources`. Changing a response format in one application and regenerating a client for it in another can conflict even when their files differ. If one story needs the other’s completed work, also record the prerequisite in GitHub.

## Reserve one wave

Use **one dispatcher per product**. For an epic, have the managing session coordinate all its features. For a standalone request, join the existing dispatcher or take that role if the queue is free. Send every competing request to that same session. Use one shared list of reservations, including just-authorized launches that have yet to reach the board. If multiple sessions disagree about ownership, resolve that first.

Build a private temporary JSON file outside the repository in priority order. Include the proposed workers and **every active reservation** on this product, including other features, work waiting for review and human contributions.

```json
{
  "capacity": 3,
  "items": [
    {"issue": "#21", "targets": {"example/web": ["app/customers/[id]"]}, "resources": ["account:jo"], "active": true, "human": true},
    {"issue": "#22", "targets": {"example/api": ["Controllers/CustomersController.cs"]}, "resources": ["contract:customers-read"]},
    {"issue": "#23", "targets": {"example/web": ["src/generated/customers.ts"]}, "resources": ["contract:customers-read"]},
    {"issue": "#24", "targets": {"example/web": ["app/customers/[id]/page.tsx"]}, "resources": []}
  ]
}
```

Assuming the stories are otherwise ready and a slot is free, #22 can start while a developer works on #21. In the API, `{id}` appears in the controller’s route definition. On the web, `[id]` is a real directory. The shared `contract:customers-read` reservation makes #23 wait for #22. The directory reservation makes #24 wait for #21.

- `capacity` is the total number of story agents the host can safely support right now, including active story agents. Account for managers, reviewers, other products and machine limits first. Use the host's observed ceiling or a lower confirmed allowance. If unknown, report the uncertainty and confirm available capacity before dispatch. Zero pauses new starts.
- The [product limit](autonomy.md#choose-how-many-stories-run-together) and host ceiling both apply. Automatic uses the host ceiling. Managers and human contributors spend no story slots. Mark human work with both flags shown above. A human reservation still protects its resources.
- For a person editing outside an issue or a manager holding a device during batch validation, add a temporary reservation such as `{"reservation":"batch","targets":{},"resources":["device:tablet"]}`. Include the relevant paths under `targets` when files are in use. Use a unique lowercase name. This holds the scope without spending a story slot. Remove it when the contributor releases the resource.
- Use real issue references for workers. A candidate must belong to the selected issue tree. Put outside competitors in the same wave as active reservations. Leave managers and decisions out of the worker list.
- Resolve autonomy for every target. Pass applicable named exceptions in the item's optional `"exceptions": {"example/api": ["Sign-in changes"]}`. Resolve uncertainty before scheduling. Never dispatch a human-only task to a builder.

```sh
python3 scripts/frontier.py '#10' --product dispatch --wave PATH_TO_PRIVATE_JSON
```

The command checks the product Project for other assignments. Without a connected Project it checks the surrounding issue tree. Supply any remaining reservations yourself, especially agents between approval and assignment. Both commands are read-only. They cannot see undeclared work, host sessions, symlinks or unreported resource use.

## Act on the results

1. On a path error, check the named item and repository, correct the entry and rerun the whole wave. Keep every active reservation. Resolve missing information, stale claims and conflicts before retrying. Do not use an old result to start work.
2. `ACTIVE` holds its scope. `WAIT` explains which constraint prevents a start. `START` proposes a candidate. Confirm its approval and current scope, mark it active in the single dispatcher's list and then launch the worker in its own worktree. The worker rechecks GitHub with [claim](boards.md#show-where-work-stands) before planning. Verify any partial claim before retrying.
3. Recompute after changes to scope, assignments, evidence or available capacity. Keep existing reservations during review. Release temporary resources when the contributor stops using them. [Release a GitHub prerequisite](dependencies.md#release-one-prerequisite) only after the agreed integration, validation or decision. One verified prerequisite never clears a second one.
4. Read back the new graph and Project status. If the tracker and reality disagree, pause affected starts and reconcile them. GitHub assignments and Project updates are separate operations. Two chats signed into one account cannot use an assignee as a lock.

## Try the scheduler offline

The example below checks a manually supplied snapshot. It skips live GitHub and autonomy checks. Use `scripts/frontier.py` for actual dispatch.

Run this example from the repository root with Python 3.10 or newer.

```sh
python3 scripts/schedule.py scripts/examples/queue.json
```

```text
START export
START empty-list
WAIT round-trip (needs export)
```

An expense tracker splits `Market, East` into two columns. One session can fix the
CSV writer while a second improves the message on the empty expense list.
An import test needs a working export for a round trip. It also uses the same CSV
contract. Try a local copy of [the queue](../scripts/examples/queue.json). Mark `export`
as `landed` and `empty-list` as `active`. Run the command with the copy's path.
The last line becomes `START round-trip`.

The example uses a positive integer capacity, unique short IDs, explicit prerequisite IDs in `needs` and literal paths within one repository. Every row needs a path or resource. Use `held` for an external hold, `active` to reserve the scope, `queued` for a candidate and `landed` for a verified result. Invalid input or cycles produce no recommendations.
