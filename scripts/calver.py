"""Check a CalVer bundle or prepare a new one locally. No Git or network operations."""

import argparse
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = tuple(f"plugins/geekdojo-ai-os/.{host}-plugin/plugin.json" for host in ("claude", "codex"))
REPO = "geekdojo/geekdojo-ai-os-template"
NOTES = "release-notes.md"
GUIDE = "upgrade-guide-for-agents.md"


def parse(version):
    """Only bare, canonical YYYY.MM.MICRO names may identify a release."""
    if not isinstance(version, str) or not re.fullmatch(r"[1-9][0-9]{3}\.(?:0[1-9]|1[0-2])\.(?:0|[1-9][0-9]*)", version):
        raise ValueError("Use YYYY.MM.MICRO with a two-digit month and an unpadded sequence starting at 0.")
    return tuple(map(int, version.split(".")))


def plugin_version(version):
    # Both assistants get three integer components, without leading zeros.
    return ".".join(map(str, parse(version)))


def installed_key(version):
    # This untagged snapshot was briefly available through Use this template.
    # Only accept it on the input side of a first upgrade, never as a tag.
    if version == "2026.12.26.1":
        return (0, 0, 0)
    return parse(version)


def guide_url(version):
    return f"https://github.com/{REPO}/blob/{version}/releases/{version}/{GUIDE}"


def read(root, name):
    path = root / name
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"Missing or redirected release file {name}")
    return path.read_text(encoding="utf-8")


def current(root, *, installed=False):
    text = read(Path(root).resolve(), "VERSION").removesuffix("\n")
    if installed:
        installed_key(text)
    else:
        parse(text)
    return text


def document(root, version, file):
    name = f"releases/{version}/{file}"
    text = read(root, name)
    if (not text.startswith("# ") or version not in text.splitlines()[0]
            or re.search(r"(?m)^[<=>]{7}|\{\{FILL\}\}|\b(TODO|FIXME|TBD)\b", text)):
        raise ValueError(f"Add a versioned title and finish {name}")
    if not any(line.strip() and not line.startswith(("#", "[", "<!--")) for line in text.splitlines()):
        raise ValueError(f"Write the body of {name}")
    return text


def check(root=ROOT):
    root = Path(root).resolve()
    version = current(root)
    for name in MANIFESTS:
        manifest = json.loads(read(root, name))
        if not isinstance(manifest, dict) or manifest.get("version") != plugin_version(version):
            raise ValueError(f"Match {name} to VERSION using {plugin_version(version)}")
    notes = document(root, version, NOTES)
    if f"]({guide_url(version)})" not in notes:
        raise ValueError("Link the agent upgrade guide at the exact release tag in the notes")
    guide = document(root, version, GUIDE)
    for heading in ("Upgrade", "Verify", "Rollback"):
        match = re.search(rf"^## {heading}[ \t]*\n(.*?)(?=^## |\Z)", guide, re.M | re.S)
        if not match or not match[1].strip():
            raise ValueError(f"Write the {heading} section of {GUIDE}")
    return version


def release_month(value):
    if not re.fullmatch(r"[1-9][0-9]{3}-[0-9]{2}", value):
        raise argparse.ArgumentTypeError("Choose the UTC release month as YYYY-MM.")
    return date.fromisoformat(value + "-01")


def next_version(previous, day):
    year, month, micro = parse(previous)
    target = (day.year, day.month)
    if target < (year, month):
        raise ValueError("Choose a release month on or after the recorded month.")
    return f"{day:%Y.%m}.{micro + 1 if target == (year, month) else 0}"


def stage(root, day):
    """Prepare a new set of files, keeping every existing release directory intact."""
    root = Path(root).resolve()
    old = check(root)
    version = next_version(old, day)
    folder = root / "releases" / version
    if folder.resolve() != folder or folder.exists():
        raise ValueError(f"Refusing to replace or follow {folder}")
    updated = {}
    for name in MANIFESTS:
        text = read(root, name)
        pattern = rf'("version"\s*:\s*)"{re.escape(plugin_version(old))}"'
        result, count = re.subn(pattern, rf'\g<1>"{plugin_version(version)}"', text)
        if count != 1:
            raise ValueError(f"Expected a single plugin version in {name}")
        updated[name] = result
    folder.mkdir()
    (folder / NOTES).write_text(
        f"# Geekdojo AI OS {version}\n\n{{{{FILL}}}} Describe changes, impact and owner choices.\n\n"
        f"[Upgrade guide for agents]({guide_url(version)})\n\n"
        "[Sponsor Geekdojo on GitHub](https://github.com/sponsors/geekdojo) to help fund maintenance and testing.\n",
        encoding="utf-8")
    (folder / GUIDE).write_text(
        f"# Upgrade to Geekdojo AI OS {version}\n\n"
        "## Upgrade\n\n{{FILL}} State prerequisites, preservation rules, steps and owner decisions.\n\n"
        "## Verify\n\n{{FILL}} List commands, expected outcomes and stop conditions.\n\n"
        "## Rollback\n\n{{FILL}} Explain how to restore the previous version and check the result.\n",
        encoding="utf-8")
    for name, text in updated.items():
        (root / name).write_text(text, encoding="utf-8")
    (root / "VERSION").write_text(version + "\n", encoding="utf-8")
    return version


def release_check(version, approved, day, published):
    if version != approved or parse(version)[:2] != (day.year, day.month):
        raise ValueError("The approved version must match VERSION and the UTC publication month.")
    if not isinstance(published, list):
        raise ValueError("Provide the list of stable release tags.")
    previous = max(published, key=parse, default=None)
    expected = next_version(previous, day) if previous else f"{day:%Y.%m}.0"
    if version != expected:
        raise ValueError(f"Expected {expected} as the next stable release.")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modes = cli.add_subparsers(dest="mode", required=True)
    staging = modes.add_parser("stage", help="prepare a new local release candidate")
    staging.add_argument("month", nargs="?", type=release_month, help="YYYY-MM, defaults to the current UTC month")
    checking = modes.add_parser("check", help="verify metadata without changing anything")
    checking.add_argument("--release", help="also check the approved version and UTC release month")
    checking.add_argument("--published", type=json.loads, default=[], help="JSON array of stable tags")
    args = cli.parse_args(argv)
    today = datetime.now(timezone.utc).date()
    try:
        if args.mode == "stage":
            version = stage(ROOT, args.month or today)
            print(f"Prepared {version} locally. Complete both files in releases/{version}/ and run python3 scripts/verify.py.")
        else:
            version = check(ROOT)
            if args.release is not None:
                release_check(version, args.release, today, args.published)
            print(f"CalVer {version} verified. Plugin version {plugin_version(version)}.")
    except (ValueError, OSError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
