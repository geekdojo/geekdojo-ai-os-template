"""Track temporary reviewer and verifier checkouts in their local Git metadata."""

import argparse
import json
import os
from pathlib import Path
import re
import sys
from uuid import uuid4

sys.dont_write_bytecode = True
from boards import TRACKER
from upgrade import git


MARKER = "ai-os-review.json"
ROLES = ("reviewer", "verifier")


def admin_root(repo):
    if not (repo / ".git").is_dir() or (repo / ".git").is_symlink():
        raise ValueError("Use the primary application checkout.")
    if git(repo, "rev-parse", "--show-toplevel") != str(repo):
        raise ValueError("Check the application root.")
    root = repo / ".git" / "worktrees"
    if root.is_symlink():
        raise ValueError("Check the redirected worktree metadata.")
    return root


def create(repo, issue, role, path, sha):
    root = admin_root(repo)
    if not path.is_absolute() or path.is_symlink() or path.exists():
        raise ValueError("Use a new absolute path for this review.")
    path = path.parent.resolve(strict=True) / path.name
    if any((p / ".git").exists() for p in path.parents):
        raise ValueError("Create the review outside other checkouts.")
    if not re.fullmatch("[0-9a-f]{40}", sha) or git(repo, "cat-file", "-t", sha) != "commit":
        raise ValueError("Verify the full review commit before creating the checkout.")
    git(repo, "worktree", "add", "--detach", str(path), sha)
    admin = Path(git(path, "rev-parse", "--absolute-git-dir"))
    if admin.parent != root or admin.is_symlink() or git(path, "rev-parse", "HEAD") != sha:
        raise ValueError("Inspect the new checkout. Could not confirm its Git identity.")
    receipt = dict(id=uuid4().hex, issue=issue, role=role, path=str(path), sha=sha)
    # Outside the source tree. Git removes this marker with this worktree's registration.
    pending = admin / (MARKER + ".tmp")
    with pending.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream)
    pending.replace(admin / MARKER)
    return receipt


def records(repo, issue):
    root = admin_root(repo)
    for folder in sorted(root.glob("*")):
        if folder.is_symlink():
            raise ValueError("Check the redirected worktree registration.")
        marker = folder / MARKER
        if not marker.exists():
            continue
        if marker.is_symlink() or not marker.is_file():
            raise ValueError("Inspect the unexpected worktree record.")
        entry = json.loads(marker.read_text(encoding="utf-8"))
        if (not isinstance(entry, dict) or set(entry) != {"id", "issue", "role", "path", "sha"}
                or not all(isinstance(v, str) for v in entry.values()) or entry["role"] not in ROLES
                or not re.fullmatch("[0-9a-f]{32}", entry["id"])
                or not re.fullmatch("[0-9a-f]{40}", entry["sha"])):
            raise ValueError("Review the incomplete worktree record.")
        if entry["issue"] == issue:
            yield folder, entry


def remove(repo, issue, record_id):
    matches = [(folder, e) for folder, e in records(repo, issue) if e["id"] == record_id]
    if len(matches) != 1:
        raise ValueError("No unique review worktree matches this issue and ID. Reconcile the handoff.")
    admin, entry = matches[0]
    path, sha = Path(entry["path"]), entry["sha"]
    if (not path.is_absolute() or path.resolve(strict=True) != path or path == repo
            or path in repo.parents or repo in path.parents or (path / ".git").is_symlink()
            or git(path, "rev-parse", "--absolute-git-dir") != str(admin)
            or git(path, "rev-parse", "--show-toplevel") != str(path)):
        raise ValueError("The checkout has moved or its registration has changed.")
    wanted = f"worktree {path}\0HEAD {sha}\0detached"
    # Only an exact, unlocked, non-prunable detached entry is eligible.
    entries = git(repo, "worktree", "list", "--porcelain", "-z").split("\0\0")
    if entries.count(wanted) != 1 or git(path, "rev-parse", "HEAD") != sha:
        raise ValueError("Keep the checkout. Check the lock, branch and revision.")
    pending = ("index.lock", "HEAD.lock", "MERGE_HEAD", "CHERRY_PICK_HEAD", "BISECT_START",
               "REVERT_HEAD", "rebase-merge", "rebase-apply", "sequencer")
    if any((admin / name).exists() for name in pending):
        raise ValueError("Keep the checkout. A Git operation is pending.")
    # A checker that switched back to the review SHA could still have a local commit only in its reflog.
    if set(git(path, "reflog", "show", "--format=%H", "HEAD").splitlines()) - {sha}:
        raise ValueError("Keep the checkout. Other revisions were checked out or committed here.")
    if not git(repo, "for-each-ref", "--contains", sha, "--count=1", "--format=%(refname)",
               "refs/heads/", "refs/remotes/", "refs/tags/"):
        raise ValueError("Keep the checkout. No branch, remote-tracking ref or tag preserves this revision.")
    if any(item and (item[0].islower() or item[0] == "S")
           for item in git(path, "ls-files", "-v", "-z").split("\0")):
        raise ValueError("Keep the checkout. Git is skipping files.")
    if git(path, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignored",
           "--ignore-submodules=none"):
        raise ValueError("Keep the checkout. It contains changes, untracked files or ignored files.")
    git(repo, "worktree", "remove", str(path))
    if path.exists() or admin.exists():
        raise ValueError("Check the remaining path and registration before retrying.")
    return {"removed": entry}


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = cli.add_subparsers(dest="action", required=True)
    for name in ("create", "list", "remove"):
        parser = commands.add_parser(name, allow_abbrev=False)
        parser.add_argument("--repo", type=Path, required=True)
        parser.add_argument("--issue", required=True, help="Canonical GitHub issue URL")
        if name == "create":
            parser.add_argument("--role", choices=ROLES, required=True)
            parser.add_argument("--path", type=Path, required=True)
            parser.add_argument("--sha", required=True)
        if name == "remove":
            parser.add_argument("--id", required=True)
            parser.add_argument("--evidence-saved", action="store_true", required=True)
            parser.add_argument("--released", action="store_true", required=True)
    args = cli.parse_args()
    if not re.fullmatch(rf"https://github\.com/{TRACKER}/issues/[1-9][0-9]*", args.issue, re.ASCII):
        cli.error("Use a verified GitHub issue URL.")
    issue = args.issue.lower()
    os.environ.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")
    try:
        repo = args.repo.resolve(strict=True)
        if args.action == "create":
            result = create(repo, issue, args.role, args.path, args.sha)
        elif args.action == "list":
            result = [entry for _, entry in records(repo, issue)]
        else:
            result = remove(repo, issue, args.id)
        print(json.dumps(result))
    except (OSError, ValueError, RuntimeError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
