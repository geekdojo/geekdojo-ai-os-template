"""Give a board the eight states, claim an issue before planning it or move it to its next state."""

import argparse
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from boards import graphql, load, refusal

# The brain index says what each state needs. Keep the two in step.
STATES = (
    ("Backlog", "GRAY", "Agreed and free to pick up. Nobody is on it."),
    ("In progress", "YELLOW", "Someone is working on it right now."),
    ("Blocked", "RED", "Something outside the work holds it up. The issue says what."),
    ("Built", "BLUE", "Merged. Not yet shown working where it runs."),
    ("Validated", "PURPLE", "Shown working where it runs."),
    ("Accepted", "GREEN", "The owner signed it off."),
    ("Shipped", "GREEN", "In a release its users have."),
    ("Dropped", "GRAY", "Not doing it. The issue says why."),
)
NAMES = {name.casefold(): name for name, _, _ in STATES}
# GitHub's own first column. Work there is free too.
FIRST = ("todo", "to do")
PARTLY = "Part of the change may have gone through, so look at GitHub before you try again."

BOARD = """query($owner: String!, $number: Int!) { repositoryOwner(login: $owner) { ... on ProjectV2Owner {
  projectV2(number: $number) { items(archivedStates: [ARCHIVED, NOT_ARCHIVED]) { totalCount }
    field(name: "Status") { ... on ProjectV2SingleSelectField {
    id options { id name color description } } } } } } }"""
COLUMNS = """mutation($field: ID!, $options: [ProjectV2SingleSelectFieldOptionInput!]) {
  updateProjectV2Field(input: {fieldId: $field, singleSelectOptions: $options}) {
    projectV2Field { ... on ProjectV2SingleSelectField { options { name } } } } }"""
ISSUE = """query($url: URI!) { viewer { id login } resource(url: $url) { ... on Issue {
  id number state url repository { nameWithOwner } assignees(first: 20) { nodes { login } } PLACES } } }"""
PLACES = """projectItems(first: 50) { nodes { id isArchived
    project { id number owner { ... on User { login } ... on Organization { login } }
      field(name: "Status") { ... on ProjectV2SingleSelectField { id options { id name } } } }
    status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name updatedAt } } } }"""
MOVE = """mutation($project: ID!, $item: ID!, $field: ID!, $option: String!) { updateProjectV2ItemFieldValue(
  input: {projectId: $project, itemId: $item, fieldId: $field, value: {singleSelectOptionId: $option}}) {
    projectV2Item { id } } }"""
ASSIGN = """mutation($issue: ID!, $people: [ID!]!) {
  addAssigneesToAssignable(input: {assignableId: $issue, assigneeIds: $people}) {
    assignable { assignees(first: 20) { nodes { login } } } } }"""
UNASSIGN = """mutation($issue: ID!, $people: [ID!]!) {
  removeAssigneesFromAssignable(input: {assignableId: $issue, assigneeIds: $people}) { clientMutationId } }"""


class Stop(Exception):
    """A reason to leave everything as it is, worded for the person asking."""


def columns(current, in_use):
    """Keep the id of every column that lives on. GitHub clears the items of any other column."""
    left = list(current)

    def take(*names):
        found = next((option for option in left if option["name"].casefold() in names), None)
        if found:
            left.remove(found)
        return found

    result = []
    for name, color, description in STATES:
        # Todo means the same as Backlog. Done does not mean Shipped.
        old = take(name.casefold()) or (take(*FIRST) if name == "Backlog" else None)
        result.append({"name": name, "color": color, "description": description} | ({"id": old["id"]} if old else {}))
    return result + (left if in_use else [])


def setup(board):
    project = graphql(BOARD, owner=board["owner"], number=board["number"])["repositoryOwner"]["projectV2"]
    field = project["field"]
    wanted = columns(field["options"], project["items"]["totalCount"] > 0)
    saved = graphql(COLUMNS, field=field["id"], options=wanted)["updateProjectV2Field"]["projectV2Field"]["options"]
    names = [option["name"] for option in saved]
    if names != [option["name"] for option in wanted]:
        raise Stop(f"GitHub saved {', '.join(names)}. Check the Status field of this project.")
    extra = names[len(STATES):]
    kept = f" Kept {', '.join(extra)}, because this board already holds items." if extra else ""
    if any(re.search(r"\bdone\b", name.casefold()) for name in extra):
        kept += (" If GitHub still moves closed issues to Done, ask the owner to turn off Item closed "
                 "under Workflows in the Project's menu.")
    return f"{board['product']} now uses {', '.join(names[:len(STATES)])}.{kept}"


def find(url, boards):
    """Read an issue, who has it and the places it has on the configured boards."""
    if not url.startswith("https://github.com/"):
        raise Stop("Give the full address of the issue, starting with https://github.com/.")
    # Reading a Project needs a permission of its own. A team without a board may never have given it.
    data = graphql(ISSUE.replace("PLACES", PLACES if boards else ""), url=url)
    me, issue = data["viewer"], data["resource"]
    # GitHub finds a pull request under an issue's address too.
    if not issue or "/pull/" in issue["url"]:
        raise Stop("That address is not an issue this account can read.")
    issue["name"] = f"{issue['repository']['nameWithOwner']}#{issue['number']}"
    people = [person["login"] for person in issue["assignees"]["nodes"]]
    issue["mine"], issue["others"] = me["login"] in people, [login for login in people if login != me["login"]]
    known = {(board["owner"].casefold(), board["number"]): board["product"] for board in boards}
    places = []
    for item in issue["projectItems"]["nodes"] if boards else []:
        project = item["project"]
        product = known.get(((project["owner"].get("login") or "").casefold(), project["number"]))
        if product and item["isArchived"]:
            raise Stop(f"{issue['name']} is archived on the {product} board. Restore it there first.")
        if product:
            places.append(item | {"product": product})
    return me, issue, places


def moves(places, state):
    """Look up every column before anything is sent, so that a missing one changes nothing."""
    changes = []
    for place in places:
        field = place["project"]["field"]
        option = next((o["id"] for o in field["options"] if o["name"].casefold() == state.casefold()), None)
        if not option:
            raise Stop(f"The {place['product']} board has no {state} column. "
                       f"With the owner's approval run python3 .ai-os/states.py setup {place['product']}.")
        changes.append({"project": place["project"]["id"], "item": place["id"], "field": field["id"], "option": option})
    return changes


def claim(url, boards):
    me, issue, places = find(url, boards)
    name = issue["name"]
    if issue["state"] != "OPEN":
        raise Stop(f"{name} is closed. If the owner wants it done after all, reopen it on GitHub, set it to Backlog "
                   "and claim it again.")
    if issue["others"]:
        raise Stop(f"{name} belongs to {', '.join(issue['others'])}. Ask the owner before taking it over.")
    for place in places:
        status = place["status"]
        if status and status["name"].casefold() not in (*NAMES, *FIRST):
            raise Stop(f"{name} is in {status['name']} on the {place['product']} board, which is not one of the eight "
                       "states. Ask the owner whether it is free. If it is, set it to Backlog and claim it again.")
        if status and status["name"].casefold() not in ("backlog", *FIRST):
            since = status["updatedAt"][:16].replace("T", " ")
            holder = f"assigned to {me['login']}" if issue["mine"] else "assigned to nobody"
            raise Stop(f"{name} is not free. It has been {status['name']} on the {place['product']} board since "
                       f"{since} UTC, {holder}. Another chat may be working on it. Go on only if the owner or the "
                       "person it is assigned to says so.")
    if issue["mine"] and not places:
        raise Stop(f"{name} is not free. It is already assigned to {me['login']}, and no configured board shows its "
                   "state. Another chat may be working on it. Go on only if the owner or the person it is assigned "
                   "to says so.")
    changes = moves(places, "In progress")
    people = graphql(ASSIGN, issue=issue["id"], people=[me["id"]])["addAssigneesToAssignable"]["assignable"]
    people = [person["login"] for person in people["assignees"]["nodes"]]
    others = [login for login in people if login != me["login"]]
    if others:
        if not issue["mine"]:
            graphql(UNASSIGN, issue=issue["id"], people=[me["id"]])
        raise Stop(f"{name} went to {', '.join(others)} a moment ago. Pick another one.")
    if me["login"] not in people:
        raise Stop(f"GitHub did not assign {name} to {me['login']}. Check that this account may be assigned there.")
    for change in changes:
        graphql(MOVE, **change)
    if not places:
        return f"{name} is assigned to {me['login']}. No configured board that this account can open shows it."
    return f"{name} is In progress and assigned to {me['login']}."


def put(url, state, boards):
    me, issue, places = find(url, boards)
    name, back = issue["name"], state == "Backlog"
    if back and issue["others"]:
        raise Stop(f"{name} belongs to {', '.join(issue['others'])}, so it is not free. If the owner wants it back, "
                   "take that name off as .ai-os/boards.md shows.")
    if back and issue["state"] != "OPEN":
        raise Stop(f"{name} is closed, so nobody can pick it up. Reopen it on GitHub first.")
    if not boards and not back:
        raise Stop(f"No board is configured, so no state can be set. Say it on {name} in a comment instead.")
    if not places and not back:
        raise Stop(f"{name} is on no board listed in .ai-os/boards.json that this account can open. "
                   "Add it as .ai-os/boards.md shows.")
    for change in moves(places, state):
        graphql(MOVE, **change)
    if not back:
        return f"{name} is {state}." + (f" It belongs to {', '.join(issue['others'])}." if issue["others"] else "")
    graphql(UNASSIGN, issue=issue["id"], people=[me["id"]])
    if boards and not places:
        return f"{name} is no longer assigned to {me['login']}. No configured board that this account can open shows it."
    return (f"{name} is {'back in Backlog and ' if places else ''}free to pick up."
            + (" Say on it why you stopped and which branch holds unfinished work, if any." if issue["mine"] else ""))


def named_state(value):
    if value.casefold() not in NAMES:
        raise argparse.ArgumentTypeError("choose one of " + ", ".join(NAMES.values()))
    return NAMES[value.casefold()]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("setup", help="give a product's board the eight states")
    one.add_argument("product", help="product slug in .ai-os/boards.json")
    one = commands.add_parser("claim", help="assign a free issue to this account and mark it In progress")
    one.add_argument("issue", help="full GitHub issue URL")
    one = commands.add_parser("set", help="move an issue to another state")
    one.add_argument("issue", help="full GitHub issue URL")
    one.add_argument("state", type=named_state, help=", ".join(NAMES.values()))
    args = parser.parse_args(argv)
    try:
        boards = load(__file__)
        if args.command == "claim":
            message = claim(args.issue, boards)
        elif args.command == "set":
            message = put(args.issue, args.state, boards)
        else:
            board = next((b for b in boards if b["product"] == args.product), None)
            if not board:
                raise Stop(f"{args.product} is not in .ai-os/boards.json. Connect its board first.")
            message = setup(board)
    except Stop as reason:
        print(reason, file=sys.stderr)
        return 1
    except (OSError, subprocess.SubprocessError) as error:
        print(refusal(error) or "GitHub did not accept that. Its hourly limit may be used up, or this account may not "
              "be allowed to change the project or the issue. Check that gh is signed in.", PARTLY, file=sys.stderr)
        return 1
    except (ValueError, KeyError, TypeError, AttributeError):
        print("Unexpected answer. Check .ai-os/boards.json and the project's Status field.", PARTLY, file=sys.stderr)
        return 1
    print(message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
