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


def valid_id(value):
    return valid_name(value) or (isinstance(value, str) and
                                 re.fullmatch(r"[a-z0-9][a-z0-9-]*/[a-z0-9._-]+#[1-9][0-9]*", value))


def valid_path(value):
    """A literal Git path relative to the application, or '.' for all of it."""
    if not isinstance(value, str) or not value or not value.isprintable():
        return False
    # Reject ambiguous drive paths, backslashes and wildcard requests. The
    # remaining punctuation is filename data. Never parse routes or expand globs.
    if re.match(r"^[A-Za-z]:", value) or any(char in value for char in r"\*?"):
        return False
    path = PurePosixPath(value)
    return (not path.is_absolute() and str(path) == value
            and all(part != ".." and part == part.strip() for part in path.parts))


def validate_paths(paths, owner):
    """Validate before adding a repository prefix so diagnostics name the original input."""
    if not isinstance(paths, list):
        raise ValueError(f"{owner}: expected a list of paths")
    seen = set()
    for index, path in enumerate(paths):
        if not isinstance(path, str):
            raise ValueError(f"{owner}: path at index {index} must be a string")
        if not valid_path(path):
            raise ValueError(f"{owner}: invalid path {path!r}. Use a literal repository-relative path "
                             "with / separators, no parent traversal or wildcards (* or ?), or '.' for the repository")
        if path in seen:
            raise ValueError(f"{owner}: repeated path {path!r}")
        seen.add(path)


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
        if not valid_id(key) or key in items:
            raise ValueError("invalid or repeated item id")
        if row["state"] not in ("queued", "held", "active", "landed"):
            raise ValueError(f"{key} has an unknown state")
        validate_paths(row["paths"], key)
        for field, check in (("needs", valid_id), ("resources", valid_name)):
            entries = row[field]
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
    def comparable(path):
        return PurePosixPath(normalize("NFC", path.casefold()))

    requested = [comparable(p) for p in row["paths"]]
    for owner in owners:
        common = set(row["resources"]).intersection(owner["resources"])
        if common:
            return f"{owner['id']} reserves {min(common)}"
        for original in owner["paths"]:
            right = comparable(original)
            for left in requested:
                if left.is_relative_to(right) or right.is_relative_to(left):
                    return f"{owner['id']} reserves {original}"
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
