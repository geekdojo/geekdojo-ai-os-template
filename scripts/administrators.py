"""Manage team upgrade recipients and file one maintenance issue per stable release."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
import boards
import company_plugin
import calver
import session
import updates
from schedule import unique_object

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ".ai-os/administrators.json"


def logins(names):
    if not isinstance(names, list) or not 1 <= len(names) <= 10:
        raise ValueError("Choose one to ten GitHub logins for the release issue.")
    if any(not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,38}", name)
           for name in names):
        raise ValueError("Use individual GitHub logins without @.")
    if len({name.lower() for name in names}) != len(names):
        raise ValueError("List each administrator once.")
    return names


def load(root):
    path = root / CONFIG
    if path.resolve() != path:
        raise ValueError("Check the administrator file path.")
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if not isinstance(data, dict) or data.keys() != {"administrators"}:
        raise ValueError("Expected the administrators list in " + CONFIG)
    return logins(data["administrators"])


def api(endpoint, *, data=None, pages=False):
    args = ["gh", "api", "--hostname", "github.com", endpoint]
    if data is not None:
        args += ["--method", "POST", "--input", "-"]
    if pages:
        args += ["--paginate", "--slurp"]
    result = subprocess.run(args, input=json.dumps(data).encode() if data is not None else b"",
                            capture_output=True, check=True, timeout=boards.GH_TIMEOUT_SECONDS)
    return json.loads(result.stdout) if result.stdout else None


def team_repository(root):
    here, origin = session.checkout(root)
    repo = origin["repo"]
    if here != root or repo == updates.UPSTREAM:
        raise ValueError("Use the team's AI OS repository.")
    info = api(f"repos/{repo}")
    if (info["full_name"].lower() != repo or info["visibility"] not in ("private", "internal")
            or company_plugin.marketplace(root) != f"ai-os-{info['id']}"):
        raise ValueError("Verify the team's origin, visibility and initialized plugin catalogs.")
    if not info["has_issues"] or info["archived"]:
        raise ValueError("The team repository must accept issues for administrator notifications.")
    return repo, info


def eligible(repo, names):
    for name in names:
        try:
            # GitHub returns 204 for a valid assignee. An unknown or inaccessible login fails.
            if api(f"repos/{repo}/assignees/{name}") is not None:
                raise ValueError("Unexpected issue assignment response. Check repository access.")
        except subprocess.SubprocessError:
            raise ValueError(f"Cannot confirm @{name} can be assigned issues in {repo}. Check access.") from None


def configure(root, add, remove, apply):
    before = load(root)
    repo, _ = team_repository(root)
    actor = api("user")["login"]
    names = before or [actor]
    for login in remove:
        if not before or login.lower() not in {n.lower() for n in names}:
            raise ValueError("Only existing administrators can be removed.")
        names = [n for n in names if n.lower() != login.lower()]
    names = logins(names + add)
    eligible(repo, names)
    print(f"{repo} · signed in as @{actor} · weekly release issues assigned to {', '.join(names)}")
    if not apply:
        print("Preview only. Repeat with --apply after owner approval.")
        return
    path = root / CONFIG
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as out:
        json.dump({"administrators": names}, out, indent=2)
        out.write("\n")
    pending = Path(out.name)
    try:
        if load(root) != before:
            raise ValueError("The administrator list changed. Review it again.")
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)
    print(f"Review and commit {CONFIG} to enable the approved list.")


def notify(root):
    names = load(root)
    if not names:
        print("No administrator list configured. Skipping release notifications.")
        return
    repo, info = team_repository(root)
    if (os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("GITHUB_EVENT_NAME") not in ("schedule", "workflow_dispatch")
            or os.environ.get("GITHUB_REPOSITORY", "").lower() != repo
            or os.environ.get("GITHUB_REF") != "refs/heads/" + info["default_branch"]
            or os.environ.get("GITHUB_SHA") != session.git(root, "rev-parse", "HEAD")):
        raise ValueError("Only the team's default-branch workflow can file a release issue.")
    release = updates.latest()
    if not release:
        print("No stable release published.")
        return
    local = calver.current(root, installed=True)
    if (calver.installed_key(local) > calver.parse(release.version)
            or local == release.version and updates.has_source(root, release)):
        print("No upgrade needed.")
        return

    # List open and closed issues directly, avoiding search indexing delays and PRs.
    title = f"Review Geekdojo AI OS {release.version}"
    marker = f"<!-- geekdojo-ai-os-release:{release.version} -->"
    # Remember the original recipients without pinging them again. Changing
    # the configuration only affects future release notices.
    expected = {name.lower() for name in names}
    recipients = f"<!-- geekdojo-ai-os-recipients: {','.join(sorted(expected))} -->"
    pages = api(f"repos/{repo}/issues?state=all&creator=github-actions%5Bbot%5D&per_page=100", pages=True)
    for page in pages:
        for item in page:
            if "pull_request" in item:
                continue
            if marker in (item["body"] or "") or item["title"] == title:
                if item["state"] == "open":
                    assigned = {a["login"].lower() for a in item["assignees"]}
                    if not assigned or (recipients in (item["body"] or "") and not expected <= assigned):
                        raise ValueError(f"Review assignments on issue #{item['number']}. Do not file a duplicate.")
                print(f"Already tracked by issue #{item['number']}.")
                return

    eligible(repo, names)
    # A queued run must not notify an obsolete list or act on a superseded installation.
    if api(f"repos/{repo}/commits/HEAD")["sha"] != os.environ["GITHUB_SHA"]:
        raise ValueError("The team branch advanced. Run the workflow on the current default branch.")
    summary = (f"Installed {local}. Review the new stable release." if local != release.version else
               f"The installed version says {local}, but the stable source is missing from the history. "
               "Verify the team's starting revision before preparing an upgrade.")
    body = (f"{marker}\n{recipients}\n{summary}\n\n"
            f"[Release notes]({updates.PUBLIC}/releases/tag/{release.version}) · "
            f"[Agent guide]({release.guide})\n\n"
            f"> Run os-update to check Geekdojo AI OS {release.version}. Explain changes, "
            "conflicts and rollback. Stop before preparing or installing anything.\n\n"
            "Only the team owner can approve an upgrade. Record the decision here and close this issue "
            "when done. Keep this maintenance issue off product boards.")
    issue = api(f"repos/{repo}/issues", data={"title": title, "body": body, "assignees": names})
    if {a["login"].lower() for a in issue["assignees"]} != expected:
        raise ValueError(f"Review assignments on issue #{issue['number']}. Do not file a duplicate.")
    print(f"Created release issue #{issue['number']}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="action", required=True)
    setup = commands.add_parser("configure", allow_abbrev=False)
    setup.add_argument("--add", action="append", default=[], metavar="LOGIN")
    setup.add_argument("--remove", action="append", default=[], metavar="LOGIN")
    setup.add_argument("--apply", action="store_true")
    commands.add_parser("notify", help="For the team release workflow only")
    args = parser.parse_args()
    if args.action == "configure":
        configure(ROOT, args.add, args.remove, args.apply)
    else:
        notify(ROOT)


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, TypeError, AttributeError, subprocess.SubprocessError, json.JSONDecodeError):
        sys.exit("Check the team checkout, configuration, GitHub access and release metadata.")
    except ValueError as error:
        sys.exit(str(error))
