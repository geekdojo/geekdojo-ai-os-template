"""Read a GitHub Project snapshot for the selected product or the first configured board."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from schedule import unique_object

LIMIT = 100
# Allow for gh's credential lock, token exchange and the request itself.
GH_TIMEOUT_SECONDS = 210
# Open Shipped issues stay visible for manual closeout. Only older boards have Done.
ITEMS = """query($owner: String!, $number: Int!) { repositoryOwner(login: $owner) { ... on ProjectV2Owner {
  projectV2(number: $number) { items(first: 100, query: "-is:closed -status:Dropped,Done") { totalCount nodes {
    content { type: __typename
      ... on DraftIssue { title }
      ... on Issue { number title state issueType { name } repository { nameWithOwner } assignees(first: 5) { nodes { login } } }
      ... on PullRequest { isDraft number title repository { nameWithOwner } } }
    status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
} } } } } }"""
OWNER = r"[A-Za-z0-9][A-Za-z0-9-]*"
PRODUCT = r"[A-Za-z0-9][A-Za-z0-9._-]*"
TRACKER = OWNER + r"/[A-Za-z0-9._-]+"
CONTROLS = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069\ud800-\udfff]")


# The refusals a person can do something about, by the name GitHub gives them. The plugin says the same.
NO_ANSWER = "gh got no answer from GitHub. Check that it is installed and signed in and that this session can go online."
USED_UP = "GitHub's hourly limit for this account is used up. It resets within the hour."
REFUSALS = {
    "RATE_LIMIT": USED_UP, "RATE_LIMITED": USED_UP,
    "INSUFFICIENT_SCOPES": "GitHub CLI has no access to Projects yet. The person signed in can run "
                           "gh auth refresh -h github.com -s project and approve it.",
    "NOT_FOUND": "This account cannot open that on GitHub. Check the owner and number in .ai-os/boards.json, then "
                 "ask the owner for access.",
}


def valid_number(value, minimum=1):
    # A project number must also be representable exactly by the plugin.
    return type(value) is int and minimum <= value <= 2**53 - 1


def validate(config):
    """Validate the whole board list, including entries other than the selected product."""
    if not isinstance(config, dict) or config.keys() != {"boards"} or not isinstance(config["boards"], list):
        raise ValueError("expected a boards array in .ai-os/boards.json")
    products = set()
    for board in config["boards"]:
        if not isinstance(board, dict) or board.keys() != {"product", "owner", "number", "tracker"}:
            raise ValueError("each board requires product, owner, number and tracker")
        for key, pattern in (("product", PRODUCT), ("owner", OWNER), ("tracker", TRACKER)):
            if not isinstance(board[key], str) or not re.fullmatch(pattern, board[key]):
                raise ValueError(f"invalid board {key}")
        if board["tracker"].split("/")[1] in (".", ".."):
            raise ValueError("invalid board tracker")
        if not valid_number(board["number"]):
            raise ValueError("expected a positive project number")
        if board["product"] in products:
            raise ValueError("duplicate board product")
        products.add(board["product"])
    return config["boards"]


def load(script):
    """Read the board list of the checkout that holds this script."""
    # Resolve the checkout root first so a linked .ai-os cannot select another project.
    script = Path(script).absolute()
    path = script.parents[1].resolve() / ".ai-os/boards.json"
    if script.is_symlink() or path.resolve() != path or not path.is_file():
        raise ValueError("missing or redirected board config")
    return validate(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object))


def graphql(query, **variables):
    """Send one request to github.com. Values travel as JSON and never as part of the command."""
    result = subprocess.run(["gh", "api", "graphql", "--input", "-"],
                            input=json.dumps({"query": query, "variables": variables}).encode(),
                            env={**os.environ, "GH_HOST": "github.com", "CLICOLOR_FORCE": "0", "NO_COLOR": "1"},
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, timeout=GH_TIMEOUT_SECONDS)
    answer = json.loads(result.stdout, object_pairs_hook=unique_object)
    if isinstance(answer, dict) and answer.get("errors"):
        raise subprocess.CalledProcessError(1, "gh", result.stdout)
    return answer["data"]


def refusal(error):
    """Name a refusal that someone can act on. Never repeat the answer itself."""
    if isinstance(error, subprocess.TimeoutExpired):
        return (f"gh got no answer from GitHub within {GH_TIMEOUT_SECONDS} seconds. "
                "Check your connection and run gh auth status privately.")
    answer = getattr(error, "stdout", None)
    if not answer:
        return NO_ANSWER
    try:
        kinds = [one["type"] for one in json.loads(answer)["errors"]]
    except (KeyError, TypeError, ValueError):
        return None
    return next((REFUSALS[kind] for kind in kinds if kind in REFUSALS), None)


def display(value, fallback):
    """Titles and custom field values may contain terminal controls or line breaks."""
    line = CONTROLS.sub(" ", value).strip() if isinstance(value, str) else ""
    return line[:159] + "…" if len(line) > 160 else line or fallback


def row(item):
    item = item if isinstance(item, dict) else {}
    content = item.get("content")
    content = content if isinstance(content, dict) else {}
    if content.get("type") == "PullRequest" and content.get("isDraft") is not False:
        return None
    repo, status = content.get("repository"), item.get("status")
    repo = display(repo.get("nameWithOwner") if isinstance(repo, dict) else None, "")
    status = status.get("name") if isinstance(status, dict) else None
    if repo and valid_number(content.get("number")):
        ref = f"{repo}#{content['number']}"
    else:
        ref = "Draft" if content.get("type") == "DraftIssue" else "No issue reference"
    people = content.get("assignees")
    people = people.get("nodes") if isinstance(people, dict) else None
    people = [display(one.get("login"), "") for one in people if isinstance(one, dict)] if isinstance(people, list) else []
    return " · ".join(filter(None, (ref, display(content.get("title"), "Untitled"), display(status, "No status"),
                                    ", ".join(filter(None, people)))))


def snapshot(board):
    try:
        data = graphql(ITEMS, owner=board["owner"], number=board["number"])["repositoryOwner"]["projectV2"]["items"]
        items = data["nodes"]
    except (KeyError, TypeError) as error:
        raise ValueError("expected project items") from error
    if not isinstance(items, list):
        raise ValueError("expected an items array")
    if not valid_number(data.get("totalCount"), minimum=len(items)):
        raise ValueError("invalid project count")
    page = items[:LIMIT]
    rows = [line for item in page if (line := row(item)) is not None]
    return rows, len(page), data["totalCount"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", nargs="?", help="product slug in .ai-os/boards.json")
    args = parser.parse_args(argv)
    try:
        boards = load(__file__)
    except (OSError, ValueError, RuntimeError):
        print("Check .ai-os/boards.json, or ask your assistant to connect a GitHub Project.", file=sys.stderr)
        return 1
    if not boards:
        print("No board configured. Ask your assistant to connect a GitHub Project.", file=sys.stderr)
        return 1
    choices = ", ".join(b["product"] for b in boards)
    product = (args.product or "").strip() or boards[0]["product"]
    board = next((b for b in boards if b["product"] == product), None)
    if board is None:
        print(f"That product has no board here. Choose one of {choices}.", file=sys.stderr)
        return 1
    try:
        rows, checked, total = snapshot(board)
    except (OSError, subprocess.SubprocessError) as error:
        print("No current snapshot.", refusal(error) or "GitHub's hourly limit may be used up, so try again later. If "
              "it still fails, check that gh is installed, signed in and allowed to read this project.", file=sys.stderr)
        return 1
    except (ValueError, RecursionError):
        print("Unexpected project data. Check the owner in .ai-os/boards.json and the GitHub CLI version, then try again.",
              file=sys.stderr)
        return 1

    print(f"{product} · {board['owner']} project {board['number']} · {board['tracker']}")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    more = f" Products — {choices}" if len(boards) > 1 else ""
    # GitHub counts all matches. We only know how many are visible on the page we read.
    if checked == total:
        count = f"Showing {len(rows)} of {len(rows)} open items in project order."
    else:
        count = f"Showing {len(rows)} open items in project order. Checked the first {checked} of {total} project entries."
    print(f"{count} Snapshot from {stamp}. Run python3 scripts/boards.py {product} to refresh.{more}")
    for line in rows:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
