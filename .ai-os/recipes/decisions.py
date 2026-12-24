"""Match the decision links in the knowledge index to the actual files."""
from pathlib import Path
import re
import sys


def check(index, files):
    for title in ("Decisions", "Backlog", "Maintenance"):
        if f"## {title}" not in index.splitlines():
            raise ValueError(f"Restore the {title} heading in knowledge/index.md.")
    if "template.md" not in files:
        raise ValueError("Missing decisions/template.md.")
    # A deliberately narrow convention, not a general Markdown parser.
    linked = set(re.findall(r"\[[^\]\n]+\]\(decisions/([^()#\n]+\.md)(?:#[^()\n]*)?\)", index))
    if linked != files:
        raise ValueError(f"Broken decision links {sorted(linked-files)!r}, "
                         f"unlisted decisions {sorted(files-linked)!r}.")


if __name__ == "__main__":
    root = Path(".ai-os/knowledge")
    docs = root / "decisions"
    index = root / "index.md"
    if any(p.is_symlink() for p in (root.parent, root, docs, index)):
        sys.exit("Use ordinary files and directories for the knowledge base.")
    try:
        files = set()
        for doc in docs.glob("*.md"):
            if doc.is_symlink() or not doc.is_file() or not doc.read_text(encoding="utf-8").strip():
                raise ValueError(f"Invalid or empty decision file {doc.name!r}.")
            files.add(doc.name)
        check(index.read_text(encoding="utf-8"), files)
    except (ValueError, OSError) as exc:
        sys.exit(f"Knowledge check failed. {exc}")
    print(f"Matched {len(files)} decision files, including the template.")
