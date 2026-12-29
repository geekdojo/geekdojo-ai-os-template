"""Verify this trusted AI OS checkout. Application builds and tests run separately."""

import argparse
from datetime import date
import json
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from autonomy import validate as check_autonomy
import branding
import brain_links
from brain_links import links
from brain_paths import BRIEF_TEMPLATES, brain_pages, is_brain_page
import company_plugin
from company_plugin import CATALOGS, PLUGIN, SKILLS
import datever
from boards import TRACKER, validate as check_boards
from preferences import load as load_preferences
from recipes.decisions import check as check_decisions
from schedule import unique_object

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = (
    "VERSION",
    f"plugins/{PLUGIN}/hooks/hooks.json", f"plugins/{PLUGIN}/hooks/register.tsx",
    f"plugins/{PLUGIN}/types/index.d.ts", f"plugins/{PLUGIN}/tests/board.test.tsx",
    "AGENTS.md", "CLAUDE.md", ".github/ISSUE_TEMPLATE/story.md", ".github/ISSUE_TEMPLATE/work.md",
    ".github/ISSUE_TEMPLATE/feature.md", ".github/ISSUE_TEMPLATE/epic.md",
    ".github/workflows/ai-os.yml", ".github/workflows/gitleaks.yml", ".github/workflows/secret-scan.yml",
    ".github/actions/plugin-checks/action.yml", ".github/actions/plugin-checks/package.json",
    ".github/actions/plugin-checks/package-lock.json",
    "index.md", "programs.md", "company/index.md", "branding/index.md",
    "engineering/principles.md", "engineering/standard-exceptions.md", "decisions/template.md",
    *BRIEF_TEMPLATES, ".ai-os/autonomy.json", ".ai-os/preferences.json", ".ai-os/boards.json",
    "templates/branding.md", "templates/strategy.md", "templates/plan.md", "templates/record.md",
    "templates/work.md", "templates/review.md", "templates/exception.md", "templates/setup-examples.md",
) + tuple("process/" + name + ".md" for name in (
    "releasing", "updating", "branding", "drift-audit", "autonomy", "scheduling", "checks", "rules",
    "setup", "bootstrap", "company-plugins", "creating-work", "boards", "closeout", "records", "dependencies",
)) + tuple("scripts/" + name for name in (
    "company_plugin.py", "company_setup.py",
    "datever.py", "plugin_ci.py", "check_hosts.py", "updates.py", "upgrade.py", "branding.py", "design_system.py", "preferences.py",
    "view.py", "design_view.py", "design-view/index.html", "design-view/style.css", "design-view/app.js",
    "autonomy.py", "review_diff.py", "review_worktree.py", "verify.py", "brain_links.py", "brain_paths.py",
    "checks.py", "schedule.py", "boards.py", "states.py", "closeout.py", "records.py", "dependencies.py",
    "frontier.py", "examples/queue.json", "examples/expense.py", "recipes/decisions.py", "recipes/regression.py",
)) + tuple("scripts/tests/test_" + name + ".py" for name in (
    "company_plugin", "company_setup",
    "datever", "plugin_ci", "hosts", "updates", "upgrade", "branding", "design_system", "preferences", "view", "design_view",
    "autonomy", "review_diff", "review_worktree", "brain_links", "boards", "states", "closeout", "records",
    "dependencies", "frontier", "schedule", "checks", "recipes", "bundle",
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
    if (root / ".ai-os/knowledge").exists() or (root / ".ai-os/knowledge").is_symlink():
        raise ValueError("finish the brain migration in the upgrade preview. Review .ai-os/knowledge before continuing")
    pages = set(root.glob("*.md"))
    pages.update(brain_pages(root))
    for folder in ("process", "templates", "scripts", "plugins", ".github", "releases"):
        pages.update((root / folder).rglob("*.md"))
    for page in sorted(pages):
        if page.resolve() != page:
            raise ValueError(f"replace the redirected page {page.relative_to(root)} with an ordinary Markdown file")
        finished(page.relative_to(root).as_posix(), page.read_text(encoding="utf-8", errors="replace"))
    template = "decisions/template.md"
    check_decision_record(template, read(root, template), template=True)
    load_preferences(root)
    check_boards(metadata(root, ".ai-os/boards.json"))
    check_autonomy(metadata(root, ".ai-os/autonomy.json"))
    hooks = metadata(root, f"plugins/{PLUGIN}/hooks/hooks.json")
    if hooks.get("modules") != ["./register.tsx"]:
        raise ValueError("list only ./register.tsx in the Claude Code board module array in hooks/hooks.json")
    versions = set()
    for host, (catalog_file, _) in CATALOGS.items():
        company_plugin.catalog_entry(metadata(root, catalog_file), host, PLUGIN)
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

    datever.check(root)
    company_plugin.check_skills(root, PLUGIN, SKILLS)
    company_plugin.validate(root)
    return sorted(pages)


def active(root, name):
    if not is_brain_page(Path(name)):
        raise ValueError(f"expected a team brain page, got {name}")
    text = read(root, name)
    if "{{FILL}}" in text:
        raise ValueError(f"complete the placeholders in {name}")
    return text


def records(page, folder, *, brain=None):
    """During verification compare the direct links with all briefs, including unlisted ones."""
    pattern = folder + r"/[A-Za-z0-9][A-Za-z0-9_-]*\.md"
    found = {link for link in links(page) if link.startswith(folder + "/") and link not in BRIEF_TEMPLATES}
    for link in sorted(found):
        if not re.fullmatch(pattern, link):
            raise ValueError(f"replace {link} in programs.md with a direct {folder}/<slug>.md link")
    if brain is not None:
        directory = brain / folder
        if directory.is_symlink():
            raise ValueError(f"replace the redirected {folder}/ folder with an ordinary directory")
        for path in sorted(directory.rglob("*.md")):
            name = path.relative_to(brain).as_posix()
            if name in BRIEF_TEMPLATES:
                continue
            if not re.fullmatch(pattern, name):
                raise ValueError(f"move {name} to {folder}/<slug>.md and link it from programs.md")
            if name not in found:
                raise ValueError(f"unlisted {name}. Add a visible [{path.stem}]({name}) link to programs.md")
    if not found:
        raise ValueError(f"add direct {folder}/<slug>.md links in programs.md")
    return found


def brain_started(root):
    """The same CI command works before setup and on the very first setup push."""
    return (
        any(page.relative_to(root).as_posix() not in BRIEF_TEMPLATES
            for folder in ("products", "programs") for page in (root / folder).rglob("*.md"))
        or any(p.name != "template.md" for p in (root / "decisions").glob("*.md"))
        or bool(metadata(root, ".ai-os/boards.json")["boards"])
        or any("{{FILL}}" not in read(root, file)
               for file in ("programs.md", "engineering/principles.md"))
    )


def field_values(brief, label):
    """Only visible fields can register destinations. Ignore comments and example code."""
    marker = re.compile(rf"^ {{0,3}}- \*\*{re.escape(label)}\*\*[ \t]*—[ \t]*(.*)$", re.I)
    original = brief.splitlines()
    values = []
    # Keep literal backticks for validation. Link indexing replaces code spans
    # with the word "code", which could itself be a real repository name.
    for number, line in brain_links.source_lines(brief):
        if match := marker.match(line):
            # Allow a trailing note, but never join a name across an HTML comment.
            if not original[number - 1].startswith(line.rstrip()):
                raise ValueError(f"move comments outside the {label} field on line {number}")
            values.append(match[1].strip())
    return values


def board_field(brief, label, pattern):
    values = field_values(brief, label)
    return len(values) == 1 and re.fullmatch(pattern, values[0], re.I | re.ASCII)


def repositories(brief):
    """Return the default issue repository, application sources and all valid issue locations."""
    defaults = field_values(brief, "Issue tracker")
    if len(defaults) > 1:
        raise ValueError("give the product one default Issue tracker in its brief")
    apps = set()
    for source in field_values(brief, "Source"):
        match = re.match(rf"https://github\.com/({TRACKER})/?(?=$|[\s,])", source, re.ASCII | re.I)
        if match:
            apps.add(match[1].casefold())
    issues = defaults + field_values(brief, "Issue repository")
    if any(not re.fullmatch(TRACKER, repo) or repo.split("/")[1] in (".", "..") for repo in [*issues, *apps]):
        raise ValueError("give each issue repository in the product brief a plain OWNER/REPO name")
    default = defaults[0].casefold() if defaults else None
    return default, apps, apps | {repo.casefold() for repo in issues}


def records_repositories(products):
    """Keep optional evidence stores out of every product's issue and application map."""
    stores = {}
    for slug, brief in products.items():
        entries = field_values(brief, "Development records")
        if not entries:
            continue
        repo = entries[0].casefold()
        if len(entries) != 1 or not re.fullmatch(TRACKER, repo) or repo.split("/")[1] in (".", "..", ".git"):
            raise ValueError(f"Use one plain OWNER/REPO for Development records in products/{slug}.md")
        stores[slug] = repo
    if stores:
        names = set(stores.values())
        for brief in products.values():
            if names & repositories(brief)[2]:
                raise ValueError("Development records must be separate from every application and issue repository.")
    return stores


def check_autonomy_repositories(policy, products):
    if not policy["repositories"] and not policy["stories"]:
        return
    apps, issues = set(), set()
    for brief in products.values():
        _, sources, registered = repositories(brief)
        apps.update(sources)
        issues.update(registered)
    for repo in policy["repositories"]:
        if repo.casefold() not in apps:
            raise ValueError(f"autonomy.json repository {repo} needs a Source in an indexed product brief")
    for story in policy["stories"]:
        if story.split("#")[0].casefold() not in issues:
            raise ValueError(f"autonomy.json story {story} needs a repository registered in an indexed product brief")


def check_decision_record(path, text, *, template=False):
    """Validate attribution and return the declared scope, never an inferred reason."""
    lines = [line.strip() for line in brain_links.visible_lines(text)]
    required = ("Decision", "Owner's words", "Rationale", "Applies to")
    labels = (*required, "Agent inference", "Owner", "Date")
    # Recognize common typos and duplicates, but require the template's actual fields.
    marker = re.compile(r"^[-+*]\s+[*_]*(" + "|".join(labels) + r")(?=[*_:]|\s+[-–—])", re.I | re.ASCII)
    matches = {label: [] for label in labels}
    for line in lines:
        line = re.sub(r"(?i)^([-+*]\s+[*_]*owner)’s words", r"\1's words", line)
        if match := marker.match(line):
            matches[match[1].capitalize()].append(line)

    def field(label):
        prefix = f"- **{label}** " + ("" if label in ("Owner", "Date", "Applies to") else "— ")
        entries = matches[label]
        value = entries[0][len(prefix):].strip() if len(entries) == 1 and entries[0].startswith(prefix) else ""
        if value in ("", "—"):
            raise ValueError(f"use one {prefix}value in {path}")
        return value

    if template:
        for label in required:
            if field(label) != "{{FILL}}":
                raise ValueError(f"restore the {label} placeholder in {path}")
        return

    # Preserve previous records without treating their prose as a quote or a reason.
    previous = ("## Decision and consequences" in lines and "## What the owner decided" not in lines
                and not any(matches[label] for label in ("Owner's words", "Rationale", "Agent inference"))
                and not any(line.startswith("- **Decision** —") for line in matches["Decision"]))
    if previous and not matches["Date"]:
        found = re.search(r"\b\d{4}-\d{2}-\d{2}\b", "\n".join(lines))
        stamp = found.group() if found else ""
    else:
        stamp = field("Date")
    try:
        if date.fromisoformat(stamp).isoformat() != stamp:
            raise ValueError
    except ValueError:
        raise ValueError(f"add the decision date (YYYY-MM-DD) to {path}") from None
    if previous and not matches["Applies to"]:
        return None
    scope = field("Applies to")
    # An unparsed continuation could silently omit one of the owner's products.
    for i, line in enumerate(lines[:-1]):
        if line == matches["Applies to"][0] and lines[i+1] and not lines[i+1].startswith(("-", "#")):
            raise ValueError(f"keep Applies to links on one line in {path}")
    if previous:
        return scope
    if not links(scope):
        raise ValueError(f"link the applicable product or program briefs in Applies to in {path}")
    field("Owner")
    field("Decision")
    words = field("Owner's words")
    if words != "Not recorded" and (words[0] + words[-1] not in ('""', '“”') or not words[1:-1].strip()):
        raise ValueError(f"use a direct quote in double quotes or Not recorded for Owner's words in {path}")
    reason = field("Rationale")
    if reason != "Not stated" and not re.fullmatch(r"Owner (stated|confirmed) — \S.*", reason):
        raise ValueError(f"use Owner stated — reason, Owner confirmed — reason or Not stated for Rationale in {path}")
    if matches["Agent inference"]:
        field("Agent inference")
    return scope


def decision_targets(path, scope, briefs):
    """Only targets named in Applies to are authoritative. Links elsewhere are context."""
    if scope is None:
        # Old custom forms sometimes omitted scope. Never extend these across products.
        products = {name for name in briefs if name.startswith("products/")}
        if len(products) == 1:
            return products
    else:
        target = r"\[[^\[\]\n]+\]\(\.\./(?:programs|products)/[A-Za-z0-9][A-Za-z0-9_-]*\.md\)"
        if re.fullmatch(target + r"(?:\s*,\s*" + target + r")*", scope):
            targets = {ref[3:] for ref in links(scope)}
            if targets and targets <= briefs.keys():
                return targets
        # Earlier forms used plain names. Only an unambiguous, exact slug is safe.
        names = {name for name in briefs if Path(name).stem.casefold() == scope.casefold()}
        if len(names) == 1:
            return names
    raise ValueError(f"list the applicable product or program links on one Applies to line in {path}, "
                     "separated by commas")


def check_decision_scope(scopes, programs, products):
    """A program decision is discoverable through its brief. Members need no duplicate entry."""
    briefs = {**programs, **products}
    refs = {path: links(text) for path, text in briefs.items()}
    # Prefer the membership fields. A passing mention in a dependency is not membership.
    # Older, free-form briefs establish membership through reciprocal links.
    members = {}
    for path, text in briefs.items():
        label = "Products" if path in programs else "Program and owner"
        values = field_values(text, label)
        members[path] = links("\n".join(values)) if values else refs[path]
    memberships = {}
    for path in products:
        targets = {ref[3:] for ref in members[path] if ref.startswith("../programs/")}
        if not targets or not targets <= programs.keys():
            raise ValueError(f"link an indexed program from {path} using ../programs/")
        memberships[path] = {program for program in targets if "../" + path in members[program]}

    declared = {}
    for decision, scope in scopes.items():
        declared[decision] = decision_targets(decision, scope, briefs)
        for target in sorted(declared[decision]):
            if "../" + decision not in refs[target]:
                raise ValueError(f"link ../{decision} from {target}, named in Applies to")
    # A missing backlink would otherwise hide an inherited choice until a
    # product explicitly cites it. Check both directions for covered programs.
    shared = {name for targets in declared.values() for name in targets if name in programs}
    for program in sorted(shared):
        for path in products:
            if ("../" + program in members[path]) != ("../" + path in members[program]):
                raise ValueError(f"confirm membership for {path} and {program}. Link the member and program "
                                 "in both briefs or correct the membership fields")
    for path, text in briefs.items():
        applicable = {path} | memberships.get(path, set())
        for decision in brain_links.decision_references(path, text):
            if decision not in declared:
                raise ValueError(f"only cite indexed numbered decisions in {path}, found {decision}")
            if not applicable & declared[decision]:
                raise ValueError(f"{decision} does not apply to {path}. Check Applies to or remove the citation")


def check_principles(rules):
    """Only actual rule headings establish an ID. Repeated citations are legitimate."""
    seen = {}
    for number, line in brain_links.source_lines(rules):
        # A colon, emphasis or a code span must not disguise a repeated ID.
        match = re.match(r"^ {0,3}###[ \t]+[*_`\[]*([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+)(?![A-Za-z0-9-])", line)
        if not match:
            continue
        key = match[1]
        if key in seen:
            raise ValueError(f"engineering/principles.md:{number} duplicate engineering principle ID {key} "
                             f"from line {seen[key]}. Confirm which rule each citation means with the owner")
        if not line[match.end():].strip(" \t*_`:·.—–-#"):
            raise ValueError(f"engineering/principles.md:{number} give {key} a title")
        seen[key] = number
    if not seen:
        raise ValueError("add an engineering principle in engineering/principles.md with a unique ID "
                         "and title in a level-three heading")


# Old starter text can survive an upgrade, even in a copied HTML comment.
# Match the starter wording, never a customer's product name or adopted TEST-01.
SETUP_MATERIAL = re.compile(
    r"(?<![\w-])EXAMPLE-|templates/setup-examples\.md\b"
    r"|\*\*TEST-01 · Check what the user gets back\.\*\*"
    r"|for example, `### TEST-01 Check saved values`"
    r"|For example, a delivery operations program could include a dispatch dashboard"
    r"|using relative paths such as `programs/delivery\.md` and `products/dispatch\.md`"
    r"|Example for two products: \[Dispatch\]"
    r"|^## EX-NNNN · Short reason"
)


def check_setup_material(root, pages):
    for page in sorted(pages):
        name = page.relative_to(root).as_posix()
        if name in BRIEF_TEMPLATES or name == "decisions/template.md":
            continue
        text = page.read_text(encoding="utf-8")
        if name in ("engineering/standard-exceptions.md", "company/index.md", "branding/index.md") and "{{FILL}}" in text:
            raise ValueError(f"complete the placeholders in {name}")
        for number, line in enumerate(text.splitlines(), 1):
            if SETUP_MATERIAL.search(line):
                raise ValueError(f"{name}:{number} contains a setup example or reference. "
                                 "Record the owner's approved choice with a team ID where needed, "
                                 "or remove the example and its citations")


def check_brain(root):
    index = active(root, "index.md")
    if not {"programs.md", "engineering/principles.md"} <= links(index):
        raise ValueError("link the program tree and engineering principles from index.md")
    rules = active(root, "engineering/principles.md")
    pages = list(brain_pages(root))
    brain_links.check(root, pages)
    check_setup_material(root, pages)
    check_principles(rules)

    # The template is indexed alongside real decisions. Never count it as one.
    read(root, "decisions/template.md")
    files = {p.name for p in (root / "decisions").glob("*.md")}
    decisions = {"decisions/" + f for f in files if f != "template.md"}
    check_decisions(brain_links.visible_text(index), files)
    scopes = {}
    for path in sorted(decisions):
        if not re.fullmatch(r"decisions/[0-9]{4}-[A-Za-z0-9][A-Za-z0-9_-]*\.md", path):
            raise ValueError(f"expected a numbered decision, e.g. decisions/0001-ownership.md: {path}")
        scopes[path] = check_decision_record(path, active(root, path))
    # Two sessions can each take the next number and both push.
    numbers = sorted(Path(path).name[:4] for path in decisions)
    twice = sorted({number for number in numbers if numbers.count(number) > 1})
    if twice:
        raise ValueError(f"two decisions share number {', '.join(twice)}. Give the later one the next free number")

    tree = active(root, "programs.md")
    programs = records(tree, "programs", brain=root)
    program_briefs = {path: active(root, path) for path in programs}
    product_paths = records(tree, "products", brain=root)
    product_briefs = {path: active(root, path) for path in product_paths}
    check_decision_scope(scopes, program_briefs, product_briefs)
    products = {Path(path).stem: brief for path, brief in product_briefs.items()}
    # The index opts a team in. A draft or a commented example stays inactive.
    if "company/strategy.md" in links(index):
        strategy = active(root, "company/strategy.md")
        for ref in links(strategy):
            target = ref.removeprefix("../")
            if target.startswith(("programs/", "products/")) and target not in programs | product_paths:
                raise ValueError(f"company/strategy.md refers to an unregistered program or product: {ref}")
    policy = metadata(root, ".ai-os/autonomy.json")
    check_autonomy(policy, products)
    check_autonomy_repositories(policy, products)
    records_repositories(products)
    branding.validate(index, products, lambda name: active(root, name))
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
        pages = check_bundle(ROOT)
        require_brain = args.brain or brain_started(ROOT)
        if require_brain:
            check_brain(ROOT)
            pages = [page for page in pages if not is_brain_page(page.relative_to(ROOT))]
        # Also cover the starter and the guides linked from the brain on every CI run.
        brain_links.check(ROOT, pages)
        subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "scripts/tests"],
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
