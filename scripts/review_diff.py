"""Compare the exact implementation before and after a clean branch refresh."""

import argparse
import os
import re
import subprocess
import sys


def compare(repo, reviewed_base, reviewed_head, base, head, clean_refresh):
    if not clean_refresh:
        raise ValueError("Conflicts, manual edits or an unknown refresh need a fresh reviewer")
    if not all(re.fullmatch(r"[0-9a-f]{40}", sha) for sha in (reviewed_base, reviewed_head, base, head)):
        raise ValueError("Use the four full lowercase commit IDs")
    if reviewed_base == base:
        raise ValueError("The base did not advance")

    def git(*args):
        # No checkout, working tree comparison, replacement refs or lazy fetches.
        env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")
        return subprocess.check_output(["git", "--no-replace-objects", "-C", repo, *args],
                                       env=env, timeout=60)

    def changes(start, end):
        git("merge-base", "--is-ancestor", start, end)
        # Raw records include both full blob IDs, both modes and the path. This
        # compares binaries, renames, symlinks and submodules without rendering.
        return git("diff-tree", "--raw", "-r", "-z", "--no-abbrev", "--no-renames",
                   "--ignore-submodules=none", "--no-commit-id", start, end, "--")

    git("merge-base", "--is-ancestor", reviewed_base, base)
    reviewed = changes(reviewed_base, reviewed_head)
    if not reviewed or reviewed != changes(base, head):
        raise ValueError("Implementation differs or the original diff was empty")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="Trusted local application checkout")
    parser.add_argument("--reviewed-base", required=True)
    parser.add_argument("--reviewed-head", required=True)
    parser.add_argument("--base", required=True, help="Current target branch tip")
    parser.add_argument("--head", required=True, help="Refreshed head")
    parser.add_argument("--clean-refresh", action="store_true",
                        help="You verified that only the base was incorporated, with no conflicts or manual edits")
    opts = parser.parse_args()
    try:
        compare(**vars(opts))
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        sys.exit(f"Fresh review required: {error}")
    print(f"Identical implementation: {opts.reviewed_base}..{opts.reviewed_head} and "
          f"{opts.base}..{opts.head}. Reuse the review only after current repository CI passes.")


if __name__ == "__main__":
    main()
