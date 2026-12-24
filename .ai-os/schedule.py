"""Recommend one wave from an explicit snapshot. Never start or modify work."""

import argparse
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path, PurePosixPath
import re
from unicodedata import normalize


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def valid_name(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9._:-]*", value)


def valid_path(value):
    if not isinstance(value, str) or not value or not value.isprintable():
        return False
    if any(char in value for char in r"\:*?[]"):
        return False
    path = PurePosixPath(value)
    return (not path.is_absolute() and str(path) == value
            and all(part != ".." and part == part.strip() for part in path.parts))


def validate(data):
    if not isinstance(data, dict) or data.keys() != {"capacity", "items"}:
        raise ValueError("expected capacity and items")
    if type(data["capacity"]) is not int or data["capacity"] < 1:
        raise ValueError("capacity must be a positive integer")
    if not isinstance(data["items"], list) or not data["items"]:
        raise ValueError("items must be a nonempty array")

    items = {}
    for row in data["items"]:
        if not isinstance(row, dict) or row.keys() != {"id", "state", "needs", "paths", "resources"}:
            raise ValueError("each item requires id, state, needs, paths and resources")
        key = row["id"]
        if not valid_name(key) or key in items:
            raise ValueError("invalid or repeated item id")
        if row["state"] not in ("queued", "held", "active", "landed"):
            raise ValueError(f"{key} has an unknown state")
        for field in ("needs", "paths", "resources"):
            entries = row[field]
            check = valid_path if field == "paths" else valid_name
            if (not isinstance(entries, list) or not all(map(check, entries))
                    or len(entries) != len(set(entries))):
                raise ValueError(f"{key} has invalid or repeated {field}")
        if not row["paths"] and not row["resources"]:
            raise ValueError(f"{key} needs an explicit scope")
        items[key] = row

    edges = {key: set(row["needs"]) for key, row in items.items()}
    for key, needs in edges.items():
        if needs - items.keys():
            raise ValueError(f"{key} needs an unknown item")
    try:
        TopologicalSorter(edges).prepare()
    except CycleError as error:
        raise ValueError("dependency cycle " + " -> ".join(error.args[1])) from error
    return items


def collision(row, owners):
    def paths(item):
        return [PurePosixPath(normalize("NFC", p.casefold())) for p in item["paths"]]

    for owner in owners:
        common = set(row["resources"]).intersection(owner["resources"])
        if common:
            return f"{owner['id']} reserves {min(common)}"
        for left in paths(row):
            for right in paths(owner):
                if left.is_relative_to(right) or right.is_relative_to(left):
                    return f"{owner['id']} reserves {right}"
    return None


def schedule(data):
    items = validate(data)
    owners = []
    waiting = {}
    # Account for every existing reservation before considering any new work.
    for key, row in items.items():
        waiting[key] = [i for i in row["needs"] if items[i]["state"] != "landed"]
        if row["state"] in ("active", "landed") and waiting[key]:
            raise ValueError(f"{key} has unmet prerequisites")
        if row["state"] == "active":
            reason = collision(row, owners)
            if reason:
                raise ValueError(f"active conflict for {key} because {reason}")
            owners.append(row)
    if len(owners) > data["capacity"]:
        raise ValueError("active sessions exceed capacity")

    lines = []
    for key, row in items.items():
        if row["state"] in ("active", "landed"):
            lines.append(f"{row['state'].upper()} {key}")
        elif row["state"] == "held":
            lines.append(f"WAIT {key} (on hold)")
        elif waiting[key]:
            lines.append(f"WAIT {key} (needs {', '.join(waiting[key])})")
        elif reason := collision(row, owners):
            lines.append(f"WAIT {key} ({reason})")
        elif len(owners) >= data["capacity"]:
            lines.append(f"WAIT {key} (capacity)")
        else:
            owners.append(row)
            lines.append(f"START {key}")
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.snapshot.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        lines = schedule(data)
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))
    print(*lines, sep="\n")


if __name__ == "__main__":
    main()
