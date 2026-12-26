"""Verify this trusted AI OS checkout. Application builds and tests run separately."""

import argparse
from datetime import date
import json
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from boards import validate as check_boards
from recipes.decisions import check as check_decisions
from schedule import unique_object

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = "geekdojo-ai-os"
SKILLS = ("os-setup", "welcome", "create-story", "create-feature", "create-epic",
          "dev-issue", "dev-feature", "dev-epic")
CATALOGS = {
    "claude": (".claude-plugin/marketplace.json", f"./plugins/{PLUGIN}"),
    "codex": (".agents/plugins/marketplace.json", {"source": "local", "path": f"./plugins/{PLUGIN}"}),
}
REQUIRED = (
    f"plugins/{PLUGIN}/hooks/hooks.json", f"plugins/{PLUGIN}/hooks/register.tsx",
    f"plugins/{PLUGIN}/types/index.d.ts", f"plugins/{PLUGIN}/tests/board.test.tsx",
    "AGENTS.md", "CLAUDE.md", ".github/ISSUE_TEMPLATE/story.md",
    ".github/ISSUE_TEMPLATE/feature.md", ".github/ISSUE_TEMPLATE/epic.md",
    ".github/workflows/ai-os.yml", ".github/workflows/gitleaks.yml",
) + tuple(".ai-os/" + name for name in (
    "verify.py", "checks.py", "schedule.py", "scheduling.md", "checks.md", "rules.md", "setup.md",
    "bootstrap.md", "creating-work.md", "boards.json", "boards.py", "boards.md", "tests/test_boards.py",
    "states.py", "tests/test_states.py", "templates/plan.md",
    "knowledge/index.md", "knowledge/decisions/template.md", "knowledge/engineering-principles.md",
    "knowledge/programs.md", "knowledge/standard-exceptions.md", "templates/product.md",
    "templates/program.md", "templates/record.md", "templates/work.md", "templates/review.md",
    "examples/queue.json", "examples/expense.py", "recipes/decisions.py", "recipes/regression.py",
    "tests/test_schedule.py", "tests/test_checks.py", "tests/test_recipes.py", "tests/test_bundle.py",
))


def read(root, name):
    path = root / name
    if not path.is_relative_to(root) or ".." in path.parts or path.resolve() != path:
        raise ValueError(f"refusing redirected path {name}")
    if not path.is_file() or not (text := path.read_text(encoding="utf-8")).strip():
        raise ValueError(f"missing or empty {name}")
    return finished(name, text)


def finished(name, text):
    """Agents merge the brain without a review, so catch a merge that was never finished."""
    if re.search(r"^(<{7}|>{7}) ", text, re.M):
        raise ValueError(f"finish the merge in {name}. Conflict markers are still in it. "
                         "If they are only an example, indent them by four spaces")
    return text


def metadata(root, name):
    value = json.loads(read(root, name), object_pairs_hook=unique_object)
    if not isinstance(value, dict):
        raise ValueError(f"expected an object in {name}")
    return value


def check_bundle(root):
    for name in REQUIRED:
        read(root, name)
    for folder in (".ai-os", "plugins", ".github"):
        for page in sorted((root / folder).rglob("*.md")):
            finished(page.relative_to(root).as_posix(), page.read_text(encoding="utf-8", errors="replace"))
    for page in sorted(root.glob("*.md")):
        finished(page.name, page.read_text(encoding="utf-8", errors="replace"))
    check_boards(metadata(root, ".ai-os/boards.json"))
    hooks = metadata(root, f"plugins/{PLUGIN}/hooks/hooks.json")
    if hooks.get("modules") != ["./register.tsx"]:
        raise ValueError("list only ./register.tsx in the Claude Code board module array in hooks/hooks.json")
    versions = set()
    for host, (catalog_file, source) in CATALOGS.items():
        catalog = metadata(root, catalog_file)
        plugins = catalog.get("plugins")
        if (catalog.get("name") != PLUGIN + "-marketplace" or not isinstance(plugins, list)
                or [p.get("source") for p in plugins if isinstance(p, dict)
                    and p.get("name") == PLUGIN] != [source]):
            raise ValueError(f"expected one local {PLUGIN} entry in {catalog_file}")

        manifest = metadata(root, f"plugins/{PLUGIN}/.{host}-plugin/plugin.json")
        version = manifest.get("version")
        if manifest.get("name") != PLUGIN or not isinstance(version, str) or not version.strip():
            raise ValueError(f"invalid {host} plugin name or version")
        interface = manifest if host == "claude" else manifest.get("interface")
        if not isinstance(interface, dict) or interface.get("displayName") != "Geekdojo AI OS":
            raise ValueError(f"wrong {host} plugin display name")
        # Claude Code discovers skills/ by default. Codex declares it explicitly.
        default = "./skills/" if host == "claude" else None
        if manifest.get("skills", default) != "./skills/":
            raise ValueError(f"invalid {host} skills directory")
        versions.add(version)
    if len(versions) != 1:
        raise ValueError("Claude Code and Codex plugin versions differ")

    for skill in SKILLS:
        for folder in (".agents/skills", ".claude/skills"):
            if (root / folder / skill / "SKILL.md").exists():
                raise ValueError(f"duplicate local skill in {folder}/{skill}")
        text = read(root, f"plugins/{PLUGIN}/skills/{skill}/SKILL.md")
        header, _, body = text.partition("\n---\n")
        if (not header.startswith("---\n") or f"name: {skill}" not in header.splitlines()
                or not re.search(r"^description:[ \t]+\S", header, re.M) or not body.strip()):
            raise ValueError(f"invalid skill header or body for {skill}")


def active(root, name):
    text = read(root, ".ai-os/knowledge/" + name)
    if "{{FILL}}" in text:
        raise ValueError(f"complete the placeholders in {name}")
    return text


def links(markdown):
    """Inline .md links, as used by the templates. Ignore optional fragments."""
    return set(re.findall(r"\[[^\]\n]+\]\(([^()#\n]+\.md)(?:#[^()\n]*)?\)", markdown))


def records(page, folder):
    found = {link for link in links(page) if link.startswith(folder + "/")}
    if not found or any(not re.fullmatch(folder + r"/[A-Za-z0-9][A-Za-z0-9_-]*\.md", link)
                        for link in found):
        raise ValueError(f"expected direct {folder}/<slug>.md links in programs.md")
    return found


def brain_started(root):
    """The same CI command works before setup and on the very first setup push."""
    knowledge = root / ".ai-os/knowledge"
    return (
        (knowledge / "products").exists() or (knowledge / "programs").exists()
        or any(p.name != "template.md" for p in (knowledge / "decisions").glob("*.md"))
        or bool(metadata(root, ".ai-os/boards.json")["boards"])
        or any("{{FILL}}" not in read(root, ".ai-os/knowledge/" + file)
               for file in ("programs.md", "engineering-principles.md"))
    )


def board_field(brief, label, pattern):
    """Match one named product field, never a source link elsewhere in the brief."""
    values = re.findall(rf"^[ \t]*- \*\*{label}\*\*[ \t]*—[ \t]*(.*)$", brief, re.M | re.I)
    return len(values) == 1 and re.fullmatch(pattern, values[0].strip(), re.I | re.ASCII)


def check_brain(root):
    index = active(root, "index.md")
    if not {"programs.md", "engineering-principles.md"} <= links(index):
        raise ValueError("link the program tree and engineering principles from knowledge/index.md")
    rules = active(root, "engineering-principles.md")
    if not re.search(r"^### [A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+[ \t]+\S", rules, re.M):
        raise ValueError("add an engineering principle with an ID, e.g. ### TEST-01 Check the result")

    # The template is indexed alongside real decisions. Never count it as one.
    read(root, ".ai-os/knowledge/decisions/template.md")
    files = {p.name for p in (root / ".ai-os/knowledge/decisions").glob("*.md")}
    check_decisions(index, files)
    decisions = {"decisions/" + f for f in files if f != "template.md"}
    if not decisions:
        raise ValueError("link a numbered decision from knowledge/index.md")
    for path in decisions:
        if not re.fullmatch(r"decisions/[0-9]{4}-[A-Za-z0-9][A-Za-z0-9_-]*\.md", path):
            raise ValueError(f"expected a numbered decision, e.g. decisions/0001-ownership.md: {path}")
        stamp = re.search(r"\b\d{4}-\d{2}-\d{2}\b", active(root, path))
        if not stamp:
            raise ValueError(f"add the decision date (YYYY-MM-DD) to {path}")
        date.fromisoformat(stamp.group())
    # Two sessions can each take the next number and both push.
    numbers = sorted(Path(path).name[:4] for path in decisions)
    twice = sorted({number for number in numbers if numbers.count(number) > 1})
    if twice:
        raise ValueError(f"two decisions share number {', '.join(twice)}. Give the later one the next free number")

    tree = active(root, "programs.md")
    programs = records(tree, "programs")
    for program in programs:
        active(root, program)
    products = {Path(path).stem: active(root, path) for path in records(tree, "products")}
    for slug, brief in products.items():
        product = f"products/{slug}.md"
        refs = links(brief)
        for targets, kind in ((programs, "program"), (decisions, "decision")):
            cited = {ref[3:] for ref in refs if ref.startswith("../" + kind + "s/")}
            if not cited or not cited <= targets:
                raise ValueError(f"link an indexed {kind} from {product} using ../{kind}s/")

    for board in check_boards(metadata(root, ".ai-os/boards.json")):
        slug = board["product"]
        if slug not in products:
            raise ValueError(f"board {slug} needs an indexed product with that exact filename stem")
        owner = re.escape(board["owner"])
        project = rf"https://github\.com/(users|orgs)/{owner}/projects/{board['number']}/?"
        if not board_field(products[slug], "GitHub Project", project):
            raise ValueError(f"set one matching GitHub Project URL in products/{slug}.md as shown in boards.md")
        if not board_field(products[slug], "Issue tracker", re.escape(board["tracker"])):
            raise ValueError(f"set one matching Issue tracker in products/{slug}.md as shown in boards.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--brain", action="store_true", help="require linked records even on a blank starter")
    args = parser.parse_args()
    try:
        check_bundle(ROOT)
        require_brain = args.brain or brain_started(ROOT)
        if require_brain:
            check_brain(ROOT)
        subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", ".ai-os/tests"],
                       cwd=ROOT, check=True, timeout=600)
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
        message = str(error).strip() or "Check the setup and try again"
        sys.exit(f"Verification failed. {message[0].upper()}{message[1:].rstrip('.')}.")
    if require_brain:
        print("AI OS bundle and brain structure passed. Application tests run separately.")
    else:
        print("STARTER ONLY. AI OS bundle passed. Run with --brain after setup.")


if __name__ == "__main__":
    main()
