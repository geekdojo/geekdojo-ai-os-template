"""Inspect current GitHub work for an explicitly requested closeout. Read only."""

import argparse
from datetime import datetime
import subprocess
import sys

sys.dont_write_bytecode = True
import boards
import frontier
import states


# Generic GitHub issue types take their role from the requested hierarchy.
ROLES = {"epic": "epic", "feature": "feature", "story": "issue", "bug": "issue", "decision": "issue"}


def ancestor_holds(tree):
    """A narrow request can still be blocked above its root."""
    url = tree.root
    while parent := tree.lookup(url)[0]["parent_url"]:
        issue, places = tree.lookup(parent)
        states.check_work_parent(tree.lookup(url)[0], issue)
        if issue["children"].count(url) != 1:
            raise states.Stop("Parent and child links disagree. Refresh the issue tree.")
        if issue["blockers"] or frontier.status(places) in ("blocked", "dropped"):
            yield f"check parent {issue['name']} and its blockers"
        url = parent


def timestamp(value):
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise states.Stop("Missing time zone in GitHub response.")
    return stamp


def report(tree, scope):
    """Keep GitHub sibling order. Propagate every hold up through its parents."""
    rows = []

    def visit(url, role):
        issue, places = tree.work[url]
        kind = issue["kind"]
        children = issue["children"]
        held = []
        for child in children:
            if visit(child, "feature" if role == "epic" else "issue"):
                held.append(tree.work[child][0]["name"])

        reasons = list(ancestor_holds(tree)) if url == tree.root else []
        if held:
            reasons.append("held children " + ", ".join(held))
        if role != "issue" and not children:
            reasons.append(f"no children to verify for this {role}")
        if (role == "issue" and children) or ROLES.get(kind, role) != role:
            reasons.append("check issue type and hierarchy")
        if kind == "decision":
            reasons.append("verify the owner's recorded decision")
        if issue["blockers"]:
            reasons.append("blocked by " + ", ".join(tree.lookup(b)[0]["name"] for b in issue["blockers"]))

        if len(places) > 1 or issue["state"] not in ("OPEN", "CLOSED"):
            raise states.Stop(f"Ambiguous GitHub state for {issue['name']}. Check the issue and Project.")
        status = frontier.status(places)
        label = states.NAMES.get(status) or boards.display(status, "unknown")
        if status == "dropped":
            reasons.append("verify the owner's disposition")
        elif status == "built":
            reasons.append("integrated, validation still owed")
        elif status not in ("validated", "accepted", "shipped"):
            reasons.append("check current work and validation evidence")
        reopened = issue["reopened"]["nodes"]
        if not isinstance(reopened, list) or len(reopened) > 1:
            raise states.Stop("Incomplete issue reopening history.")
        history = ""
        if reopened:
            when = reopened[0]["createdAt"]
            history = f" · reopened {when}"
            updated = (places[0]["status"] or {}).get("updatedAt") if places else None
            if not updated or timestamp(when) >= timestamp(updated):
                reasons.append("reopened since the last recorded status, verify the fix and retest")
        if issue["state"] == "CLOSED" and reasons:
            reasons.append("closure does not prove validation")

        parent = issue["parent_url"]
        link = f" · parent {tree.lookup(parent)[0]['name']}" if parent else ""
        if role == "issue" and kind in ("story", "bug"):
            link += f" · dev-{kind}-close"
        action = "HOLD" if reasons else "REVIEW"
        detail = " · ".join(reasons) or "check current evidence and subsequent changes"
        rows.append(f"{action} {issue['name']} ({role}) · {issue['state']} · {label}{link}{history} · {detail} · {url}")
        return bool(reasons)

    held = visit(tree.root, scope)
    return rows, held


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("scope", choices=("issue", "story", "bug", "feature", "epic"))
    cli.add_argument("ref")
    cli.add_argument("--product", required=True)
    args = cli.parse_args(argv)
    try:
        tree = frontier.Tree(args.ref, args.product, boards.load(__file__), include_reopens=True)
        scope = args.scope
        if scope in ("story", "bug"):
            if tree.work[tree.root][0]["kind"] != scope:
                raise states.Stop(f"Work type does not match dev-{scope}-close. Check the issue type and title.")
            scope = "issue"
        rows, held = report(tree, scope)
    except (states.Stop, ValueError) as error:
        cli.error(str(error))
    except (OSError, subprocess.SubprocessError) as error:
        cli.error(boards.refusal(error) or "Check access to GitHub and the product configuration.")
    except (KeyError, AttributeError, TypeError, RecursionError):
        cli.error("Incomplete GitHub issue tree. Check visibility and issue fields.")
    print(*rows, sep="\n")
    print("Read only. Review validation evidence, owner decisions and active work before any cleanup.")
    return int(held)


if __name__ == "__main__":
    sys.exit(main())
