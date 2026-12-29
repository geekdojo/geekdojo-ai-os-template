"""Check the core and optional company plugin in two disposable CLI profiles. No model calls."""

import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import company_plugin
import datever
from verify import PLUGIN, ROOT, SKILLS, check_bundle


MARKET = PLUGIN + "-marketplace"
IDENTIFIER = f"{PLUGIN}@{MARKET}"


def profile(home):
    """Do not inherit credentials, a signed-in profile or an existing marketplace."""
    for folder in (".codex", ".claude", "tmp"):
        (home / folder).mkdir()
    return {
        "PATH": os.environ["PATH"], "HOME": str(home), "TMPDIR": str(home / "tmp"),
        "CODEX_HOME": str(home / ".codex"), "CLAUDE_CONFIG_DIR": str(home / ".claude"),
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "DISABLE_AUTOUPDATER": "1",
        "GIT_CONFIG_NOSYSTEM": "1", "CI": "1", "NO_COLOR": "1",
    }


def check_copy(source, installed, host, skills=None):
    """Codex reports plugin status but does not enumerate individual skills."""
    if installed.resolve() != installed:
        raise ValueError(f"{host} redirected the installed plugin")
    files = {f"skills/{name}/SKILL.md" for name in (SKILLS if skills is None else skills)}
    if {p.relative_to(installed).as_posix() for p in installed.glob("skills/*/SKILL.md")} != files:
        raise ValueError(f"{host} installed a different skill inventory for {source.name}")
    files.add(f".{host}-plugin/plugin.json")
    if host == "claude" and source.name == PLUGIN:
        files.update(("hooks/hooks.json", "hooks/register.tsx"))
    for name in sorted(files):
        path = installed / name
        if path.resolve() != path or path.read_bytes() != (source / name).read_bytes():
            raise ValueError(f"{host} installed a different copy of {source.name}/{name}")


def smoke(host, home, version, company=None):
    env = profile(home)

    def plugin(*args):
        return subprocess.run([host, "plugin", *args], cwd=ROOT, env=env, check=True,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=60).stdout

    claude = host == "claude"
    expected = [(PLUGIN, version, SKILLS)]
    if company:
        expected.append((company["name"], company["version"], company["skills"]))
        if claude:
            plugin("validate", "--strict", "./plugins/" + company["name"])
    plugin("marketplace", "add", "./")
    markets = json.loads(plugin("marketplace", "list", "--json"))
    rows = markets if claude else markets["marketplaces"]
    source = "path" if claude else "root"
    if [row.get(source) for row in rows if row["name"] == MARKET] != [str(ROOT)]:
        raise ValueError(f"{host} did not register the marketplace from the candidate checkout")

    # Install from the same local catalog, then check both are enabled together.
    for name, _, _ in expected:
        plugin("install" if claude else "add", f"{name}@{MARKET}")
    inventory = json.loads(plugin("list", "--json"))
    rows = inventory if claude else inventory["installed"]
    key = "id" if claude else "pluginId"
    for name, release, skills in expected:
        identifier = f"{name}@{MARKET}"
        matches = [row for row in rows if row[key] == identifier]
        if len(matches) != 1 or matches[0].get("enabled") is not True or matches[0].get("version") != release:
            raise ValueError(f"{host} did not enable exactly one {identifier} at {release}")

        installed = home / f".{host}" / "plugins/cache" / MARKET / name / release
        check_copy(ROOT / "plugins" / name, installed, host, skills)
        if claude:
            details = plugin("details", identifier)
            found = re.search(r"^\s*Skills \((\d+)\) +(.+)$", details, re.MULTILINE)
            if not found or int(found[1]) != len(skills) or set(found[2].split(", ")) != set(skills):
                raise ValueError(f"Claude Code did not discover the expected skills for {name}")
        print(f"{host} enabled {identifier} {release} with {len(skills)} matching installed skills")


def main():
    check_bundle(ROOT)
    version = datever.plugin_version(datever.current(ROOT))
    company = company_plugin.validate(ROOT)
    for host in ("claude", "codex"):
        with tempfile.TemporaryDirectory(prefix="ai-os-host-") as folder:
            smoke(host, Path(folder).resolve(), version, company)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Host installation check failed. {error}") from None
