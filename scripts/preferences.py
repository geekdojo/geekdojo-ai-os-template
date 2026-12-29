"""Read the team’s two brain preferences. This command never edits or runs an audit."""

import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from schedule import unique_object

FILE = ".ai-os/preferences.json"
CHOICES = {"viewer": ("markdown", "docfx"), "driftAudit": ("report", "repair")}


def load(root):
    root = Path(root).resolve()
    path = root / FILE
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"missing or redirected {FILE}")
    preferences = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if not isinstance(preferences, dict) or preferences.keys() != CHOICES.keys():
        raise ValueError(f"{FILE} needs only viewer and driftAudit")
    for name, values in CHOICES.items():
        if preferences[name] not in values:
            raise ValueError(f"set {name} to {' or '.join(values)} in {FILE}")
    return preferences


if __name__ == "__main__":
    try:
        if len(sys.argv) != 1:
            raise ValueError("run preferences.py without arguments")
        print(json.dumps(load(Path(__file__).absolute().parents[1]), indent=2))
    except (ValueError, OSError, RuntimeError) as error:
        sys.exit(f"Cannot read brain preferences. {error}")
