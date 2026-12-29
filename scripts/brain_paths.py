"""The visible team wiki. Keep application checkouts, settings and tooling out of the viewer."""

from pathlib import Path

ROOT_PAGES = ("index.md", "programs.md")
SECTIONS = ("company", "engineering", "programs", "products", "decisions", "branding", "notes")
BRIEF_TEMPLATES = ("products/_template.md", "programs/_template.md")


def is_brain_page(relative: Path) -> bool:
    """Accept only repository-relative Markdown paths in the team wiki."""
    path = Path(relative)
    return (not path.is_absolute() and path.suffix == ".md"
            and not any(part.startswith(".") or "\\" in part or ":" in part for part in path.parts)
            and (path.as_posix() in ROOT_PAGES or (len(path.parts) > 1 and path.parts[0] in SECTIONS)))


def brain_pages(root: Path):
    """Enumerate only named wiki sections, even when a worktree sits inside the checkout."""
    for name in ROOT_PAGES:
        if (root / name).exists() or (root / name).is_symlink():
            yield root / name
    for name in SECTIONS:
        section = root / name
        if section.is_symlink():
            raise ValueError(f"replace the redirected {name}/ folder with an ordinary directory")
        for path in section.rglob("*.md"):
            if is_brain_page(path.relative_to(root)):
                yield path
