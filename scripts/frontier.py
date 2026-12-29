"""Read GitHub dependencies and recommend a wave of story workers. Never write or launch."""

import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
import autonomy
import boards
import dependencies
import schedule
import states
from verify import active, repositories


# A narrow feature or standalone story must see occupied slots on other features.
IN_USE = """query($owner: String!, $number: Int!, $after: String) {
  repositoryOwner(login: $owner) { ... on ProjectV2Owner { projectV2(number: $number) {
    items(first: 100, after: $after, query: "-is:closed") {
      pageInfo { endCursor hasNextPage }
      nodes { content { __typename ... on Issue { url assignees(first: 1) { totalCount } } }
        status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } } }
    } } } } }"""


def occupied(board):
    cursor, visited = None, set()
    while True:
        page = boards.graphql(IN_USE, owner=board["owner"], number=board["number"],
                              after=cursor)["repositoryOwner"]["projectV2"]["items"]
        for card in page["nodes"]:
            state = status([card])
            content = card["content"]
            if state in ("built", "validated", "accepted", "shipped", "dropped"):
                continue
            if not content or content["__typename"] == "RedactedProjectV2Item":
                raise states.Stop("Cannot check all active Project reservations. Verify board access.")
            if content["__typename"] == "Issue" and (state == "in progress" or content["assignees"]["totalCount"]):
                yield states.issue_url(content)
        if not page["pageInfo"]["hasNextPage"]:
            return
        cursor = page["pageInfo"]["endCursor"]
        if not cursor or cursor in visited:
            raise states.Stop("Could not read the complete Project. Refresh before scheduling.")
        visited.add(cursor)


def status(places):
    return ((places[0]["status"] or {}).get("name", "unknown").casefold() if places else None)


def manager(issue):
    return bool(issue["children"]) or issue["kind"] in ("epic", "feature")


def busy(issue, places):
    if issue["state"] != "OPEN" or status(places) in ("built", "validated", "accepted", "shipped", "dropped"):
        return False
    return status(places) == "in progress" or issue["mine"] or bool(issue["others"])


def claimed_paths(targets, apps, owner="reservation"):
    if not isinstance(targets, dict):
        raise ValueError(f"{owner}: expected application names and paths")
    paths = []
    for repo, files in targets.items():
        if repo not in apps:
            raise ValueError(f"{owner}: {repo!r} is not a registered application")
        schedule.validate_paths(files, f"{owner} in {repo}")
        if not files:
            raise ValueError(f"{owner} in {repo}: list at least one path or '.' for the repository")
        paths.extend(repo if path == "." else f"{repo}/{path}" for path in files)
    return paths


class Tree:
    """Only use the registered product. Share one read per issue within this run."""

    def __init__(self, ref, product, configs, *, include_reopens=False):
        self.product = product
        self.configs = configs
        self.root = self.resolve(ref)
        self.lookup = lru_cache(None)(lambda url: states.find(url, configs, product,
                                                              include_reopens=include_reopens)[1:])
        self.work = {}
        self.visit(self.root)
        dependencies.check_cycles([self.root], lambda url: self.lookup(url)[0])

    def resolve(self, ref):
        return states.resolve(ref, self.configs, self.product)[0]

    def visit(self, url):
        if url in self.work:
            raise states.Stop("Repeated issue in the GitHub hierarchy. Check the parent links.")
        issue, places = self.lookup(url)
        self.work[url] = (issue, places)
        for child in issue["children"]:
            if self.lookup(child)[0]["parent_url"] != url:
                raise states.Stop("Parent and child links disagree. Refresh the issue tree.")
            self.visit(child)

    def wait(self, issue, places):
        if issue["state"] != "OPEN":
            return "closed"
        reason = states.blocker_reason(issue, self.lookup)
        if reason:
            return reason
        if issue["configured"] and not places:
            return "missing from the product board"
        state = status(places)
        if state not in (None, "backlog", *states.FIRST):
            return f"board shows {state}"
        if busy(issue, places):
            return "assigned"
        return None

    def report(self):
        for issue, places in self.work.values():
            reason = self.wait(issue, places)
            role = "manager" if manager(issue) else "decision" if issue["kind"] == "decision" else "work"
            yield f"{issue['name']} ({role}) · {reason or 'eligible for planning'}"

    def competitors(self):
        board = next((b for b in self.configs if b["product"] == self.product), None)
        if board:
            return {*self.work, *occupied(board)}
        # Without a connected Project, inspect siblings up to the top-level
        # parent. The manager must supply all other competing reservations.
        urls, todo = set(), [self.root]
        while todo:
            url = todo.pop()
            if url not in urls:
                urls.add(url)
                issue = self.lookup(url)[0]
                todo.extend(issue["children"])
                if issue["parent_url"]:
                    todo.append(issue["parent_url"])
        return urls

    def wave(self, snapshot, policy, apps):
        """The manager supplies scope and observed capacity. GitHub supplies the ordering constraints."""
        if not isinstance(snapshot, dict) or snapshot.keys() != {"capacity", "items"}:
            raise ValueError("expected capacity and items")
        host, items = snapshot["capacity"], snapshot["items"]
        if not isinstance(items, list) or not items or type(host) is not int or host < 0:
            raise ValueError("give the observed host capacity including occupied slots and a nonempty item list")
        limit = autonomy.story_limit(policy, self.product)
        capacity = host if limit == "automatic" else min(host, limit)
        rows, holds, seen, reserved, humans = [], {}, set(), set(), set()
        for item in items:
            if isinstance(item, dict) and item.keys() == {"reservation", "targets", "resources"}:
                name = item["reservation"]
                if not schedule.valid_name(name):
                    raise ValueError("use a short reservation name")
                humans.add(name)
                rows.append({"id": name, "state": "active", "paths": claimed_paths(item["targets"], apps, name),
                             "resources": item["resources"], "needs": []})
                continue
            if not isinstance(item, dict) or item.keys() - {"issue", "targets", "resources", "active", "human", "exceptions"}:
                raise ValueError("check the wave item fields")
            url = self.resolve(item["issue"])
            if url in seen:
                raise ValueError("duplicate issue in the wave")
            seen.add(url)
            issue, places = self.lookup(url)
            key = issue["name"].lower()
            running = item.get("active", False)
            if type(running) is not bool or manager(issue) or issue["kind"] == "decision":
                raise ValueError(f"{key} needs an individual worker task and a boolean active flag")
            if url not in self.work and not running:
                raise ValueError(f"{key} is outside the requested scope")
            human = item.get("human", False)
            if type(human) is not bool or (human and not running):
                raise ValueError("reserve human work only while it is active")
            if running:
                reserved.add(url)
                if human:
                    humans.add(url)
            targets = item["targets"]
            paths = claimed_paths(targets, apps, key)
            exceptions = item.get("exceptions", {})
            if not targets or not isinstance(exceptions, dict) or exceptions.keys() - targets.keys():
                raise ValueError(f"check targets and exceptions for {key}")
            reason = self.wait(issue, places)
            for repo in targets:
                conditions = exceptions.get(repo, [])
                if not isinstance(conditions, list) or not all(isinstance(c, str) for c in conditions):
                    raise ValueError(f"check the list of applicable exceptions for {repo}")
                if not autonomy.story_limit(policy, self.product, repo, key, conditions):
                    reason = "human implementation"
            if running and not human and (states.blocker_reason(issue, self.lookup) or reason == "human implementation"):
                raise states.Stop(f"Reconcile the active reservation for {key} before starting more work.")
            if reason and not running:
                holds[key] = reason
            rows.append({"id": key, "state": "active" if running else "held" if reason else "queued",
                         "paths": paths, "resources": item["resources"], "needs": []})

        for url in self.competitors():
            issue, places = self.lookup(url)
            if not manager(issue) and issue["kind"] != "decision" and busy(issue, places) and url not in reserved:
                raise states.Stop(f"Include active work and its reservations for {issue['name']} before scheduling.")
        if len(reserved - humans) > capacity:
            raise states.Stop("Existing reservations exceed the current limit. Reconcile them before new starts.")
        if capacity == 0:
            return ["WAIT · no story slots available"]
        # Human work occupies its paths and resources but consumes no agent slot.
        result = schedule.schedule({"capacity": capacity + len(humans), "items": rows})
        return [f"WAIT {row['id']} ({holds[row['id']]})" if row["id"] in holds else line
                for row, line in zip(rows, result)]


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("issue", help="epic, feature or individual issue")
    cli.add_argument("--product", required=True)
    cli.add_argument("--wave", type=Path, help="private JSON file of scoped work and host capacity")
    args = cli.parse_args(argv)
    try:
        tree = Tree(args.issue, args.product, boards.load(__file__))
        if args.wave:
            root = Path(__file__).absolute().parents[1].resolve()
            brief = active(root, f"products/{args.product}.md")
            _, apps, _ = repositories(brief)
            data = json.loads(args.wave.read_text(encoding="utf-8"), object_pairs_hook=schedule.unique_object)
            lines = tree.wave(data, autonomy.load_policy(), apps)
        else:
            lines = list(tree.report())
        print(*lines, sep="\n")
    except (states.Stop, ValueError) as error:
        cli.error(str(error))
    except (OSError, subprocess.SubprocessError) as error:
        cli.error(boards.refusal(error) or "Check access to GitHub and the snapshot.")
    except (KeyError, AttributeError, TypeError, RecursionError):
        cli.error("Incomplete issue graph or wave. Check visibility and item fields.")


if __name__ == "__main__":
    main()
