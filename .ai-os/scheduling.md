# Which sessions can start together?

Run this example from the repository root with Python 3.10 or newer.

```sh
python3 .ai-os/schedule.py .ai-os/examples/queue.json
```

```text
START export
START empty-list
WAIT round-trip (needs export)
```

An expense tracker splits `Market, East` into two columns. One session can fix the
CSV writer while a second improves the message on the empty expense list.
An import test needs a working export for a round trip. It also uses the same CSV
contract. Try a local copy of [the queue](examples/queue.json). Mark `export`
as `landed` and `empty-list` as `active`. Run the command with the copy's path.
The last line becomes `START round-trip`.

## Make a snapshot

Have one manager refresh the queue from the tracker and active sessions before
each wave. Keep this temporary file outside the repository. Include every
competing session, even if another manager owns it. At epic level, reserve the
union of each feature's claims. Within a feature, schedule its issues within that
reservation and the remaining team budget. Pause if an issue needs wider scope.

Use exactly two top-level fields. Set `capacity` to a positive integer counting
concurrent child sessions, including active ones. Set `items` to a nonempty
array in priority order. Put the most useful unblocker first when priorities tie.
Every item needs these five fields.

| Field | Meaning |
| --- | --- |
| `id` | Unique short name such as `issue-21`. |
| `state` | `queued` for eligible work, `held` for an external blocker or decision, `active` for a claimed slot, `landed` for a verified integration. |
| `needs` | Array of prerequisite IDs in this snapshot. All must be landed. Use `[]` for independent work. |
| `paths` | Array of literal repository-relative files or directories. Use forward slashes and no globs, aliases, parent traversal or trailing slashes. Use `.` for exclusive access to the tree. |
| `resources` | Array of shared names such as `contract:expense-csv`, `db:test` or `device:tablet`. Use the same name for every user of a resource. |

IDs and resource names start with a lowercase ASCII letter or digit and use only
those characters plus `.`, `_`, `:` and `-`. Declare at least one path or resource.
Include generated files, package boundaries and shared services. Paths compare
case-insensitively by component. A directory reserves all descendants. The
scheduler has no access to implicit dependencies, symlink targets or live locks.

## Act on the results

1. Resolve invalid input first. Exit code 2 means no recommendations. Check for
   cycles, unknown IDs, overlapping active owners and inconsistent states.
2. On exit code 0, read every line. `ACTIVE` sessions hold their claims, including
   sessions paused for review. `LANDED` frees claims. `WAIT` gives a reason.
   `held` uses no slot, so only use it once any previous owner has stopped and
   released the scope. An unresolved blocker never counts as landed.
3. Treat `START` as a proposal. The command only reads the supplied file. It
   cannot grant permission or reserve work. Confirm the human's scope, recheck
   ownership and mark it `active` before dispatching each child to its own
   session and worktree. The child claims its issue on the board as its first
   step. Retain the human plan gate before implementation.
4. On a report or scope change, check the integration commit and applicable
   evidence against the tracker. Verify the release still works between
   features. Rebuild the snapshot. If the evidence is missing, keep dependents
   waiting. Never infer a landing from a timer, closed ticket or green draft.
