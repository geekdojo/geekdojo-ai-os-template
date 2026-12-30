"""Check the official stable release, prepare a preview or verify the company plugin."""

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
import boards
import calver

UPSTREAM = "geekdojo/geekdojo-ai-os-template"
PUBLIC = f"https://github.com/{UPSTREAM}"
# The request is constant. No local version, Git remote, path or customer data is sent.
LATEST = """query {
  repository(owner:"geekdojo", name:"geekdojo-ai-os-template") {
    nameWithOwner latestRelease { tagName isDraft isPrerelease url tagCommit { oid tree { oid } } }
  }
}"""
DAY = 86400


@dataclass(frozen=True)
class Release:
    version: str
    sha: str
    tree: str

    @property
    def guide(self):
        return f"{PUBLIC}/blob/{self.sha}/releases/{self.version}/upgrade-guide-for-agents.md"


def latest():
    repository = boards.graphql(LATEST)["repository"]
    if repository["nameWithOwner"] != UPSTREAM:
        raise ValueError("unexpected release source")
    release = repository["latestRelease"]
    if release is None:
        return None
    version = release["tagName"]
    calver.parse(version)
    sha = release["tagCommit"]["oid"]
    tree = release["tagCommit"]["tree"]["oid"]
    if (release["isDraft"] is not False or release["isPrerelease"] is not False
            or release["url"] != f"{PUBLIC}/releases/tag/{version}"
            or not all(re.fullmatch("[a-f0-9]{40}", oid) for oid in (sha, tree))):
        raise ValueError("the stable release or commit could not be confirmed")
    return Release(version, sha, tree)


def installed(root):
    if not (root / ".ai-os").is_dir() or not (root / "AGENTS.md").is_file():
        raise ValueError("select a team AI OS checkout")
    path = root / "VERSION"
    if path.is_symlink():
        raise ValueError("refusing a redirected VERSION file")
    if not path.exists():
        return None
    return calver.current(root, installed=True)


def git(root, *args):
    import upgrade
    return upgrade.git(root, *args)


def has_source(root, release):
    # Generated copies start with the release tree and unrelated history.
    # An approved upgrade keeps the exact upstream commit as a merge parent.
    initial = git(root, "rev-list", "--first-parent", "--max-parents=0", "HEAD")
    if git(root, "rev-parse", f"{initial}^{{tree}}") == release.tree:
        return True
    return release.sha in git(root, "rev-list", "HEAD").splitlines()


def stamp(root):
    directory = Path(git(root, "rev-parse", "--git-common-dir"))
    return (root / directory).resolve(strict=True) / "geekdojo-ai-os-update.json"


def due(path, now, local):
    if path.is_symlink():
        raise ValueError("refusing a redirected update record")
    try:
        last = json.loads(path.read_text(encoding="utf-8"))
        delay = 7 * DAY if last["success"] is True else DAY
        return last["installed"] != local or not 0 <= now - last["checked"] < delay
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        return True


def remember(path, now, local, success):
    data = {"installed": local, "checked": now, "success": success}
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as out:
        json.dump(data, out)
    try:
        os.replace(out.name, path)
    finally:
        Path(out.name).unlink(missing_ok=True)


def check(root, automatic=False):
    local = installed(root)
    now = int(time.time())
    if automatic:
        path = stamp(root)
        if not due(path, now, local):
            return ""
        # Also throttle failures. An offline laptop should not retry in every child session.
        remember(path, now, local, False)
    release = latest()
    mismatch = release and release.version == local and not has_source(root, release)
    if automatic:
        remember(path, now, local, True)
    if not release:
        return "" if automatic else "No stable Geekdojo AI OS release is published yet."
    if local and calver.installed_key(local) > calver.parse(release.version):
        return "" if automatic else f"Local {local} is ahead of stable {release.version}. Check its origin. Do not downgrade."
    if local == release.version and not mismatch:
        return "" if automatic else f"Installed {local}. No newer stable release."
    headline = (f"Local VERSION says {local}, but the published source was not found in the team history. "
                "Review the baseline before upgrading." if mismatch else
                f"Geekdojo AI OS {release.version} is available (installed {local or 'before CalVer'}).")
    return (f"{headline}\n"
            f"Notes: {PUBLIC}/releases/tag/{release.version}\nAgent guide: {release.guide}\n"
            f"Release commit: {release.sha}\nAsk the owner before updating with os-update.")


def prepare(root, requested, sha):
    local = installed(root)
    calver.parse(requested)
    if local and calver.installed_key(local) > calver.parse(requested):
        raise ValueError("cannot stage a downgrade")
    release = latest()
    if not release or (requested, sha) != (release.version, release.sha):
        raise ValueError("the approved version and commit must still match the latest stable release")
    if local == requested and has_source(root, release):
        raise ValueError("this release is already installed")
    import upgrade
    before = git(root, "rev-parse", "HEAD")
    stage = upgrade.prepare(root, requested, sha)
    migration = ("Review the relocated brain against the original records. Check old links, "
                 "custom policies and settings with the owner before verification.\n"
                 if (root / ".ai-os/knowledge").is_dir() else "")
    return (f"Preview only. Review {stage}\nOriginal team commit: {before}\n"
            f"{migration}"
            f"Read {stage / 'releases' / requested / 'upgrade-guide-for-agents.md'}. "
            "Review intermediate guides, inspect scripts and verify the configured brain. "
            "Before installation run check-company with this trusted helper and the preview path.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--team", type=Path, help="existing team checkout, including one that predates os-update")
    commands = parser.add_subparsers(dest="action", required=True)
    prompt = commands.add_parser("check", allow_abbrev=False)
    prompt.add_argument("--if-due", action="store_true", help="rate-limit an explicit check on this clone")
    stage = commands.add_parser("prepare", allow_abbrev=False)
    stage.add_argument("version")
    stage.add_argument("--sha", required=True, help="approved release commit from check")
    compare = commands.add_parser("check-company", allow_abbrev=False,
                                  help="compare the pending preview's company plugin with the team checkout offline")
    compare.add_argument("preview", type=Path)
    args = parser.parse_args(argv)
    root = (args.team or Path(__file__).absolute().parents[1]).resolve()
    try:
        if args.action == "check":
            result = check(root, args.if_due)
        elif args.action == "prepare":
            result = prepare(root, args.version, args.sha)
        else:
            import upgrade
            result = upgrade.check_company(root, args.preview.resolve())
    except (KeyError, TypeError, AttributeError, RuntimeError, ValueError, OSError, subprocess.SubprocessError) as error:
        if isinstance(error, ValueError) and not isinstance(error, json.JSONDecodeError):
            reason = str(error)
        else:
            reason = "Check the AI OS checkout, GitHub access and release metadata."
        print(f"AI OS update check stopped. {reason}", file=sys.stderr)
        return 1
    if result:
        print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
