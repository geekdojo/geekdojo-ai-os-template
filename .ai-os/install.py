"""Preview a project-local install from a trusted starter checkout. Never overwrite."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("os-setup", "dev-issue", "dev-feature", "dev-epic")
ROUTERS = ("AGENTS.md", "CLAUDE.md")
CONFIG = ".ai-os/project.json"
WORKFLOW = ".github/workflows/ai-os.yml"
# Only distribute named files from an unconfigured starter.
BUNDLE = (
    "install.py", "verify.py", "checks.py", "schedule.py", "scheduling.md", "checks.md",
    "rules.md", "setup.md", "knowledge/index.md", "knowledge/decisions/template.md",
    "templates/record.md", "templates/work.md", "templates/review.md",
    "examples/queue.json", "examples/expense.py",
    "tests/test_schedule.py", "tests/test_checks.py", "tests/test_bundle.py",
)
REQUIRED = tuple(f".ai-os/{name}" for name in BUNDLE) + tuple(
    f".{tool}/skills/{skill}/SKILL.md" for tool in ("agents", "claude") for skill in SKILLS
)


def checked(root, name):
    path = root
    for part in Path(name).parts:
        path = path / part
        if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
            raise ValueError(f"refusing link {path}")
        if path.exists() and path.resolve() != path:
            raise ValueError(f"redirected path {path}")
        if path.exists() and path != root / name and not path.is_dir():
            raise ValueError(f"expected directory {path}")
    if path.exists() and not path.is_file():
        raise ValueError(f"expected regular file {path}")
    return path


def plan(target, with_ci):
    if target == ROOT or target in ROOT.parents or ROOT in target.parents:
        raise ValueError("use a separate Git working tree")
    if not (target / ".git").exists():
        raise ValueError("select the root of an existing Git working tree")
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=target, text=True, capture_output=True)
    if top.returncode != 0 or Path(top.stdout.rstrip("\n")).resolve() != target:
        raise ValueError("target is not the Git root")
    if json.loads(checked(ROOT, CONFIG).read_bytes()) != {"profile": "starter", "commands": []}:
        raise ValueError("install from a pristine starter, never a configured project")
    operations = {}
    files = (*ROUTERS, *REQUIRED, CONFIG, ".ai-os/LICENSE")
    for name in files + ((WORKFLOW,) if with_ci else ()):
        dest = checked(target, name)
        # Carry the starter's license without touching the host project's license.
        source = "LICENSE" if name == ".ai-os/LICENSE" else name
        data = checked(ROOT, source).read_bytes()
        if name == CONFIG:
            # Project owners must supply their own commands, never inherit ours.
            data = (json.dumps({"profile": "project", "commands": []}, indent=2) + "\n").encode()
        if dest.exists():
            if name in (*ROUTERS, CONFIG):
                print(f"KEEP {name} (review integration manually)")
            elif dest.read_bytes() != data:
                raise ValueError(f"conflict at {name}, reconcile manually in a separate change")
            else:
                print(f"SAME {name}")
        else:
            operations[name] = data
            print(f"ADD  {name}")
    return operations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--with-ci", action="store_true", help="also add the Actions workflow")
    parser.add_argument("--apply", action="store_true", help="create missing files after preflight")
    args = parser.parse_args()
    if args.target.is_symlink():
        parser.error("target is a symlink")
    target = args.target.resolve()
    try:
        operations = plan(target, args.with_ci)
        if not args.apply:
            print("Preview only. Review the plan before using --apply.")
            return
        for name, data in operations.items():
            dest = checked(target, name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as handle:
                handle.write(data)
        print(f"Created {len(operations)} files. Follow .ai-os/setup.md before project use.")
    except (ValueError, OSError) as error:
        sys.exit(f"Stopped. Inspect the working tree before retrying. {error}")


if __name__ == "__main__":
    main()
