"""Read-only local AI OS routing. Also installed standalone. Only import the standard library."""

import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys


def profile(host):
    name = "CLAUDE_CONFIG_DIR" if host == "claude" else "CODEX_HOME"
    folder = Path(os.environ.get(name) or Path.home() / ("." + host))
    if not folder.is_absolute():
        raise ValueError(f"Use an absolute {name}.")
    return folder.resolve()


def directory(host):
    folder = profile(host) / "geekdojo-ai-os"
    if folder.is_symlink():
        raise ValueError("Check the local AI OS registry location.")
    return folder


def distinct(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate entries in AI OS settings.")
    return data


def registry(host):
    path = directory(host) / "projects.json"
    if path.is_symlink():
        raise ValueError("Check the local AI OS registry file.")
    if not path.exists():
        return {}
    teams = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=distinct)
    if not isinstance(teams, dict):
        raise ValueError("Check the AI OS registry.")
    for market, team in teams.items():
        if (not re.fullmatch(r"ai-os-[1-9][0-9]*", market) or not isinstance(team, dict)
                or not isinstance(team.get("projects"), dict) or team.get("root") not in team["projects"]
                or not isinstance(team.get("plugins"), list) or not team["plugins"]
                or team["plugins"][0] != "geekdojo-ai-os"
                or any(not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", n) for n in team["plugins"])):
            raise ValueError("Invalid AI OS registration.")
        for key, entry in team["projects"].items():
            if (not Path(key).is_absolute() or not isinstance(entry, dict)
                    or not isinstance(entry.get("common"), str) or not isinstance(entry.get("repo"), str)):
                raise ValueError("Invalid AI OS project registration.")
    return teams


def git(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", *args], cwd=root, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=5, check=True).stdout.strip()


def checkout(folder):
    root = Path(git(folder, "rev-parse", "--show-toplevel")).resolve(strict=True)
    common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve(strict=True)
    url = git(root, "remote", "get-url", "origin")
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                         r"([a-z0-9][a-z0-9-]*/[a-z0-9_.-]+?)(?:\.git)?/?", url, re.I | re.ASCII)
    if not match or match[1].split("/")[1] in (".", ".."):
        raise ValueError("Check the GitHub origin before connecting this checkout.")
    return root, {"repo": match[1].lower(), "common": str(common)}


def inventory(host, cwd):
    output = subprocess.run([host, "plugin", "list", "--json"], cwd=cwd, capture_output=True,
                            text=True, stdin=subprocess.DEVNULL, timeout=10, check=True)
    data = json.loads(output.stdout)
    rows = data if host == "claude" else data["installed"]
    key = "id" if host == "claude" else "pluginId"
    return {item[key]: item for item in rows}


def active(host, cwd):
    return {name: row["version"] for name, row in inventory(host, cwd).items()
            if row.get("enabled") and (name.startswith("geekdojo-ai-os@")
                                      or "@ai-os-" in name or name.endswith("@geekdojo-ai-os-marketplace"))}


def check_activation(host, cwd, team, market):
    expected = {}
    for name in team["plugins"]:
        manifest = Path(team["root"]) / "plugins" / name / f".{host}-plugin/plugin.json"
        if manifest.resolve() != manifest:
            raise ValueError("Check the installed plugin manifest path.")
        expected[f"{name}@{market}"] = json.loads(manifest.read_text(encoding="utf-8"),
                                                  object_pairs_hook=distinct)["version"]
    if active(host, cwd) != expected:
        raise ValueError(f"Check project trust, plugin versions and activation in {cwd}. "
                         "Resolve conflicts before opening a new session, then repeat connect.")


def resolve(host, folder):
    root, identity = checkout(folder)
    teams = registry(host)
    matches = [(name, team, team["projects"][str(root)]) for name, team in teams.items()
               if str(root) in team["projects"]]
    if not matches:
        parents = [name for name, team in teams.items() for project in team["projects"].values()
                   if project["common"] == identity["common"] and project["repo"] == identity["repo"]]
        if len(set(parents)) == 1:
            raise ValueError(f"Connect this linked worktree to its parent installation {parents[0]} first.")
        options = {name for name, team in teams.items() for project in team["projects"].values()
                   if project["repo"] == identity["repo"]}
        if len(options) > 1:
            raise ValueError("Shared repository. Choose a team and connect this checkout explicitly.")
        if options:
            raise ValueError("Known origin, new checkout. Connect this project before starting a session.")
        raise ValueError("No team is connected here. Open a trusted brain or use welcome.")
    if len(matches) != 1:
        raise ValueError("Ambiguous project. Choose the intended brain before continuing.")
    market, team, project = matches[0]
    if team.get("pending") or project.get("pending"):
        raise ValueError("Finish the pending connect or disconnect before starting work.")
    brain = Path(team["root"])
    actual, source = checkout(brain) if brain != root else (root, identity)
    for binding, current in ((project, identity), (team["projects"][str(brain)], source)):
        if any(binding[k] != current[k] for k in current):
            raise ValueError("The project or brain changed. Recheck the registration with the owner.")
    if actual != brain:
        raise ValueError("The brain moved. Reconnect the verified source.")
    board = brain / ".ai-os/boards.json"
    if board.resolve() != board:
        raise ValueError("Check the board configuration path.")
    for file in (".agents/plugins/marketplace.json", ".claude-plugin/marketplace.json"):
        path = brain / file
        if path.resolve() != path or json.loads(path.read_text(encoding="utf-8"),
                                                object_pairs_hook=distinct).get("name") != market:
            raise ValueError("The registered brain and marketplace no longer match.")
    if root != brain:
        # Use the same Markdown parser as verification, even in the standalone
        # profile helper. Never import code from the application or team clone.
        parser = Path(__file__).with_name("brain-links-v1.py" if __name__ == "__main__" else "brain_links.py")
        if parser.resolve() != parser:
            raise ValueError("Check the routing helper location.")
        api = runpy.run_path(str(parser))
        slug = project["product"]
        if not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]*", slug):
            raise ValueError("Invalid product registration.")
        page = f"products/{slug}.md"
        tree, brief = brain / "programs.md", brain / page
        if (tree.resolve() != tree or brief.resolve() != brief
                or page not in api["links"](tree.read_text(encoding="utf-8"))
                or identity["repo"] not in api["repositories"](brief.read_text(encoding="utf-8"))[1]):
            raise ValueError("This team no longer registers this application for the selected product.")
    # A project can contain a narrower settings file. Check where the user
    # actually opened the session before allowing the board or a skill to run.
    check_activation(host, Path(folder).resolve(), team, market)
    return {"market": market, "team": source["repo"], "brain": str(brain), "project": str(root),
            "revision": git(brain, "rev-parse", "--verify", "HEAD"), "repository": identity["repo"],
            "product": project.get("product"), "plugins": team["plugins"]}


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] not in ("claude", "codex"):
            raise ValueError("Supply the assistant and project directory.")
        print(json.dumps(resolve(sys.argv[1], sys.argv[2]), ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        sys.exit(f"Cannot resolve AI OS. {error}")
