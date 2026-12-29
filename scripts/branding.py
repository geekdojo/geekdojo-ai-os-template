"""Resolve company and product brand profiles from a trusted local brain, without fetching assets."""

import argparse
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
from brain_links import visible_lines


def _field(text, label, location):
    # Like product briefs, these fields occupy one bullet each. Catch malformed
    # separators and duplicates before a product can silently inherit a different brand.
    marker = re.compile(r"^[-+*]\s+[*_]*" + re.escape(label) + r"(?=[*_:]|\s+[-–—])", re.I)
    lines = [line.strip() for line in visible_lines(text) if marker.match(line.strip())]
    if not lines:
        return None
    prefix = f"- **{label}** — "
    if len(lines) != 1 or not lines[0].startswith(prefix) or not (value := lines[0][len(prefix):].strip()):
        raise ValueError(f"Use one {prefix}value in {location}")
    return value


def _profile(page, location, name, read_page):
    link = _field(page, "Brand profile", location)
    if link is None:
        return None
    target = name if location == "index.md" else "../" + name
    if not re.fullmatch(r"\[[^\[\]\n]+\]\(" + re.escape(target) + r"\)", link):
        raise ValueError(f"Brand profile in {location} must link directly to {target}")
    text = read_page(name)
    if not _field(text, "Brand owner", name):
        raise ValueError(f"Name a Brand owner in {name}")
    return text


def _company(index, read_page):
    name = "branding/company.md"
    master = _profile(index, "index.md", name, read_page)
    if master and _field(master, "Company defaults", name):
        raise ValueError("Company defaults belongs only in a product brand profile")
    return [name] if master else []


def _product(slug, brief, read_page, company):
    name = f"branding/products/{slug}.md"
    profile = _profile(brief, f"products/{slug}.md", name, read_page)
    if profile is None:
        return company()
    mode = _field(profile, "Company defaults", name)
    if mode == "independent":
        return [name]
    if mode != "extend":
        raise ValueError(f"Set Company defaults to extend or independent in {name}")
    defaults = company()
    if not defaults:
        raise ValueError(f"{name} extends a missing company Brand profile")
    return defaults + [name]


def validate(index, products, read_page):
    """Check every configured profile during verification, including standalone products."""
    defaults = _company(index, read_page)
    for slug, brief in products.items():
        _product(slug, brief, read_page, lambda: defaults)


def lookup(root, product=None):
    from verify import active, records

    def read_page(name):
        return active(root, name)

    def company():
        return _company(read_page("index.md"), read_page)

    if product is None:
        return company()
    path = f"products/{product}.md"
    if path not in records(read_page("programs.md"), "products"):
        raise ValueError("Choose a product slug from the program and product tree")
    return _product(product, read_page(path), read_page, company)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--product", help="Registered product slug. Omit for the company alone.")
    args = parser.parse_args()
    try:
        paths = lookup(Path(__file__).resolve().parents[1], args.product)
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(f"Cannot resolve branding. {error}")
    print(json.dumps({"profiles": paths}, indent=2))
