"""Preview or apply a verified issue dependency and its Project status."""

import argparse
from graphlib import CycleError, TopologicalSorter
import subprocess
import sys

sys.dont_write_bytecode = True
from boards import graphql, load, refusal
from states import FIRST, MOVE, PARTLY, Stop, check_work_parent, find, moves

ADD = """mutation($issue: ID!, $blocker: ID!) {
  addBlockedBy(input: {issueId: $issue, blockingIssueId: $blocker}) { clientMutationId } }"""
REMOVE = """mutation($issue: ID!, $blocker: ID!) {
  removeBlockedBy(input: {issueId: $issue, blockingIssueId: $blocker}) { clientMutationId } }"""


def check_cycles(roots, get_issue):
    """Starting needs parent start and blocker finishes. Finishing also needs each child."""
    pending = [(url, "finish") for url in roots]
    graph = {}
    while pending:
        node = url, phase = pending.pop()
        if node in graph:
            continue
        issue = get_issue(url)
        if phase == "start":
            needs = [(other, "finish") for other in issue["blockers"]]
            if issue["parent_url"]:
                check_work_parent(issue, get_issue(issue["parent_url"]))
                needs.append((issue["parent_url"], "start"))
        else:
            needs = [(url, "start"), *((child, "finish") for child in issue["children"])]
        graph[node] = needs
        pending.extend(needs)
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        path = " → ".join(f"{get_issue(url)['name']} {phase}" for url, phase in error.args[1])
        raise Stop(f"Dependency cycle. Change the plan before linking or starting work. {path}") from error


def card(issue, places):
    if issue["configured"] and len(places) != 1:
        raise Stop(f"Confirm {issue['name']} is on the selected Project before changing its dependencies.")
    if not places:
        return None
    return (places[0]["status"] or {}).get("name", "")


def target(issue, places, adding, resume, remaining):
    status = card(issue, places)
    if status is None or issue["state"] != "OPEN":
        return None
    if adding or remaining:
        if status.casefold() in ("", "backlog", *FIRST):
            return "Blocked"
        if adding and status.casefold() != "blocked":
            raise Stop(f"{issue['name']} is {status}. Resolve its current work before adding a blocker.")
    elif resume and status.casefold() == "blocked" and not issue["mine"] and not issue["others"]:
        return "Backlog"
    return None


def change(args, write):
    boards = load(__file__)

    def read(ref):
        _, issue, places = find(ref, boards, args.product)
        return issue, places

    dependent, places = read(args.dependent)
    blocker, _ = read(args.prerequisite)
    name = dependent["name"]
    url, other = dependent["url"].lower(), blocker["url"].lower()
    adding = args.action == "block"
    if url == other:
        raise Stop("An issue cannot block itself.")
    if adding:
        if dependent["state"] != "OPEN" or blocker["state"] != "OPEN":
            raise Stop("Check both issues. Only open work can receive a new dependency.")
        cache = {url: dependent | {"blockers": set(dependent["blockers"]) | {other}}, other: blocker}

        def get_issue(key):
            if key not in cache:
                cache[key] = read(key)[0]
            return cache[key]

        check_cycles([url], get_issue)
        # Re-read before writing if checking a large graph took time.
        if args.apply:
            current, places = read(url)
            if current != dependent:
                raise Stop(f"{name} changed during the dependency check. Review it again.")
    linked = other in dependent["blockers"]
    if not adding and not linked:
        return f"{name} has no link to {blocker['name']}. No changes. Check any remaining hold separately."
    remaining = set(dependent["blockers"]) - {other}
    desired = target(dependent, places, adding, args.resume, remaining)
    if desired:
        moves(places, desired)  # Check the board options before changing an issue.
    action = "waits for" if adding else "no longer waits for"
    result = f"{name} {action} {blocker['name']}."
    if not args.apply:
        return f"Preview only. {result} " + (f"Set {desired}." if desired else "Leave status unchanged.")

    if linked != adding:
        write(ADD if adding else REMOVE, issue=dependent["id"], blocker=blocker["id"])
        original_places = places
        updated, places = read(url)
        if updated["id"] != dependent["id"] or (other in updated["blockers"]) != adding:
            raise Stop(f"Could not verify the dependency on {name}.")
        if (places != original_places or updated["state"] != dependent["state"]
                or updated["mine"] != dependent["mine"] or updated["others"] != dependent["others"]):
            raise Stop(f"{name} changed while linking. Check the card and assignees.")
        # A concurrently added blocker must never get cleared by this release.
        desired = target(updated, places, adding, args.resume, updated["blockers"])
        dependent = updated
    if desired:
        for move in moves(places, desired):
            write(MOVE, **move)
        updated, places = read(url)
        if (updated["id"] != dependent["id"] or card(updated, places) != desired
                or (other in updated["blockers"]) != adding or updated["state"] != "OPEN"
                or (desired == "Backlog" and (updated["blockers"] or updated["mine"] or updated["others"]))):
            raise Stop(f"Could not verify {name} and its Project status. Check both before scheduling.")
        dependent = updated
    status = card(dependent, places)
    count = len(dependent["blockers"])
    left = "One direct blocker remains." if count == 1 else f"{count} direct blockers remain."
    return f"{result} {left} Project status is {status or 'unset'}."


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("block", "release"))
    parser.add_argument("dependent", help="issue waiting for something")
    parser.add_argument("prerequisite", help="issue it waits for")
    parser.add_argument("--product", required=True, help="product slug in the brain")
    parser.add_argument("--apply", action="store_true", help="write approved changes to GitHub")
    parser.add_argument("--verified", action="store_true", help="release only after verifying prerequisite evidence")
    parser.add_argument("--resume", action="store_true", help="confirm no unrelated hold before returning to Backlog")
    args = parser.parse_args(argv)
    attempted = False

    def write(query, **values):
        nonlocal attempted
        attempted = True
        graphql(query, **values)

    try:
        if args.action == "block" and (args.verified or args.resume):
            raise Stop("Use --verified and --resume only with release.")
        if args.action == "release" and args.apply and not args.verified:
            raise Stop("Check integration, required validation or the owner's decision first. Then use --verified.")
        message = change(args, write)
    except (Stop, OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError) as error:
        if isinstance(error, Stop):
            reason = str(error)
        elif isinstance(error, (OSError, subprocess.SubprocessError)):
            reason = refusal(error) or "GitHub did not accept the dependency or Project request."
        else:
            reason = "Check the brain, board settings and GitHub response."
        print(reason, PARTLY if attempted else "No changes.", file=sys.stderr)
        return 1
    print(message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
