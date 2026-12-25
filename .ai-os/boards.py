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
OWNER = r"[A-Za-z0-9][A-Za-z0-9-]*"
PRODUCT = r"[A-Za-z0-9][A-Za-z0-9._-]*"
TRACKER = OWNER + r"/[A-Za-z0-9._-]+"
CONTROLS = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069\ud800-\udfff]")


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


def display(value, fallback):
    """Titles and custom field values may contain terminal controls or line breaks."""
    line = CONTROLS.sub(" ", value).strip() if isinstance(value, str) else ""
    return line[:159] + "…" if len(line) > 160 else line or fallback


def row(item):
    item = item if isinstance(item, dict) else {}
    content = item.get("content")
    content = content if isinstance(content, dict) else {}
    repo = display(content.get("repository"), "")
    if repo and valid_number(content.get("number")):
        ref = f"{repo}#{content['number']}"
    else:
        ref = "Draft" if content.get("type") == "DraftIssue" else "No issue reference"
    title = content.get("title")
    if title is None:
        title = item.get("title")
    return " · ".join((ref, display(title, "Untitled"), display(item.get("status"), "No status")))


def snapshot(board):
    command = ["gh", "project", "item-list", str(board["number"]), "--owner", board["owner"],
               "--format", "json", "--limit", str(LIMIT)]
    result = subprocess.run(command, env={**os.environ, "GH_HOST": "github.com"},
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, check=True, timeout=30)
    data = json.loads(result.stdout, object_pairs_hook=unique_object)
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise ValueError("expected an items array")
    items = data["items"]
    if not valid_number(data.get("totalCount"), minimum=len(items)):
        raise ValueError("invalid project count")
    return [row(item) for item in items[:LIMIT]], data["totalCount"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", nargs="?", help="product slug in .ai-os/boards.json")
    args = parser.parse_args(argv)
    try:
        # Resolve the checkout root first so a linked .ai-os cannot select another project.
        script = Path(__file__).absolute()
        path = script.parents[1].resolve() / ".ai-os/boards.json"
        if script.is_symlink() or path.resolve() != path or not path.is_file():
            raise ValueError("missing or redirected board config")
        boards = validate(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object))
    except (OSError, ValueError, RuntimeError):
        print("Check .ai-os/boards.json or run os-setup to connect a project.", file=sys.stderr)
        return 1
    if not boards:
        print("No board configured. Run os-setup to connect a GitHub Project.", file=sys.stderr)
        return 1
    choices = ", ".join(b["product"] for b in boards)
    product = (args.product or "").strip() or boards[0]["product"]
    board = next((b for b in boards if b["product"] == product), None)
    if board is None:
        print(f"Unknown product. Choose one of {choices}.", file=sys.stderr)
        return 1
    try:
        rows, total = snapshot(board)
    except (OSError, subprocess.SubprocessError):
        print("No current snapshot. Check that gh is installed, signed in and allowed to read this project.",
              file=sys.stderr)
        return 1
    except (ValueError, RecursionError):
        print("Unexpected project data. Check the GitHub CLI version and try again.", file=sys.stderr)
        return 1

    print(f"{product} · {board['owner']} project {board['number']} · {board['tracker']}")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    more = f" Products — {choices}" if len(boards) > 1 else ""
    print(f"Showing {len(rows)} of {total} items in project order. Snapshot from {stamp}. "
          f"Run python3 .ai-os/boards.py {product} to refresh.{more}")
    for line in rows:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
