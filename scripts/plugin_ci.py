"""Decide whether this Actions run also needs the offline plugin checks."""

import os
from pathlib import Path
import re
import subprocess

from calver import REPO


ROOT = Path(__file__).resolve().parents[1]
PLUGIN_PATHS = (
    "plugins", ".claude-plugin", ".agents/plugins", ".github/actions/plugin-checks",
    ".ai-os/company-plugin.json", "scripts/company_plugin.py", "scripts/company_setup.py",
    "scripts/tests/test_company_plugin.py", "scripts/tests/test_company_setup.py",
    ".github/workflows/ai-os.yml", ".github/workflows/release.yml",
    "scripts/plugin_ci.py", "scripts/tests/test_plugin_ci.py",
    "scripts/calver.py", "scripts/tests/test_calver.py",
    "scripts/installations.py", "scripts/session.py", "scripts/project_settings.py", "scripts/brain_links.py",
    "scripts/check_projects.py", "scripts/tests/test_installations.py", "scripts/tests/test_project_settings.py",
    "scripts/check_hosts.py", "scripts/tests/test_hosts.py", "scripts/verify.py",
)


def needs_plugin(root, env):
    """Skip only when a team change has a provably unchanged plugin."""
    repo = env.get("GITHUB_REPOSITORY", "")
    if not repo or repo.casefold() == REPO:
        return True
    event = env.get("GITHUB_EVENT_NAME")
    if event not in ("push", "pull_request"):
        return True  # Manual verification always runs the complete set.
    base = env.get("BASE_SHA", "")
    if not re.fullmatch("[0-9a-f]{40}", base):
        return True
    if base == "0" * 40:
        # First push to a new branch. No prior branch tip was included.
        default = env.get("DEFAULT_BRANCH")
        if event != "push" or not default or env.get("GITHUB_REF") == f"refs/heads/{default}":
            return True
        base = "refs/remotes/origin/" + default
    try:
        # Compare a PR or new branch against its fork point. A push to an
        # existing branch must instead cover the entire before-to-after diff.
        if event == "pull_request" or base.startswith("refs/"):
            common = subprocess.run(["git", "merge-base", "--all", base, "HEAD"], cwd=root,
                                    capture_output=True, check=True, timeout=30).stdout.splitlines()
            if len(common) != 1:
                return True
            base = common[0].decode("ascii")
        result = subprocess.run(
            ["git", "diff", "--quiet", "--no-ext-diff", "--no-renames", base, "HEAD", "--", *PLUGIN_PATHS],
            cwd=root, capture_output=True, timeout=30)
        return result.returncode != 0  # A missing before SHA after a force push also runs the checks.
    except (OSError, subprocess.SubprocessError):
        return True


if __name__ == "__main__":
    check = needs_plugin(ROOT, os.environ)
    print("Run plugin validation and board tests." if check else "Team change leaves the plugin unchanged.")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        print(f"run_plugins={str(check).lower()}", file=output)
