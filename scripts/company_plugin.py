"""Check the optional private plugin without importing or executing its content."""

import json
from pathlib import Path
from posixpath import normpath
import re
import tempfile

from schedule import unique_object


PLUGIN = "geekdojo-ai-os"
STARTER = PLUGIN + "-marketplace"
SKILLS = ("os-setup", "os-update", "os-view", "os-drift-audit", "welcome", "co-strategy", "co-branding",
          "co-design-system", "content-plan", "content-write", "content-review",
          "dev-story-create", "dev-bug-create", "dev-feature-create", "dev-epic-create",
          "dev-story", "dev-bug", "dev-feature", "dev-epic",
          "dev-story-close", "dev-bug-close", "dev-feature-close", "dev-epic-close")
CONFIG = ".ai-os/company-plugin.json"
CATALOGS = {
    "claude": (".claude-plugin/marketplace.json", f"./plugins/{PLUGIN}"),
    "codex": (".agents/plugins/marketplace.json", {"source": "local", "path": f"./plugins/{PLUGIN}"}),
}


def valid_name(name):
    return isinstance(name, str) and len(name) <= 64 and bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name))


def validate_skill(name, text):
    """Check required frontmatter fields, including folded descriptions used by private skills."""
    header, _, body = text.partition("\n---\n")
    names = re.findall(r"^name[ \t]*:(?=[ \t]|$)(.*)$", header, re.M)
    descriptions = re.findall(r"^description[ \t]*:(?=[ \t]|$)(.*(?:\n[ \t]+.*)*)", header, re.M)
    description = descriptions[0].strip() if len(descriptions) == 1 else ""
    if re.match(r"^[>|][-+]?(?:\n|$)", description):
        description = description.partition("\n")[2].strip()
    elif description.startswith(("#", "[", "{")) or description.lower() in ("null", "~", "true", "false"):
        description = ""
    if (not valid_name(name) or not header.startswith("---\n") or not body.strip()
            or len(names) != 1 or names[0].strip() not in (name, f'"{name}"', f"'{name}'")
            or not description.strip("\"' \t\n")
            or (description.startswith(('"', "'")) and not description.endswith(description[0]))
            or re.search(r"^(<{7}|>{7}) ", text, re.M)):
        raise ValueError(f"invalid skill header or body for {name}")


def _object(path):
    if path.is_symlink() or path.resolve() != path or not path.is_file():
        raise ValueError(f"missing or redirected {path.name}")
    value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if not isinstance(value, dict):
        raise ValueError(f"expected an object in {path.name}")
    return value


def catalog_entry(catalog, host, name):
    """Check both the name and the local source, leaving other registrations alone."""
    path = f"./plugins/{name}"
    expected = path if host == "claude" else {"source": "local", "path": path}
    entries = catalog.get("plugins")
    market = catalog.get("name")
    if (not isinstance(market, str) or (market != STARTER and not re.fullmatch(r"ai-os-[1-9][0-9]*", market))
            or not isinstance(entries, list)):
        raise ValueError(f"invalid marketplace in {CATALOGS[host][0]}")
    found = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError(f"invalid plugin entry in {CATALOGS[host][0]}")
        source = entry.get("source")
        local = source.get("path") if isinstance(source, dict) and source.get("source") == "local" else source
        same_path = isinstance(local, str) and normpath(local.replace("\\", "/")).casefold() == path[2:]
        if str(entry.get("name")).casefold() == name or same_path:
            if entry.get("skills", "./skills/") != "./skills/":
                raise ValueError(f"unexpected skill override for {name} in {CATALOGS[host][0]}")
            found.append((entry.get("name"), source))
    if found != [(name, expected)]:
        raise ValueError(f"expected one local {name} entry in {CATALOGS[host][0]}")


def catalogs(root):
    """Validate both sources together. Keep exact bytes for guarded edits."""
    result = {}
    for host, (relative, _) in CATALOGS.items():
        path = Path(root).absolute() / relative
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Missing or redirected marketplace at {relative}.")
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
        if not isinstance(data, dict):
            raise ValueError(f"Invalid marketplace at {relative}.")
        catalog_entry(data, host, PLUGIN)
        result[host] = relative, raw, data
    if len({data["name"] for _, _, data in result.values()}) != 1:
        raise ValueError("Claude Code and Codex marketplace names differ. Review both catalogs.")
    return result


def marketplace(root) -> str:
    """The two catalogs name a single team, independently of any company plugin."""
    return catalogs(root)["claude"][2]["name"]


def replace_catalog(path, expected, data):
    """Leave the original intact on a failed write."""
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        temporary = Path(out.name)
    try:
        temporary.write_bytes(data)
        if path.resolve() != path or path.read_bytes() != expected:
            raise ValueError("A catalog changed. Preview again.")
        temporary.chmod(path.stat().st_mode & 0o777)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def _rename(raw, catalog, target):
    """Change only the top-level name, preserving unrelated entries and formatting."""
    expected = dict(catalog, name=target)
    for match in re.finditer(rb'"' + STARTER.encode() + rb'"', raw):
        updated = raw[:match.start()] + json.dumps(target).encode() + raw[match.end():]
        if json.loads(updated) == expected:
            return updated
    raise ValueError("Use the literal starter marketplace name in both catalog files.")


def identify(root, repo_id: int, apply: bool = False) -> str:
    """Give the verified team repository a stable marketplace on both hosts."""
    if type(repo_id) is not int or repo_id < 1:
        raise ValueError("Use the positive numeric GitHub repository ID.")
    root = Path(root).absolute()
    target = f"ai-os-{repo_id}"
    current = catalogs(root)
    validate(root)
    name = current["claude"][2]["name"]
    if name == target:
        return target
    if name != STARTER:
        raise ValueError(f"The marketplace {name} already belongs to another repository.")
    changes = [(root / rel, raw, _rename(raw, data, target)) for rel, raw, data in current.values()]
    if not apply:
        return target
    written = []
    try:
        for path, before, after in changes:
            replace_catalog(path, before, after)
            written.append((path, before, after))
        if marketplace(root) != target:
            raise ValueError("A marketplace changed during setup. Review both catalogs.")
    except (OSError, ValueError):
        for path, before, after in reversed(written):
            if path.resolve() == path and path.is_file() and path.read_bytes() == after:
                replace_catalog(path, after, before)
        raise
    return target


def check_skills(root, name, skills):
    directory = root / "plugins" / name / "skills"
    if directory.resolve() != directory or not directory.is_dir():
        raise ValueError(f"missing or redirected skills folder for {name}")
    actual = {path.name for path in directory.iterdir() if path.is_dir() or path.is_symlink()}
    diff = actual.symmetric_difference(skills)
    if diff:
        raise ValueError(f"check the {name} skill inventory for {', '.join(sorted(diff))}")
    for page in directory.rglob("SKILL.md"):
        if page.parent.name not in skills or page.parent.parent != directory:
            raise ValueError(f"unexpected skill file {page.relative_to(root)}")
    for skill in skills:
        for folder in (".agents/skills", ".claude/skills"):
            if (root / folder / skill / "SKILL.md").exists():
                raise ValueError(f"duplicate local skill in {folder}/{skill}")
        page = directory / skill / "SKILL.md"
        if page.resolve() != page or not page.is_file():
            raise ValueError(f"missing or redirected {name}/skills/{skill}/SKILL.md")
        validate_skill(skill, page.read_text(encoding="utf-8"))


def validate(root):
    """Return the verified company plugin inventory, or None if this team hasn't opted in."""
    root = Path(root).resolve()
    config = root / CONFIG
    if not config.exists() and not config.is_symlink():
        return None
    settings = _object(config)
    name, skills = settings.get("name"), settings.get("skills")
    if (set(settings) != {"name", "skills"} or not valid_name(name)
            or name in (PLUGIN, STARTER, *SKILLS)
            or not isinstance(skills, list) or not skills or not all(map(valid_name, skills))
            or len(set(skills)) != len(skills) or set(skills).intersection((PLUGIN, *SKILLS))):
        raise ValueError(f"check {CONFIG} for invalid, duplicate or reserved names")
    plugin = root / "plugins" / name
    if (plugin.is_symlink() or plugin.resolve() != plugin or not plugin.is_dir()
            or any(p.is_symlink() for p in plugin.rglob("*"))):
        raise ValueError(f"expected a local plugins/{name} directory without symlinks")
    versions = set()
    for host, (_, _, catalog) in catalogs(root).items():
        catalog_entry(catalog, host, name)
        manifest = _object(plugin / f".{host}-plugin/plugin.json")
        version = manifest.get("version")
        author = manifest.get("author")
        default = "./skills/" if host == "claude" else None
        if (manifest.get("name") != name or manifest.get("skills", default) != "./skills/"
                or not isinstance(version, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version)
                or not isinstance(author, dict) or not isinstance(author.get("name"), str) or not author["name"].strip()
                or not isinstance(manifest.get("description"), str) or not manifest["description"].strip()):
            raise ValueError(f"check the {host} manifest for {name}, including the local skills path")
        versions.add(version)
    if len(versions) != 1:
        raise ValueError(f"Claude Code and Codex versions differ for {name}")
    check_skills(root, name, skills)
    return {**settings, "version": versions.pop()}
