"""Prepare one approved release as an uncommitted merge in a detached worktree."""

import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import unicodedata
from uuid import uuid4

import administrators
import company_plugin
import calver
from brain_paths import ROOT_PAGES, SECTIONS


UPSTREAM = "https://github.com/geekdojo/geekdojo-ai-os-template.git"
LEGACY = ".ai-os/knowledge/"
CONFIG = (".ai-os/boards.json", ".ai-os/autonomy.json", ".ai-os/preferences.json")
BRAIN = (*ROOT_PAGES, *SECTIONS, *CONFIG)
RELOCATIONS = {
    "index.md": "index.md",
    "programs.md": "programs.md",
    "engineering-principles.md": "engineering/principles.md",
    "standard-exceptions.md": "engineering/standard-exceptions.md",
    "strategy.md": "company/strategy.md",
    "decisions/template.md": "decisions/template.md",
    "autonomy.json": ".ai-os/autonomy.json",
    "preferences.json": ".ai-os/preferences.json",
}


def git(root, *args, stdin=None, allow=()):
    """Use only the specified checkout. Never run hooks or reuse a recorded resolution."""
    env = os.environ.copy()
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
                "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE", "GIT_SHALLOW_FILE"):
        env.pop(key, None)
    env.update(GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    command = ["git", "--literal-pathspecs", "-c", f"core.hooksPath={os.devnull}",
               "-c", "rerere.enabled=false", "-c", "merge.renames=false", "-c", "submodule.recurse=false",
               "-c", "core.fsmonitor=false", *args]
    try:
        result = subprocess.run(command, cwd=root, env=env, input=stdin or b"", capture_output=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError(f"Could not run git {args[0]}. Check Git and repository access.") from error
    if result.returncode and result.returncode not in allow:
        # stderr can contain credentials or private repository names.
        raise ValueError(f"git {args[0]} failed. Check the checkout, Git identity and access.")
    return result.stdout.decode("utf-8", errors="surrogateescape").rstrip("\n")


def check_drivers(root):
    # Conditional Git includes may differ between the primary checkout and a worktree.
    if git(root, "config", "--name-only", "--get-regexp", r"^merge\..*\.driver$", allow=(1,)):
        raise ValueError("Custom merge drivers require manual review. No automatic staging in this checkout.")


def current_team(root):
    if not (root / ".git").is_dir() or (root / ".git").is_symlink():
        raise ValueError("Use the primary team checkout.")
    if git(root, "rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("The full team history is needed to identify the template.")
    check_drivers(root)
    if any((root / ".git" / name).exists() for name in
           ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply", "sequencer")):
        raise ValueError("Finish the pending Git operation first.")
    if git(root, "status", "--porcelain=v1", "--untracked-files=all"):
        raise ValueError("The team checkout must be clean. Keep the current changes safe before retrying.")
    origin = git(root, "remote", "get-url", "origin").lower().rstrip("/").removesuffix(".git")
    if origin.endswith("/" + calver.REPO) or origin.endswith(":" + calver.REPO):
        raise ValueError("Use your team's copy. The public template cannot be upgraded in place.")
    head = git(root, "rev-parse", "HEAD")
    branch = git(root, "symbolic-ref", "--quiet", "HEAD", allow=(1,))
    remote = git(root, "ls-remote", "--symref", "origin", "HEAD")
    if not branch.startswith("refs/heads/") or remote.splitlines() != [f"ref: {branch}\tHEAD", f"{head}\tHEAD"]:
        raise ValueError("Start on the current default branch. Reconcile the team checkout with origin first.")
    return head


def fetch_release(root, version, sha):
    # A private temporary ref verifies the tag actually served, even when this clone
    # already has a different local tag or the requested commit object.
    ref = f"refs/ai-os/staging/{uuid4().hex}"
    git(root, "fetch", "--no-tags", "--no-write-fetch-head", "--no-recurse-submodules",
        "--no-auto-maintenance", UPSTREAM, f"refs/tags/{version}:{ref}")
    try:
        if git(root, "rev-parse", f"{ref}^{{commit}}") != sha:
            raise ValueError("The release tag differs from the approved revision. Stop and recheck the release.")
        if git(root, "show", f"{sha}:VERSION") != version:
            raise ValueError("The tagged VERSION differs from the approved release.")
        for name in ("VERSION", f"releases/{version}/{calver.GUIDE}", f"releases/{version}/{calver.NOTES}"):
            if not git(root, "ls-tree", sha, "--", name).startswith("100644 blob "):
                raise ValueError(f"Missing or redirected release file {name}.")
    finally:
        git(root, "update-ref", "-d", ref)


def starting_point(root, head, sha):
    """GitHub creates a new repository with the template's tree but an unrelated root."""
    bases = git(root, "merge-base", "--all", head, sha, allow=(1,)).splitlines()
    if not bases:
        initial = git(root, "rev-list", "--first-parent", "--max-parents=0", head)
        tree = git(root, "rev-parse", initial + "^{tree}")
        history = git(root, "log", "--first-parent", "--format=%H %T", sha)
        matches = [row.split()[0] for row in history.splitlines() if row.split()[1] == tree]
    else:
        matches = bases
    if len(matches) != 1:
        raise ValueError("No unique template baseline. Verify the team's original template before upgrading.")
    base = matches[0]
    if base == sha:
        raise ValueError("This release is already present in the team's history.")
    for revision in (head, base):
        if git(root, "ls-tree", revision, "--", "VERSION"):
            calver.installed_key(git(root, "show", f"{revision}:VERSION"))
    if git(root, "ls-tree", base, "--", "VERSION") != git(root, "ls-tree", head, "--", "VERSION"):
        raise ValueError("The installed VERSION differs from the identified template baseline.")
    if bases:
        return head
    # Record ancestry once, with the identical customer tree. No branch moves.
    return git(root, "commit-tree", f"{head}^{{tree}}", "-p", head, "-p", base,
               "-m", f"Record original Geekdojo AI OS template {base}")


def inventory(root, revision):
    entries = git(root, "ls-tree", "-rz", revision).split("\0")
    result = {}
    for entry in entries:
        if entry:
            blob, name = entry.split("\t", 1)
            result[name] = blob
    return result


def migration_plan(root, head, start, sha):
    """Resolve legacy names against committed trees before touching the preview."""
    legacy = git(root, "ls-tree", head, "--", LEGACY.rstrip("/"))
    if not legacy:
        return []
    if not legacy.startswith("040000 tree "):
        raise ValueError("Review the legacy brain directory with the owner. Expected a tracked folder.")
    release = inventory(root, sha)
    if "index.md" not in release or any(path.startswith(LEGACY) for path in release):
        raise ValueError("The target release has no clear visible brain layout. Check its upgrade guide.")
    team = inventory(root, head)
    baseline = inventory(root, git(root, "merge-base", start, sha))
    moves = []

    # Check for collisions even when the preview filesystem is case sensitive.
    def key(path):
        return unicodedata.normalize("NFC", path).casefold()

    occupied = {key(path): path for path in release}
    occupied.update({key(path): path for path in team})
    directories = {str(parent): path for target, path in occupied.items()
                   for parent in PurePosixPath(target).parents}
    for old, blob in team.items():
        if not old.startswith(LEGACY):
            continue
        name = old[len(LEGACY):]
        if (not blob.startswith(("100644 blob ", "100755 blob "))
                or any(part.startswith(".") or ":" in part or "\\" in part for part in name.split("/"))):
            raise ValueError(f"Review the hidden, redirected or unsupported brain entry {old!r} with the owner.")
        new = RELOCATIONS.get(name)
        if not new:
            new = name if name.partition("/")[0] in SECTIONS and "/" in name else "notes/" + name
        # Only known starter files can replace a default at the new location.
        # Never overwrite an existing team destination, even with identical bytes.
        default = (name in RELOCATIONS and new not in team
                   and release.get(new, "").startswith("100644 blob "))
        target = key(new)
        parents = [str(parent) for parent in PurePosixPath(target).parents]
        collision = directories.get(target) or next((occupied[p] for p in parents if p in occupied), None)
        if not (default and occupied.get(target) == new):
            collision = collision or occupied.get(target)
        if collision:
            raise ValueError(f"Brain path collision moving {old!r} to {new!r} with {collision!r}. "
                             "Review both records with the owner before staging.")
        occupied[target] = old
        for parent in parents:
            directories[parent] = old
        # Adopt refreshed links in untouched starter pages. Keep even unchanged
        # configuration, since the team may depend on its existing defaults.
        if default and new not in CONFIG and baseline.get(old) == blob:
            continue
        moves.append((old, new, default))
    return moves


def migrate(stage, head, moves):
    """Move the exact customer blobs. A customized old page may be a modify/delete conflict."""
    if not moves:
        return
    # Restore only the reviewed source set and remove only new starter defaults.
    # Any unrelated process, skill or policy conflicts remain unmerged.
    paths = [old for old, _, _ in moves] + [new for _, new, default in moves if default]
    git(stage, "restore", f"--source={head}", "--staged", "--worktree",
        "--pathspec-from-file=-", "--pathspec-file-nul", stdin=os.fsencode("\0".join(paths) + "\0"))
    for old, new, _ in moves:
        target = stage / new
        if target.resolve() != target or os.path.lexists(target):
            raise ValueError(f"Review the occupied or redirected destination {new!r}.")
        target.parent.mkdir(parents=True, exist_ok=True)
        git(stage, "mv", "--", old, new)
    # Git mv leaves empty source folders. Remove only the directories that held
    # our moved records, bottom up. Unexpected files must stop the preview.
    legacy = stage / LEGACY
    directories = {parent for old, _, _ in moves for parent in (stage / old).parents
                   if parent.is_relative_to(legacy)}
    for directory in sorted(directories, key=lambda path: len(path.parts), reverse=True):
        if directory.exists():
            directory.rmdir()


def check_company(root, stage):
    """Compare a pending merge offline. Never load a helper from the preview."""
    # The first preview may have an ancestry commit, but it must have the same tree.
    if (not (root / ".git").is_dir() or not (stage / ".git").is_file()
            or Path(git(stage, "rev-parse", "--path-format=absolute", "--git-common-dir")) != root / ".git"
            or git(stage, "symbolic-ref", "-q", "HEAD", allow=(1,))
            or not git(stage, "rev-parse", "--verify", "--quiet", "MERGE_HEAD", allow=(1,))
            or git(stage, "rev-parse", "HEAD^{tree}") != git(root, "rev-parse", "HEAD^{tree}")
            or git(root, "status", "--porcelain=v1", "--untracked-files=all")):
        raise ValueError("Use the clean original team checkout and its pending detached upgrade preview.")
    if git(stage, "ls-files", "--unmerged"):
        raise ValueError("Review and stage each merge resolution before checking the company plugin.")

    team = company_plugin.validate(root)
    if git(stage, "status", "--porcelain=v1", "--untracked-files=all", "--", administrators.CONFIG):
        raise ValueError("Keep the original team administrator list. Change it separately after the upgrade.")
    protected = [company_plugin.CONFIG]
    if team:
        protected.append("plugins/" + team["name"])
    # Check index and working tree separately. An unstaged undo must not hide a
    # staged change. This includes extra files anywhere in the team's plugin.
    if git(stage, "status", "--porcelain=v1", "--untracked-files=all", "--", *protected):
        raise ValueError("Company plugin files or opt-in changed. Review the differences with the owner.")
    if company_plugin.validate(stage) != team:
        raise ValueError("Company plugin configuration differs from the original team checkout.")
    if company_plugin.marketplace(root) != company_plugin.marketplace(stage):
        raise ValueError("Upgrade changes the team marketplace identity. Keep both team catalog names.")

    # Marketplace files are shared with upstream. Compare only the validated
    # company registrations, including any policy or metadata the team supplied.
    def registration(checkout, catalog):
        data = json.loads((checkout / catalog).read_text(encoding="utf-8"))
        return [entry for entry in data["plugins"] if entry.get("name") == team["name"]]

    for catalog, _ in company_plugin.CATALOGS.values():
        if (git(stage, "diff", "--name-only", "--", catalog)
                or git(stage, "ls-files", "--others", "--", catalog)
                or (team and registration(root, catalog) != registration(stage, catalog))):
            raise ValueError(f"Plugin registration changed or unstaged in {catalog}. Review with the owner.")
    if not team:
        return "No company plugin configured. The preview preserves that choice."
    return f"Company plugin {team['name']} and both marketplace entries are unchanged."


def prepare(root, version, sha):
    """Return a path ready for inspection. Leave any partial merge isolated for the owner."""
    root = Path(root).resolve()
    target = calver.parse(version)
    if not isinstance(sha, str) or not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("An exact approved release commit is required.")
    stage = root.with_name(f"{root.name}-upgrade-{version}")
    if os.path.lexists(stage):
        raise ValueError(f"Inspect the existing upgrade path before retrying: {stage}")
    head = current_team(root)
    if (root / "VERSION").exists() and calver.installed_key(calver.current(root, installed=True)) > target:
        raise ValueError("Choose a newer release.")
    fetch_release(root, version, sha)
    start = starting_point(root, head, sha)
    moves = migration_plan(root, head, start, sha)
    stage.mkdir(mode=0o700)
    try:
        git(root, "worktree", "add", "--detach", str(stage), start)
        check_drivers(stage)
        git(stage, "merge", "--strategy=ort", "--no-commit", "--no-ff", "--no-edit", sha, allow=(1,))
        if git(stage, "rev-parse", "MERGE_HEAD") != sha:
            raise ValueError("The pending merge is not the approved release.")
        # Restore only clean modifications, type changes and deletions. New defaults
        # (A) and actual conflicts (U) stay in the index for review, even if a
        # different file also conflicted. Existing records need guided migration.
        paths = git(stage, "diff", "--cached", "--no-renames", "--name-only", "-z", "--diff-filter=MTD",
                    head, "--", *BRAIN)
        if paths:
            git(stage, "restore", f"--source={head}", "--staged", "--worktree", "--pathspec-from-file=-",
                "--pathspec-file-nul", stdin=os.fsencode(paths))
        migrate(stage, head, moves)
        conflicts = git(stage, "diff", "--name-only", "-z", "--diff-filter=U").split("\0")
        if any(conflicts):
            names = ", ".join(repr(path) for path in conflicts if path)
            raise ValueError(f"Unresolved merge conflicts in {names}. Review each with the owner before continuing.")
        if calver.current(stage) != version:
            raise ValueError("The merged VERSION changed unexpectedly.")
        check_company(root, stage)
        if current_team(root) != head:
            raise ValueError("The team's default branch moved during preparation. Reconcile before continuing.")
    except (OSError, ValueError) as error:
        raise ValueError(f"{error} Inspect the isolated worktree at {stage}. Original revision {head}.") from error
    return stage
