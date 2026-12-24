"""Check a trusted local bundle, then run the project's explicit argument lists."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
from install import CONFIG, REQUIRED, ROOT, SKILLS, checked
from schedule import unique_object


def check_bundle(root):
    for name in (*REQUIRED, CONFIG):
        path = checked(root, name)
        if not path.is_file() or not path.read_text(encoding="utf-8").strip():
            raise ValueError(f"missing or empty {name}")
    for name in SKILLS:
        codex, claude = (
            (root / f".{tool}/skills/{name}/SKILL.md").read_text(encoding="utf-8")
            for tool in ("agents", "claude")
        )
        if codex != claude:
            raise ValueError(f"skill copies differ for {name}")
        lines = codex.splitlines()
        if (len(lines) < 5 or lines[:2] != ["---", "name: " + name]
                or not lines[2].startswith("description: ") or not lines[2][13:].strip()
                or lines[3] != "---" or not any(line.strip() for line in lines[4:])):
            raise ValueError(f"invalid skill header or body for {name}")


def commands(config, require_project):
    if not isinstance(config, dict) or config.keys() != {"profile", "commands"}:
        raise ValueError("expected exactly profile and commands")
    steps = config["commands"]
    if config["profile"] == "starter" and steps == []:
        if require_project:
            raise ValueError("starter checks cannot verify a project")
        return []
    if config["profile"] != "project" or not isinstance(steps, list) or not steps:
        raise ValueError("use project profile with at least one command")
    for step in steps:
        if (not isinstance(step, list) or not step
                or any(not isinstance(arg, str) or not arg.strip() or "\x00" in arg for arg in step)):
            raise ValueError("each command must be a nonempty array of nonblank strings")
    return steps


def run(steps, root):
    for step in steps:
        print("+", json.dumps(step), flush=True)
        subprocess.run(step, cwd=root, check=True, timeout=600)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", action="store_true", help="reject the unconfigured starter")
    args = parser.parse_args()
    try:
        check_bundle(ROOT)
        config = json.loads((ROOT / CONFIG).read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        steps = commands(config, args.project)
        run([[sys.executable, "-B", "-m", "unittest", "discover", "-s", ".ai-os/tests"]], ROOT)
        if not steps:
            print("STARTER ONLY. Bundle tests passed. No application checks configured.")
            return
        run(steps, ROOT)
        print(f"Passed bundle tests and {len(steps)} project command(s). Inspect test counts and skips.")
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Verification failed. {error}")


if __name__ == "__main__":
    main()
