"""Give a board the eight states, claim an issue before planning it or move it to its next state."""

import argparse
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from boards import TRACKER, graphql, load, refusal
from verify import active, board_field, records, repositories

# The brain index says what each state needs. Keep the two in step.
STATES = (
    ("Backlog", "GRAY", "Agreed and free to pick up. Nobody is on it."),
    ("In progress", "YELLOW", "Someone is working on it right now."),
    ("Blocked", "RED", "Something outside the work holds it up. The issue says what."),
    ("Built", "BLUE", "Integrated. Not yet shown working where it runs."),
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
  id number state url title issueType { name } repository { nameWithOwner }
  assignees(first: 20) { nodes { login } } parent { url }
  blockedBy(first: 100) { totalCount nodes { url } }
  subIssues(first: 100) { totalCount nodes { url } } REOPENED PLACES } } }"""
REOPENED = """reopened: timelineItems(last: 1, itemTypes: [REOPENED_EVENT]) {
    nodes { ... on ReopenedEvent { createdAt } } }"""
PLACES = """projectItems(first: 50) { totalCount nodes { id isArchived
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


def issue_ref(ref):
    """A bare number after # belongs to a product's default issue repository."""
    match = (re.fullmatch(rf"https://github\.com/({TRACKER})/issues/([1-9][0-9]*)/?", ref, re.ASCII | re.I)
             or re.fullmatch(rf"({TRACKER}|[A-Za-z0-9._-]+)?#([1-9][0-9]*)", ref))
    if not match or (match[1] or "").split("/")[-1] in (".", ".."):
        raise Stop("Use '#12', 'repo#12', 'OWNER/REPO#12' or a full GitHub issue URL.")
    return (match[1] or "").casefold(), match[2]


def resolve(ref, boards, product):
    """Resolve against the indexed product map, independently of Project access."""
    name, number = issue_ref(ref)
    root = Path(__file__).absolute().parents[1].resolve()
    matches = []
    try:
        for path in sorted(records(active(root, "programs.md"), "products")):
            slug = Path(path).stem
            if product is not None and product != slug:
                continue
            brief = active(root, path)
            default, _, repos = repositories(brief)
            if default is None:
                raise Stop(f"Give {slug} a default Issue tracker in its brief.")
            for repo in repos:
                if (not name and repo == default) or name == repo or name == repo.split("/")[1]:
                    matches.append((slug, brief, default, repo))
    except (ValueError, OSError, RuntimeError) as error:
        raise Stop(f"Check the brain's program and product tree. {error}") from error
    if not matches:
        raise Stop(f"No registered product matches {ref} in this scope. Check the product and repository "
                   "with the owner before changing anything.")
    if len(matches) > 1:
        raise Stop("More than one product or repository matches. Specify --product SLUG and OWNER/REPO#NUMBER.")
    slug, brief, default, repo = matches[0]
    board = next((entry for entry in boards if entry["product"] == slug), None)
    if board:
        project = rf"https://github\.com/(users|orgs)/{re.escape(board['owner'])}/projects/{board['number']}/?"
        if board["tracker"].casefold() != default or not board_field(brief, "GitHub Project", project):
            raise Stop(f"The {slug} brief and .ai-os/boards.json disagree. Check the Project and default repository.")
    return f"https://github.com/{repo}/issues/{number}", board


def complete(connection, name):
    nodes = connection["nodes"]
    if len(nodes) != connection["totalCount"] or not all(nodes):
        raise Stop(f"Incomplete {name} from GitHub. Check visibility and page limits before continuing.")
    return nodes


def issue_url(node):
    url = node["url"].lower()
    repo, number = issue_ref(url)
    if url != f"https://github.com/{repo}/issues/{number}":
        raise Stop("GitHub returned an unexpected issue link.")
    return url


def find(ref, boards, product=None, *, include_reopens=False):
    """Confirm the live issue still matches the request and select only its product's Project."""
    url, board = resolve(ref, boards, product)
    # Reading a Project needs a permission of its own. A team without a board may never have given it.
    query = ISSUE.replace("REOPENED", REOPENED if include_reopens else "")
    data = graphql(query.replace("PLACES", PLACES if boards else ""), url=url)
    me, issue = data["viewer"], data["resource"]
    # GitHub finds a pull request under an issue's address too.
    if not issue or "/pull/" in issue["url"]:
        raise Stop("That address is not an issue this account can read.")
    actual = f"https://github.com/{issue['repository']['nameWithOwner']}/issues/{issue['number']}"
    if actual.lower() != url or issue["url"].lower() != url:
        raise Stop("GitHub returned a different issue. Check the repository and number before claiming or moving it.")
    issue["name"] = f"{issue['repository']['nameWithOwner']}#{issue['number']}"
    issue["blockers"] = [issue_url(node) for node in complete(issue["blockedBy"], "blockers")]
    issue["children"] = [issue_url(node) for node in complete(issue["subIssues"], "sub-issues")]
    issue["parent_url"] = issue_url(issue["parent"]) if issue["parent"] is not None else None
    native = (issue["issueType"] or {}).get("name", "").casefold()
    label = re.match(r"^\[(Epic|Feature|Story|Bug|Decision)\]", issue["title"].strip(), re.I)
    prefix = label[1].casefold() if label else ""
    # Match the board. A generic Task can use a prefix, but two recognized types must agree.
    if prefix and native in {"epic", "feature", "story", "bug", "decision"} and native != prefix:
        raise Stop(f"{issue['name']} has conflicting issue type and title. Check the classification.")
    issue["kind"] = prefix or native
    if issue["kind"] in ("story", "bug") and issue["children"]:
        raise Stop(f"{issue['name']} is a {issue['kind']}. A story or bug cannot be a parent. Check its sub-issues.")
    issue["configured"] = bool(board)
    people = [person["login"] for person in issue["assignees"]["nodes"]]
    issue["mine"], issue["others"] = me["login"] in people, [login for login in people if login != me["login"]]
    # Two products may share one repository. An explicit product must not make
    # the other product's work look like an unclaimed issue without a board.
    elsewhere = set()
    places = []
    for item in complete(issue["projectItems"], "project memberships") if boards else []:
        project = item["project"]
        owner = (project["owner"].get("login") or "").casefold()
        matches = [entry for entry in boards
                   if entry["owner"].casefold() == owner and entry["number"] == project["number"]]
        if board not in matches:
            elsewhere.update(entry["product"] for entry in matches)
            continue
        if item["isArchived"]:
            raise Stop(f"{issue['name']} is archived on the {board['product']} board. Restore it there first.")
        places.append(item | {"product": board["product"]})
    if elsewhere and not places:
        raise Stop(f"{issue['name']} is on another product's board ({', '.join(sorted(elsewhere))}). "
                   "Confirm the product before claiming or moving it.")
    return me, issue, places


def moves(places, state):
    """Look up every column before anything is sent, so that a missing one changes nothing."""
    changes = []
    for place in places:
        field = place["project"]["field"]
        option = next((o["id"] for o in field["options"] if o["name"].casefold() == state.casefold()), None)
        if not option:
            raise Stop(f"The {place['product']} board has no {state} column. "
                       f"With the owner's approval run python3 scripts/states.py setup {place['product']}.")
        changes.append({"project": place["project"]["id"], "item": place["id"], "field": field["id"], "option": option})
    return changes


def check_work_parent(child, parent):
    """A story or bug can stand alone or belong to a feature, including one with a generic GitHub type."""
    if parent["kind"] in ("story", "bug"):
        raise Stop(f"{parent['name']} cannot be a parent. Check the issue hierarchy.")
    if child["kind"] in ("story", "bug"):
        if parent["kind"] in ("epic", "decision"):
            raise Stop(f"Check {child['name']}. A story or bug belongs under a feature or stands alone.")
        if parent["children"].count(child["url"].lower()) != 1:
            raise Stop("Parent and child links disagree. Refresh the issue tree.")


def blocker_reason(issue, lookup):
    """A Backlog card can still have a blocked ancestor. Never infer a release from closure."""
    seen = set()
    while True:
        name = issue["name"]
        if name in seen:
            raise Stop("Circular parent links. Check the GitHub issue hierarchy.")
        seen.add(name)
        if issue["blockers"]:
            refs = ("#".join(issue_ref(url)) for url in issue["blockers"])
            return f"{name} needs {', '.join(refs)}. Verify the evidence and release the dependency first."
        if issue["kind"] == "decision":
            return f"{name} needs an owner decision."
        if not issue["parent_url"]:
            return None
        parent, places = lookup(issue["parent_url"])
        check_work_parent(issue, parent)
        issue = parent
        if issue["state"] != "OPEN":
            return f"Parent {issue['name']} is closed. Check the scope with the owner."
        if issue["configured"] and not places:
            return f"Cannot verify parent {issue['name']} on the product board."
        for place in places:
            status = (place["status"] or {}).get("name", "unknown")
            if status.casefold() not in ("backlog", *FIRST, "in progress"):
                return f"Parent {issue['name']} is {status}."


def check_start(issue, boards, product):
    reason = blocker_reason(issue, lambda url: find(url, boards, product)[1:])
    if reason:
        raise Stop(reason)


def claim(ref, boards, product=None, *, expect=None):
    me, issue, places = find(ref, boards, product)
    name = issue["name"]
    if expect and issue["kind"] != expect:
        raise Stop(f"{name} does not match dev-{expect}. Check the issue type and title before claiming.")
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
    check_start(issue, boards, product)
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
    # Assignment and a Project move are separate GitHub calls. An intervening
    # blocker or a changed parent must win over the now-stale Backlog read.
    try:
        viewer, latest, fresh = find(ref, boards, product)
        if (viewer != me or latest["id"] != issue["id"] or latest["state"] != "OPEN"
                or not latest["mine"] or latest["others"] or latest["parent_url"] != issue["parent_url"]
                or latest["kind"] != issue["kind"] or fresh != places):
            raise Stop(f"{name} changed during assignment.")
        check_start(latest, boards, product)
    except Stop as error:
        raise Stop(f"{error} Assignment may have succeeded. Check the assignees before resuming.") from error
    for change in changes:
        graphql(MOVE, **change)
    if not places:
        return f"{name} is assigned to {me['login']}. No configured board that this account can open shows it."
    return f"{name} is In progress and assigned to {me['login']}."


def put(ref, state, boards, product=None):
    me, issue, places = find(ref, boards, product)
    name, back = issue["name"], state == "Backlog"
    if back and issue["others"]:
        raise Stop(f"{name} belongs to {', '.join(issue['others'])}, so it is not free. If the owner wants it back, "
                   "take that name off as process/boards.md shows.")
    if back and issue["state"] != "OPEN":
        raise Stop(f"{name} is closed, so nobody can pick it up. Reopen it on GitHub first.")
    if not issue["configured"] and not back:
        raise Stop(f"No board is configured, so no state can be set. Say it on {name} in a comment instead.")
    if not places and not back:
        raise Stop(f"{name} is on no board listed in .ai-os/boards.json that this account can open. "
                   "Add it as process/boards.md shows.")
    if state == "In progress":
        check_start(issue, boards, product)
    if back and issue["blockers"]:
        raise Stop(f"{name} has open dependency links. Use dependencies.py to reconcile them first.")
    for change in moves(places, state):
        graphql(MOVE, **change)
    if not back:
        return f"{name} is {state}." + (f" It belongs to {', '.join(issue['others'])}." if issue["others"] else "")
    graphql(UNASSIGN, issue=issue["id"], people=[me["id"]])
    if issue["configured"] and not places:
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
    for command, help_text in (("claim", "assign a free issue to this account and mark it In progress"),
                               ("set", "move an issue to another state")):
        one = commands.add_parser(command, help=help_text)
        one.add_argument("issue", help="'#12', 'repo#12', 'OWNER/REPO#12' or a GitHub issue URL")
        one.add_argument("--product", help="product slug from the brain, required for ambiguous references")
        if command == "claim":
            one.add_argument("--expect", choices=("story", "bug", "feature", "epic"),
                             help="require the work type selected by the development skill")
        else:
            one.add_argument("state", type=named_state, help=", ".join(NAMES.values()))
    args = parser.parse_args(argv)
    try:
        boards = load(__file__)
        if args.command == "claim":
            message = claim(args.issue, boards, args.product, expect=args.expect)
        elif args.command == "set":
            message = put(args.issue, args.state, boards, args.product)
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
