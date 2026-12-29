"""Locate a private issue handoff and exact-revision evidence without changing anything."""

import argparse
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
import boards
import states
import verify
from upgrade import git

PRIVATE = """query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) { nameWithOwner visibility }
}"""


def check_clone(team, folder, repo):
    if not folder:
        raise ValueError(f"Specify --records PATH to the separate private clone of {repo}.")
    root = folder.resolve(strict=True)
    if (folder.is_symlink() or root == team or root in team.parents or team in root.parents
            or not (root / ".git").is_dir() or (root / ".git").is_symlink()
            or any((p / ".git").exists() for p in root.parents)
            or git(root, "rev-parse", "--show-toplevel") != str(root)):
        raise ValueError("Use a separate records clone outside the AI OS and application checkouts.")
    team_origin = git(team, "remote", "get-url", "origin").casefold().rstrip("/").removesuffix(".git")
    if team_origin.endswith(("/" + repo, ":" + repo)):
        raise ValueError("The brain cannot double as the records repository.")
    origin = rf"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/){re.escape(repo)}(?:\.git)?/?"
    for flags in ([], ["--push"]):
        url = git(root, "remote", "get-url", *flags, "--all", "origin")
        if not re.fullmatch(origin, url, re.ASCII | re.I):
            raise ValueError("Use a clone whose only fetch and push origin matches Development records.")
    owner, name = repo.split("/")
    data = boards.graphql(PRIVATE, owner=owner, name=name)["repository"]
    if not data or data.get("visibility") != "PRIVATE" or data.get("nameWithOwner", "").casefold() != repo:
        raise ValueError("GitHub must confirm the exact private records repository.")
    return root


def present(root, relative):
    if relative.is_absolute() or any(part in (".", "..", ".git") for part in relative.parts):
        raise ValueError("Invalid records path.")
    path = root
    for part in relative.parts:
        path /= part
        if path.is_symlink() or (path / ".git").exists():
            raise ValueError("Redirected or nested records path. Check the private clone.")
        if not path.exists():
            return False
        if path != root / relative and not path.is_dir():
            raise ValueError("Expected a directory in the records path.")
    if not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError("Expected a regular, unshared record file.")
    return True


def locate(ref, product, folder=None, target=None, sha=None):
    team = Path(__file__).absolute().parents[1].resolve()
    url, _ = states.resolve(ref, boards.load(__file__), product)
    tracker, number = states.issue_ref(url)
    brief = verify.active(team, f"products/{product}.md")
    if target is not None or sha is not None:
        if (not target or target.casefold() not in verify.repositories(brief)[1]
                or not re.fullmatch(r"[a-fA-F0-9]{40}", sha or "")):
            raise ValueError("Supply both --target registered OWNER/APP and --sha full application commit.")
    paths = verify.records(verify.active(team, "programs.md"), "products")
    briefs = {Path(path).stem: verify.active(team, path) for path in paths}
    repo = verify.records_repositories(briefs).get(product)
    if not repo:
        return f"{url}\nNo Development records configured. Use the team's approved private evidence location."
    root = check_clone(team, folder, repo)
    issue = Path(tracker) / number
    names = ["README.md", "plan.md", "test-cases.md", "findings.md"]
    if target:
        names += [f"reviews/{target.casefold()}/code-{sha.lower()}.md",
                  f"verification/{target.casefold()}/{sha.lower()}.md"]
    files = {name: present(root, issue / name) for name in names}
    if files["README.md"]:
        handoff = (root / issue / "README.md").read_text(encoding="utf-8")
        if verify.field_values(handoff, "Issue") != [url]:
            raise ValueError("Check the Issue URL in the private README.md before using this folder.")
    elif (root / issue).exists() and any((root / issue).iterdir()):
        raise ValueError("Existing records lack an issue handoff. Check their identity before using this folder.")
    lines = [url, f"In {repo} under {issue}/"]
    lines += [("Found " if exists else "Missing ") + name for name, exists in files.items()]
    if target:
        lines.append("Only the requested application and commit were checked. Other revisions are history.")
    lines.append("Read the verdict. Check the current revision, base, CI and validation.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ref")
    parser.add_argument("--product", required=True)
    parser.add_argument("--records", type=Path)
    parser.add_argument("--target")
    parser.add_argument("--sha")
    try:
        print(locate(**vars(parser.parse_args())))
    except (states.Stop, ValueError) as error:
        sys.exit(str(error))
    except (OSError, RuntimeError, subprocess.SubprocessError, KeyError, TypeError, AttributeError):
        sys.exit("Could not verify the private records clone. Check local paths and GitHub read access.")


if __name__ == "__main__":
    main()
