"""Connect approved AI OS projects on this computer. Preview first, then repeat with --apply."""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
import check_hosts
import company_plugin as company
import project_settings as settings
from session import active, check_activation, checkout, directory, git, inventory, profile, registry, resolve
import verify

ROOT = Path(__file__).resolve().parents[1]
HOSTS = ("claude", "codex")
RESOLVER = "resolve-v1.py"


def run(cwd, *args, env=None):
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True,
                            stdin=subprocess.DEVNULL, timeout=210 if args[0] == "gh" else 60)
    if result.returncode:
        raise ValueError(f"Check {' '.join(args[:3])} in {cwd} before retrying.")
    return result.stdout


def github(repo):
    data = json.loads(run(ROOT, "gh", "api", "--hostname", "github.com", "repos/" + repo))
    if (data.get("full_name", "").lower() != repo or data.get("visibility") not in ("internal", "private")
            or type(data.get("id")) is not int or data["id"] < 1):
        raise ValueError("Verify a private or internal team repository without redirects.")
    return data["id"]


def product_for(brain, repo, selected):
    tree = verify.read(brain, "programs.md")
    matches = [Path(path).stem for path in verify.records(tree, "products", brain=brain)
               if repo in verify.repositories(verify.active(brain, path))[1]]
    if selected and selected in matches:
        return selected
    if len(matches) == 1 and not selected:
        return matches[0]
    if not matches:
        raise ValueError("Register this origin as a Source in the indexed product brief first.")
    raise ValueError("Choose --product from " + ", ".join(sorted(matches)))


def sources(host, cwd):
    data = json.loads(run(cwd, host, "plugin", "marketplace", "list", "--json"))
    rows = data if host == "claude" else data["marketplaces"]
    return [(r["name"], r.get("path" if host == "claude" else "root")) for r in rows]


def source_matches(host, cwd, market, brain):
    try:
        paths = [p for name, p in sources(host, cwd) if name == market]
    except ValueError:
        if host != "codex" or brain.exists():
            raise
        # Even "marketplace list" can fail if the checkout is gone. Require the
        # original local registration in this exact profile before touching it.
        raw = settings._read(profile(host) / "config.toml")
        catalogs = settings._parse(raw.decode("utf-8"))["marketplaces"]
        entry = catalogs.get(market)
        if not entry or entry.get("source_type") != "local":
            raise
        paths = [entry.get("source")]
    if paths and paths != [str(brain)]:
        raise ValueError(f"{market} already has a different source. Check the existing connection first.")
    return bool(paths)


def verify_activation(host, team, market):
    for where in team["projects"]:
        check_activation(host, Path(where), team, market)
    if active(host, directory(host)):
        raise ValueError("Check for user-wide AI OS plugins. Migrate them before continuing.")


def project_settings(folder, host, market, names, enable, apply, *, exclude_only=False):
    relative = ".claude/settings.local.json" if host == "claude" else ".codex/config.toml"
    if git(folder, "ls-files", "--", relative):
        raise ValueError(f"{folder / relative} is tracked. Use a brain session or ask the repository owner.")
    change = settings.configure(folder, host, market, names, enable=enable)
    if enable:
        # Keep machine-specific settings out of commits, including in linked worktrees.
        exclude = Path(git(folder, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude"))
        if exclude.resolve() != exclude or (exclude.exists() and exclude.stat().st_nlink != 1):
            raise ValueError("Check the local Git exclude path.")
        if apply:
            rule = "/" + relative
            if not exclude.exists() or rule not in exclude.read_text(encoding="utf-8").splitlines():
                exclude.parent.mkdir(exist_ok=True)
                with exclude.open("a", encoding="utf-8") as out:
                    out.write("\n" + rule + "\n")
            git(folder, "check-ignore", "--", relative)
    if apply and change and not exclude_only:
        settings.configure(folder, host, market, names, enable=enable, apply=True)


def write_registry(host, teams):
    folder = directory(host)
    with tempfile.NamedTemporaryFile(dir=folder, delete=False, mode="w", encoding="utf-8") as out:
        json.dump(teams, out, indent=2)
        out.write("\n")
    Path(out.name).replace(folder / "projects.json")


@contextmanager
def locked(host, apply):
    if not apply:
        yield
        return
    folder = directory(host)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = folder / "changing"
    try:
        lock.mkdir(mode=0o700)
    except FileExistsError:
        raise ValueError(f"Another change is pending. Check {lock} before retrying.") from None
    try:
        yield
    finally:
        lock.rmdir()


def install_resolver(host, apply):
    for src, target in (("session.py", RESOLVER), ("brain_links.py", "brain-links-v1.py")):
        path = directory(host) / target
        source = (ROOT / "scripts" / src).read_bytes()
        if path.is_symlink() or (path.exists() and path.read_bytes() != source):
            raise ValueError(f"Review the local routing helper at {path}. Do not overwrite another version.")
        if apply and not path.exists():
            with path.open("xb") as out:
                out.write(source)


def stage_codex(brain, market, names, company_info):
    # 'codex plugin add' writes enabled=true to the user config, even when previously disabled.
    # Stage the CLI's own install outside the user's profile. Publish only verified version directories.
    base = profile("codex") / "plugins/cache" / market
    if base.resolve() != base:
        raise ValueError("Check the Codex plugin cache location.")
    with tempfile.TemporaryDirectory(dir=directory("codex")) as scratch:
        home = Path(scratch).resolve()
        env = check_hosts.profile(home)
        run(brain, "codex", "plugin", "marketplace", "add", "./", env=env)
        for name in names:
            run(brain, "codex", "plugin", "add", f"{name}@{market}", env=env)
            version = verify.metadata(brain, f"plugins/{name}/.codex-plugin/plugin.json")["version"]
            if not isinstance(version, str) or not re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", version):
                raise ValueError("Check the plugin version before copying it.")
            cache = home / ".codex/plugins/cache" / market / name / version
            skills = company.SKILLS if name == company.PLUGIN else company_info["skills"]
            check_hosts.check_copy(brain / "plugins" / name, cache, "codex", skills)
            if any(p.is_symlink() for p in cache.rglob("*")):
                raise ValueError("Refusing redirected files in the staged plugin.")
            target = base / name / version
            if target.resolve() != target:
                raise ValueError("Check the installed plugin location.")
            # Codex picks the newest cached version, including after a rollback.
            # Swap only this plugin's generated version directories. Leave other
            # installations and any unexpected files alone.
            previous = home / ("previous-" + name)
            if target.parent.exists():
                for item in target.parent.iterdir():
                    if (item.is_symlink() or not item.is_dir()
                            or not re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", item.name)):
                        raise ValueError(f"Unexpected cache entry in {target.parent}. Review before refreshing.")
                target.parent.rename(previous)
            else:
                base.mkdir(parents=True, exist_ok=True)
            try:
                cache.parent.rename(target.parent)
            except OSError:
                if previous.exists() and not target.parent.exists():
                    previous.rename(target.parent)
                raise


def check_projects(team):
    for path, binding in team["projects"].items():
        folder = Path(path)
        actual, current = checkout(folder)
        if actual != folder or any(binding[key] != value for key, value in current.items()):
            raise ValueError(f"Recheck the origin and location of {folder}.")
        if path != team["root"]:
            product_for(Path(team["root"]), current["repo"], binding["product"])


def check_local(host):
    """Check the current installation after pulling the team branch. No GitHub requests."""
    brain, origin = checkout(ROOT)
    market = company.marketplace(ROOT)
    team = registry(host).get(market)
    if (brain != ROOT or not team or team["root"] != str(ROOT) or team.get("pending")
            or team["projects"][str(ROOT)] != origin or not source_matches(host, ROOT, market, ROOT)):
        raise ValueError("Verify the registered team and marketplace before refreshing any plugins.")
    installed = active(host, ROOT)
    if set(installed) != {name + "@" + market for name in team["plugins"]}:
        raise ValueError("Check for disabled or unexpected plugins before refreshing this team.")
    for name in team["plugins"]:
        expected = verify.metadata(ROOT, f"plugins/{name}/.{host}-plugin/plugin.json")["version"]
        current = installed[f"{name}@{market}"]
        if current != expected:
            raise ValueError(f"{market} uses {name} {expected}. This {host} connection has {current}. "
                             f"Preview python3 scripts/installations.py connect {host} in the team checkout. "
                             "Refresh only with approval and verify in a fresh session.")


def connect(args, teams):
    host = args.host
    brain, origin = checkout(ROOT)
    if brain != ROOT or (args.initialize or args.company) and args.project:
        raise ValueError("Start in the primary brain and connect it before binding an application.")
    repo_id = github(origin["repo"])
    market = company.identify(brain, repo_id)
    if company.marketplace(brain) != market and not args.initialize:
        raise ValueError("Ask the owner to initialize both catalogs and share the change first.")
    old = teams.get(market)
    if old and old["root"] != str(brain):
        raise ValueError("This installation belongs to another checkout. Review its registration first.")
    if args.project and (not old or old.get("pending")):
        raise ValueError("Finish connecting the brain before binding an application.")
    info = company.validate(brain)
    names = list(old["plugins"]) if old else [company.PLUGIN]
    if args.company or len(names) > 1:
        if not info or len(names) > 1 and names[1:] != [info["name"]]:
            raise ValueError("Review the company's configured plugin and existing registration.")
        names = [company.PLUGIN, info["name"]]
    projects = dict(old["projects"]) if old else {str(brain): origin}
    for path in list(projects):
        if path != str(brain) and not Path(path).exists():
            print(f"Retire the missing project entry for {path}.")
            del projects[path]
    if args.project:
        folder, app = checkout(args.project.resolve(strict=True))
        if folder != args.project.resolve() or folder == brain or app["repo"] == origin["repo"]:
            raise ValueError("Use the root of a separate application checkout or linked worktree.")
        if any(app["common"] == source["common"] for key, other in teams.items() if key != market
               for source in other["projects"].values()):
            raise ValueError("This worktree belongs to another team's clone. Use that team or a separate clone.")
        product = product_for(brain, app["repo"], args.product)
        entry = dict(app, product=product)
        if str(folder) in projects and projects[str(folder)] not in (entry, dict(entry, pending=True)):
            raise ValueError("This project is already bound. Review it or use a separate clone.")
        projects[str(folder)] = entry
    if any(item.get("pending") for item in projects.values()):
        raise ValueError("Finish the pending project connection or disconnect before making other changes.")
    team = {"root": str(brain), "projects": projects, "plugins": names, "pending": True}
    check_projects(team)
    if any(set(projects).intersection(other["projects"]) for key, other in teams.items() if key != market):
        raise ValueError("This checkout is already connected to another team. Use a separate clone.")
    found = source_matches(host, brain, market, brain)
    if found and not old:
        raise ValueError("An unmanaged registration already exists. Review its source and scope first.")
    install_resolver(host, False)
    project_only = args.project is not None
    targets = [str(folder)] if project_only else list(projects)
    if host == "codex" and not project_only:
        settings.codex_defaults(market, names)
    print(f"{origin['repo']} · {market} · {host}")
    for name in names:
        version = verify.metadata(brain, f"plugins/{name}/.{host}-plugin/plugin.json")["version"]
        print(f"Use {name} {version}")
    if args.initialize:
        print("Assign the verified ID in both tracked marketplace catalogs.")
    for where in targets:
        project_settings(Path(where), host, market, names, True, False)
        print(f"Enable local project settings and Git exclusions in {where}")
    if project_only:
        print("Reuse the verified brain connection for this project.")
    else:
        print(f"Register the local source, plugin cache and session resolver under {profile(host)}")
    if not args.apply:
        return
    if active(host, directory(host)):
        raise ValueError("A user-wide AI OS plugin is active. Review the legacy installation first.")
    identifiers = {name + "@" + market for name in names}
    for path in targets:
        if active(host, Path(path)).keys() - identifiers:
            raise ValueError(f"Another AI OS plugin is enabled in {path}. Review inherited settings.")
    if project_only:
        # Starting a new worktree must not reinstall plugins or pause existing sessions.
        if not found:
            raise ValueError("Reconnect the brain first.")
        verify_activation(host, dict(team, projects={str(brain): origin}), market)
        project_settings(folder, host, market, names, True, True, exclude_only=True)
        # Journal this path before activation. An interrupted attempt stays
        # recoverable by disconnect, while other bound projects can keep working.
        team.pop("pending")
        projects[str(folder)] = dict(entry, pending=True)
        teams[market] = team
        write_registry(host, teams)
        with settings.verified_activation(folder, host, market, names):
            verify_activation(host, dict(team, projects={str(folder): entry}), market)
            projects[str(folder)] = entry
            write_registry(host, teams)
        print("Verified. Open a fresh session in this project.")
        return
    if args.initialize:
        company.identify(brain, repo_id, apply=True)
    install_resolver(host, True)
    teams[market] = team
    write_registry(host, teams)
    if host == "codex":
        settings.codex_defaults(market, names, apply=True)
        stage_codex(brain, market, names, info)
    if not found:
        run(brain, host, "plugin", "marketplace", "add", "./")
    if not source_matches(host, brain, market, brain):
        raise ValueError("The assistant did not register this source.")
    for where in projects:
        project_settings(Path(where), host, market, names, True, True)
    if host == "claude":
        current = inventory(host, brain)
        for name in names:
            key = name + "@" + market
            expected = verify.metadata(brain, f"plugins/{name}/.claude-plugin/plugin.json")["version"]
            if key not in current:
                run(brain, host, "plugin", "install", key, "--scope", "local")
            elif current[key].get("version") != expected:
                run(brain, host, "plugin", "update", key, "--scope", "local")
    verify_activation(host, team, market)
    team.pop("pending")
    write_registry(host, teams)
    print("Verified. Open a fresh session in a connected project.")


def market_plugins(host, cwd, market, brain):
    """Both hosts can remove every plugin with the marketplace. Count disabled installs too."""
    suffix = "@" + market
    keys = set()
    if host == "codex":
        config = settings._read(cwd / "config.toml") or b""
        keys.update(settings._parse(config.decode("utf-8")).get("plugins", {}))
        cache = cwd / "plugins/cache" / market
        if cache.resolve() != cache:
            raise ValueError("Review this marketplace cache before removal.")
        if cache.exists():
            keys.update(item.name + suffix for item in cache.iterdir())
    if host != "codex" or brain.exists():
        keys.update(inventory(host, cwd))
    return {key for key in keys if key.endswith(suffix)}


def disconnect(args, teams):
    host, market = args.host, args.market
    if market not in teams:
        raise ValueError("Choose a registered marketplace from list.")
    team = teams[market]
    brain = Path(team["root"])
    names = team["plugins"]
    cwd = profile(host)
    found = source_matches(host, cwd, market, brain)
    if found:
        expected = {name + "@" + market for name in names}
        installed = market_plugins(host, cwd, market, brain)
        if installed - expected:
            raise ValueError("Other plugins use this marketplace. Review those installations first.")
    print(f"Disconnect only {market} in {host} at {brain}. Plugins: {', '.join(names)}.")
    print("The host can delete cached plugin data. Repositories and records stay in place.")
    present = []
    for where, binding in team["projects"].items():
        folder = Path(where)
        if not folder.exists():
            print(f"Missing folder. Remove stale activation before reopening a restored copy of {folder}.")
            continue
        actual, current = checkout(folder)
        if actual != folder or any(binding[k] != v for k, v in current.items()):
            raise ValueError(f"The checkout changed at {folder}. Check it before removing settings.")
        project_settings(folder, host, market, names, False, False)
        print(f"Remove project activation in {folder}")
        present.append(folder)
    if not args.apply:
        return
    team["pending"] = True
    write_registry(host, teams)
    if found and host == "claude" and brain in present:
        for name in reversed(names):
            key = name + "@" + market
            if key in inventory(host, brain):
                run(brain, host, "plugin", "uninstall", key, "--scope", "local", "--keep-data")
    for folder in present:
        project_settings(folder, host, market, names, False, True)
    if found:
        if host == "codex":
            for name in reversed(names):
                key = name + "@" + market
                # Listing installed plugins can fail when a local marketplace folder has disappeared.
                if key in installed:
                    run(cwd, host, "plugin", "remove", key)
        if market_plugins(host, cwd, market, brain) - expected:
            raise ValueError("Marketplace contents changed. Review before removing it.")
        extra = ["--scope", "user"] if host == "claude" else []
        run(cwd, host, "plugin", "marketplace", "remove", market, *extra)
    if source_matches(host, cwd, market, brain) or any(
            key.endswith("@" + market) for key in inventory(host, cwd)):
        raise ValueError("Review the remaining host registration before completing removal.")
    del teams[market]
    write_registry(host, teams)
    print("Disconnected. Close existing sessions for this team.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("connect", "disconnect", "list", "resolve", "check-local"):
        cmd = commands.add_parser(name, allow_abbrev=False)
        cmd.add_argument("host", choices=HOSTS)
        if name in ("connect", "disconnect"):
            cmd.add_argument("--apply", action="store_true")
        if name == "connect":
            cmd.add_argument("--initialize", action="store_true")
            cmd.add_argument("--company", action="store_true")
            cmd.add_argument("--product")
        if name in ("connect", "resolve"):
            cmd.add_argument("--project", type=Path)
        if name == "disconnect":
            cmd.add_argument("--market", required=True)
    args = parser.parse_args(argv)
    if args.command == "check-local":
        check_local(args.host)
    elif args.command == "resolve":
        result = resolve(args.host, args.project or Path.cwd())
        if not source_matches(args.host, ROOT, result["market"], Path(result["brain"])):
            raise ValueError("Missing marketplace. Reconnect before continuing.")
        print(json.dumps(result, indent=2))
    elif args.command == "list":
        print(json.dumps(registry(args.host), indent=2))
    else:
        if args.command == "connect" and args.product and not args.project:
            parser.error("--product requires --project")
        with locked(args.host, args.apply):
            teams = registry(args.host)
            (connect if args.command == "connect" else disconnect)(args, teams)
            if not args.apply:
                print("Preview only. Repeat with --apply after approval.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        sys.exit(f"Check this installation before proceeding. {error}")
