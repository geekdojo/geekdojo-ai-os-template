"""Exercise two independent installations with real CLIs in disposable profiles. No model or GitHub calls."""

import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from unittest.mock import patch

import check_hosts
import company_plugin as company
import company_setup
import installations as install


def repo(path, remote):
    path.mkdir(parents=True, exist_ok=True)
    def git(*args):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                       cwd=path, check=True, capture_output=True)
    git("init", "-q", "-b", "main")
    git("remote", "add", "origin", f"https://github.com/{remote}.git")
    git("commit", "--allow-empty", "-qm", "initial")
    return git


def synthetic_team(base, label):
    brain = base / label / "brain"
    repo(brain, label + "/brain")
    (brain / "scripts").mkdir()
    shutil.copyfile(install.ROOT / "scripts/session.py", brain / "scripts/session.py")
    # Use only core files, even on a customer's configured installation.
    shutil.copytree(install.ROOT / "plugins" / company.PLUGIN, brain / "plugins" / company.PLUGIN)
    for path, source in company.CATALOGS.values():
        catalog = brain / path
        catalog.parent.mkdir(parents=True)
        catalog.write_text(json.dumps({"name": company.STARTER, "owner": {"name": label}, "plugins": [
            {"name": company.PLUGIN, "source": source, "description": "Test core plugin"}]}))
    shutil.copyfile(install.ROOT / "scripts/brain_links.py", brain / "scripts/brain_links.py")
    (brain / ".ai-os").mkdir()
    draft = base / label / "handoff.md"
    draft.write_text("---\nname: handoff\ndescription: Draft the shift summary.\n---\nOnly for " + label + ".\n")
    files, originals = company_setup.plan(brain, "dispatch-team", label, draft)
    company_setup.apply(brain, "dispatch-team", files, originals)
    (brain / "products").mkdir()
    (brain / "products/store.md").write_text("- **Source** — https://github.com/shared/store\n")
    (brain / "programs.md").write_text("[Store](products/store.md)\n")
    app = base / label / "store"
    git = repo(app, "shared/store")
    git("worktree", "add", "-q", "-b", "story", str(base / label / "story"))
    return brain


def check(host, base):
    home = base / "home"
    home.mkdir()
    with patch.dict(os.environ, check_hosts.profile(home), clear=True), patch.object(
            install, "github", side_effect={"north/brain": 101, "south/brain": 202}.__getitem__):
        north, south = (synthetic_team(base, team) for team in ("north", "south"))
        unrelated = base / "unrelated"
        repo(unrelated, "elsewhere/app")
        if host == "codex":
            with (home / ".codex/config.toml").open("a") as config:
                for folder in (*north.parent.iterdir(), *south.parent.iterdir(), unrelated):
                    if folder.is_dir():
                        config.write(f'[projects."{folder}"]\ntrust_level = "trusted"\n')

        def cli(brain, command, *args):
            with patch.object(install, "ROOT", brain), contextlib.redirect_stdout(io.StringIO()) as out:
                install.main([command, host, *map(str, args)])
                return out.getvalue()

        # A team initialized from the untagged preview must be able to refresh
        # to CalVer even though the old plugin's first integer was larger.
        core = north / "plugins" / company.PLUGIN
        manifests = [core / f".{assistant}-plugin/plugin.json" for assistant in install.HOSTS]
        originals = {path: path.read_text() for path in manifests}
        version = json.loads(originals[manifests[0]])["version"]
        for path, text in originals.items():
            path.write_text(json.dumps({**json.loads(text), "version": "20261226.1.0"}))
        for brain in (north, south):
            cli(brain, "connect", "--initialize", "--apply")
            assert len(install.active(host, brain)) == 1
            if brain == north:
                key = f"{company.PLUGIN}@ai-os-101"
                assert install.active(host, north)[key] == "20261226.1.0"
                for path, text in originals.items():
                    path.write_text(text)
                cli(north, "connect", "--apply")
                assert install.active(host, north)[key] == version
                cli(north, "check-local")
            cli(brain, "connect", "--company", "--apply")
            for project in ("store", "story"):
                folder = brain.parent / project
                cli(brain, "connect", "--project", folder, "--apply")
                assert not install.git(folder, "status", "--porcelain")
        for brain, team in ((north, "north"), (south, "south")):
            for folder in (brain, brain.parent / "store", brain.parent / "story"):
                context = json.loads(cli(brain, "resolve", "--project", folder))
                assert context["brain"] == str(brain) and context["team"] == team + "/brain"
                assert context["product"] == (None if folder == brain else "store")
            cache = home / ("." + host) / "plugins/cache" / context["market"] / "dispatch-team"
            skills = list(cache.glob("*/skills/handoff/SKILL.md"))
            assert len(skills) == 1 and f"Only for {team}." in skills[0].read_text()
        # Refresh North's private plugin without changing South's identical plugin identifier.
        plugin = north / "plugins/dispatch-team"
        for assistant in install.HOSTS:
            path = plugin / f".{assistant}-plugin/plugin.json"
            path.write_text(path.read_text().replace("0.1.0", "0.2.0"))
        with (plugin / "skills/handoff/SKILL.md").open("a") as out:
            out.write("Updated.\n")
        cli(north, "connect", "--apply")
        assert install.active(host, north)["dispatch-team@ai-os-101"] == "0.2.0"
        assert install.active(host, south)["dispatch-team@ai-os-202"] == "0.1.0"
        # A rollback must select the lower version in this team only.
        for assistant in install.HOSTS:
            path = plugin / f".{assistant}-plugin/plugin.json"
            path.write_text(path.read_text().replace("0.2.0", "0.1.0"))
        skill = plugin / "skills/handoff/SKILL.md"
        skill.write_text(skill.read_text().removesuffix("Updated.\n"))
        cli(north, "connect", "--apply")
        assert install.active(host, north)["dispatch-team@ai-os-101"] == "0.1.0"
        assert not install.active(host, unrelated)
        if host == "codex":
            # An effective override in a nested directory cannot select another team.
            nested = north.parent / "store/nested"
            nested.mkdir()
            install.settings.configure(nested, host, "ai-os-202", [company.PLUGIN, "dispatch-team"],
                                       enable=True, apply=True)
            assert "dispatch-team@ai-os-202" in install.active(host, nested)
            try:
                cli(north, "resolve", "--project", nested)
            except ValueError as error:
                assert "activation" in str(error)
            else:
                raise AssertionError("Accepted a nested override from another team")
            shutil.rmtree(nested)
        # A completed story removes its worktree. Reconnect must retire that local entry.
        subprocess.run(["git", "worktree", "remove", str(north.parent / "story")], cwd=north.parent / "store", check=True)
        cli(north, "connect", "--apply")
        assert str(north.parent / "story") not in install.registry(host)["ai-os-101"]["projects"]
        if host == "codex":
            # Stay outside the trusted projects list. Ensure setup does not grant trust.
            untrusted = base / "untrusted"
            repo(untrusted, "shared/store")
            try:
                cli(north, "connect", "--project", untrusted, "--apply")
            except ValueError as error:
                assert "activation" in str(error)
            else:
                raise AssertionError("Unexpected activation in an untrusted repo")
            assert not (untrusted / ".codex/config.toml").exists()
            assert install.registry(host)["ai-os-101"]["projects"][str(untrusted)]["pending"]
            cli(north, "resolve", "--project", north)
        cli(north, "disconnect", "--market", "ai-os-101", "--apply")
        if host == "codex":
            with (home / ".codex/config.toml").open("a") as config:
                config.write(f'[projects."{untrusted}"]\ntrust_level = "trusted"\n')
            cli(north, "connect", "--company", "--apply")
            assert not install.active(host, untrusted)
            cli(north, "disconnect", "--market", "ai-os-101", "--apply")
        assert not install.active(host, north.parent / "store")
        cli(south, "resolve", "--project", south.parent / "story")
        south.rename(base / "moved")
        cli(north, "disconnect", "--market", "ai-os-202", "--apply")
        assert not install.registry(host) and not install.sources(host, unrelated)
        assert not install.active(host, unrelated)
        print(host, "passed the CalVer refresh, simultaneous teams, company skills, linked worktrees and both disconnect paths.")


if __name__ == "__main__":
    for host in install.HOSTS:
        with tempfile.TemporaryDirectory() as folder:
            check(host, Path(folder).resolve())
