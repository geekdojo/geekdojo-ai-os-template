"""Preview or create a team's first private skills plugin in this AI OS checkout."""

import argparse
import json
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
import company_plugin as company
from schedule import unique_object

ROOT = Path(__file__).resolve().parents[1]


def encoded(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()


def plan(root, name, author, draft):
    """Return the proposed files and the original catalogs. Never edit the bundled plugin."""
    if not company.valid_name(name) or name in (company.PLUGIN, company.PLUGIN + "-marketplace"):
        raise ValueError("Choose a distinct lowercase plugin name with letters, numbers and hyphens.")
    if not author.strip() or not author.isprintable():
        raise ValueError("Provide the company name on one line.")
    if draft.suffix != ".md" or not company.valid_name(draft.stem) or draft.stem in company.SKILLS:
        raise ValueError("Use a unique skill name as the filename, such as shift-handoff.md.")
    skill = draft.stem
    content = draft.read_text(encoding="utf-8")
    company.validate_skill(skill, content)
    folder = "plugins/" + name
    for relative in (company.CONFIG, folder):
        path = root / relative
        if path.resolve() != path or path.exists() or path.is_symlink():
            raise ValueError(f"Keep the existing or redirected {relative}. Review it before continuing.")
    for local in (".agents/skills", ".claude/skills"):
        if (root / local / skill / "SKILL.md").exists():
            raise ValueError("A local skill already has that name.")

    description = f"Shared private skills for {author}."
    manifest = {"name": name, "version": "0.1.0", "description": description, "author": {"name": author}}
    files = {
        company.CONFIG: encoded({"name": name, "skills": [skill]}),
        f"{folder}/skills/{skill}/SKILL.md": content.encode(),
        f"{folder}/.claude-plugin/plugin.json": encoded(manifest),
        f"{folder}/.codex-plugin/plugin.json": encoded(dict(manifest, skills="./skills/", interface={
            "displayName": author + " skills", "shortDescription": description,
            "developerName": author, "category": "Developer Tools",
        })),
    }
    originals = {}
    for host, (relative, _) in company.CATALOGS.items():
        path = root / relative
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Check the local catalog at {relative}.")
        originals[relative] = path.read_bytes()
        catalog = json.loads(originals[relative], object_pairs_hook=unique_object)
        if not isinstance(catalog, dict):
            raise ValueError(f"Check the existing AI OS registration in {relative}.")
        company.catalog_entry(catalog, host, company.PLUGIN)
        entries = catalog["plugins"]
        location = "./" + folder
        if any(p.get("name") == name or p.get("source") in (location, {"source": "local", "path": location})
               for p in entries):
            raise ValueError(f"An entry for this plugin already exists in {relative}.")
        if host == "claude":
            entries.append({"name": name, "source": location, "description": description})
        else:
            entries.append({"name": name, "source": {"source": "local", "path": location},
                            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                            "category": "Developer Tools"})
        files[relative] = encoded(catalog)

    # Validate both hosts together in isolation, including for a preview.
    with tempfile.TemporaryDirectory() as temporary:
        preview = Path(temporary).resolve()
        for relative, data in files.items():
            path = preview / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        company.validate(preview)
    return files, originals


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


def apply(root, name, files, originals):
    """Refuse an existing plugin, a redirected path or a catalog edited after planning."""
    folder = root / "plugins" / name
    for relative in files:
        path = root / relative
        if path.resolve() != path or path.is_symlink() or (relative not in originals and path.exists()):
            raise ValueError(f"Refusing to replace {relative}.")
    if any((root / rel).read_bytes() != original for rel, original in originals.items()):
        raise ValueError("A catalog changed. Preview again.")
    folder.mkdir()
    written = []
    try:
        for relative, data in files.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            if relative in originals:
                replace_catalog(path, originals[relative], data)
            else:
                with path.open("xb") as stream:
                    stream.write(data)
            written.append(relative)
        company.validate(root)
    except (OSError, ValueError):
        # Revert only our own completed writes, preserving any concurrent edits.
        for relative in reversed(written):
            path = root / relative
            if path.resolve() == path and path.is_file() and path.read_bytes() == files[relative]:
                if relative in originals:
                    replace_catalog(path, files[relative], originals[relative])
                else:
                    path.unlink()
        for path in [*sorted(folder.rglob("*"), reverse=True), folder]:
            if path.is_dir() and not path.is_symlink() and not any(path.iterdir()):
                path.rmdir()
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("name", help="company plugin name, e.g. dispatch-team")
    parser.add_argument("--author", required=True, help="company name")
    parser.add_argument("--skill", type=Path, required=True, help="reviewed Markdown file named after the skill")
    parser.add_argument("--apply", action="store_true", help="write the reviewed changes locally")
    args = parser.parse_args(argv)
    try:
        if Path.cwd().resolve() != ROOT:
            raise ValueError("Run python3 scripts/company_setup.py from the team AI OS root using its own copy.")
        files, originals = plan(ROOT, args.name, args.author.strip(), args.skill)
        print("Team checkout", ROOT)
        print("Company plugin", args.name, "0.1.0 with", args.skill.stem)
        for relative in files:
            print("Update" if relative in originals else "Create", relative)
        if args.apply:
            apply(ROOT, args.name, files, originals)
            print("Created locally. Review the diff and verify before sharing.")
        else:
            print("Preview only. Review the skill and paths before running again with --apply.")
    except (OSError, ValueError) as error:
        print(f"Company plugin setup stopped. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
