# Record and release dependencies

A dispatcher needs both an address lookup and a way to save the selected address before testing the full delivery flow. Those two stories can run together. The end-to-end story waits for both.

## Plan the links

- `dev-epic-create` identifies which features need another feature's outcome. `dev-feature-create` does the same for individual stories. `dev-story-create` and `dev-bug-create` check for new prerequisites. When a bug blocks an existing story, the story waits for the bug. A shared feature alone creates no dependency between them. Show the proposed order and the evidence that will release each dependency in the [filing preview](creating-work.md).
- A GitHub sub-issue link says which work belongs together. A GitHub **Blocked by** link says what must finish first. A parent waiting for every child is already implicit in the hierarchy. Adding that as a blocking link would create a cycle.
- Put each prerequisite on the work that actually needs it. If an entire feature is blocked, its stories can stay in Backlog. [Scheduling](scheduling.md) and issue claims check the parent chain. Record a shared test device or overlapping edits as temporary reservations. Use board order for priorities.
- File or locate the approved issues and verify their real parent relationships. Check both repositories against the same product, including when they have identical issue numbers. If the product uses a [Project](boards.md), add the approved cards before setting dependencies. Keep pending work out of the launch queue until all links are verified.

## Connect two issues

Run from the team's AI OS checkout. Give the **waiting issue first**, followed by the issue it needs. These examples preview the two dependencies for the delivery test. The first prerequisite lives in the product's default issue repository and the other lives in a registered application repository.

```sh
python3 scripts/dependencies.py block '#23' '#21' --product dispatch
python3 scripts/dependencies.py block '#23' 'example/app#22' --product dispatch
```

For each approved link, repeat its command with `--apply`. The helper checks for cycles through prerequisites and parent relationships, adds the native GitHub link and sets the waiting card to **Blocked**. It verifies the result after writing. An existing link is reused. If the team has no connected board, the native link still holds the issue. Keep the reason on the issue in a short, audience-safe sentence.

## Release one prerequisite

The manager checks the actual integrated revision and any required validation, or reads the owner's recorded ruling. A closed issue alone proves none of these. Use `--verified` to confirm that check. Check for any separate hold before allowing a return to Backlog with `--resume`. Preview first, then add `--apply` for an authorized change.

```sh
python3 scripts/dependencies.py release '#23' '#21' --product dispatch --verified
python3 scripts/dependencies.py release '#23' 'example/app#22' --product dispatch --verified --resume
```

After the first release, the second link still holds #23. After the final release, `--resume` can move an open, unassigned **Blocked** card to **Backlog**. An assigned card stays with its owner. With a separate hold, omit `--resume` and explain what remains. Refresh the [work queue](scheduling.md) before launching anything.

## Recover a partial update

GitHub handles the relationship and Project status in separate requests. If either read or write fails, keep the issue URLs and pause affected starts. Check the native links, assignees and current status in GitHub before retrying. For an existing link missing its Blocked status, repeat the approved `block` command. If a removed link is already absent, `release` leaves the card alone. Confirm there are no remaining holds and use the [board procedure](boards.md#show-where-work-stands) for any necessary correction. Never refile a story to fix its status.
