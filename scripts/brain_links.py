"""Offline checks for the local Markdown links used by AI OS and the team brain."""

from html import unescape
from posixpath import normpath
import re
from urllib.parse import unquote, urlsplit


CODE = re.compile(r"(?<![\\`])(`+)(?!`).*?(?<!`)\1(?!`)")


def source_lines(text):
    """Ignore comments and code blocks while retaining source line numbers."""
    fence = None
    quoted = False
    comment = False
    list_indent = 0
    for number, line in enumerate(text.splitlines(), 1):
        body = re.sub(r"^(?: {0,3}>[ \t]?)+", "", line)
        if fence and quoted and body == line:
            fence = None
        if fence:
            if re.fullmatch(fence[0] + "{" + str(len(fence)) + r",}\s*", body.lstrip()):
                fence = None
            continue
        if not comment and (match := re.match(r"^\s*(?:[-+*]\s+)?(`{3,}|~{3,})", body)):
            fence = match[1]
            quoted = body != line
            continue
        if comment or ("<!--" in line and "<!--" in CODE.sub("code", line)):
            if comment:
                _, end, line = line.partition("-->")
                if not end:
                    continue
                comment = False
            line = re.sub(r"<!--.*?-->", "", line)
            if "<!--" in line:
                line = line.partition("<!--")[0]
                comment = True
        # A blank line can separate nested list items. Four *additional*
        # spaces beyond the list content column introduce indented code.
        if line.strip():
            expanded = line.expandtabs(4)
            indent = len(expanded) - len(expanded.lstrip(" "))
            if indent < list_indent:
                list_indent = 0
            if indent >= list_indent + 4:
                continue
            if item := re.match(r" *(?:[-+*]|\d+[.)]) {1,4}(?=\S)", expanded):
                list_indent = item.end()
        yield number, line


def visible_lines(text):
    """Top-level fields and headings exclude nested items, even in visible lists."""
    for _, line in source_lines(text):
        if not line.startswith(("    ", "\t")):
            yield line


def visible_text(text):
    # Retain line numbers. A code span can be an example or the label of a real link.
    lines = [""] * len(text.splitlines())
    for number, line in source_lines(text):
        lines[number - 1] = CODE.sub("code", line)
    return "\n".join(lines)


# Inline links, images and reference definitions. Allow angle-bracket destinations,
# balanced parentheses in filenames and optional titles. No URL is ever fetched.
DESTINATION = r"<([^>\n]+)>|((?:\\.|[^\s()\\]|\([^()\n]*\))+)"
LABEL = r"\[(?:[^\[\]\\]|\\.|\[[^\[\]]*\])*\]"
INLINE = re.compile(r"(?<!\\)" + LABEL + r"\(\s*(?:" + DESTINATION
                    + r""")(?:\s+(?:"[^"]*"|'[^']*'|\([^)]*\)))?\s*\)""")
REFERENCE = re.compile(r"^ {0,3}\[(?!\^)[^\]\n]+\]:[ \t]*\n?[ \t]*(?:" + DESTINATION + r")", re.M)


def destinations(text, *, direct=False):
    source = visible_text(text)
    for pattern in ((INLINE,) if direct else (INLINE, REFERENCE)):
        position, number = 0, 1
        for match in pattern.finditer(source):
            if direct and match.start() and source[match.start() - 1] == "!":
                continue
            number += source.count("\n", position, match.start())
            position = match.start()
            yield number, match[1] or match[2]


def links(text):
    """Only direct, visible .md links register pages in the index and tree."""
    paths = (raw.partition("#")[0] for _, raw in destinations(text, direct=True))
    return {path for path in paths if path.endswith(".md")}


def local_url(raw):
    if re.match(r"^(?:[a-z][a-z0-9+.-]*:|//)", raw, re.I):
        return None
    return urlsplit(unescape(re.sub(r"\\([()])", r"\1", raw)))


def decision_references(page, text):
    """Find local decision citations in briefs, including alternate paths and reference definitions."""
    directory = "/" + page.rsplit("/", 1)[0]
    prefix = "/decisions/"
    for _, raw in destinations(text):
        url = local_url(raw)
        if url is None or not url.path:
            continue
        path = unquote(url.path)
        path = normpath(path if path.startswith("/") else directory + "/" + path)
        if path.startswith(prefix) and path.endswith(".md"):
            yield "decisions/" + path[len(prefix):]


def anchors(text):
    """Markdown headings (including repeated titles) and explicit local anchors."""
    found = set()
    previous = ""
    for line in visible_lines(text):
        found.update(re.findall(r"""<(?:a|h[1-6])\s+[^>]*?(?:id|name)=["']([^"']+)["']""", CODE.sub("", line), re.I))
        heading = re.match(r"^ {0,3}#{1,6}\s+(.+)", line)
        title = heading[1] if heading else previous if re.fullmatch(r" {0,3}(?:=+|-+)\s*", line) else ""
        previous = line.strip()
        if not title:
            continue
        if custom := re.search(r"\s+\{#([^}]+)\}\s*$", title):
            found.add(custom[1])
            title = title[:custom.start()]
        title = re.sub(r"\s+#+\s*$", "", title).strip()
        title = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", title)
        slug = re.sub(r"[^\w\s-]", "", unescape(title).lower()).replace(" ", "-")
        name = slug
        suffix = 0
        while name in found:
            suffix += 1
            name = f"{slug}-{suffix}"
        found.add(name)
    return found


def check(root, pages):
    """Check local targets with the same case on macOS and Linux. Stay inside the checkout."""
    directories, headings = {}, {}

    def local_path(start, name, location):
        target = start
        for part in name.split("/"):
            if part in ("", "."):
                continue
            if part == ".." and target != root:
                target = target.parent
                continue
            if part in ("..", ".git") or "\\" in part or ":" in part or "\0" in part:
                raise ValueError(f"{location} use a relative link inside the AI OS checkout")
            if target not in directories:
                directories[target] = {p.name for p in target.iterdir()} if target.is_dir() else set()
            if part not in directories[target]:
                raise ValueError(f"{location} fix the path or restore {name!r} with the same spelling and case")
            target = target / part
            if target.is_symlink():
                raise ValueError(f"{location} link directly to a file instead of the redirected path {name!r}")
        return target

    for page in sorted(pages):
        relative = page.relative_to(root).as_posix()
        if page.is_symlink() or page.resolve() != page:
            raise ValueError(f"replace the redirected page {relative} with an ordinary Markdown file")
        for number, raw in destinations(page.read_text(encoding="utf-8")):
            url = local_url(raw)
            if url is None:
                continue
            name = unquote(url.path)
            location = f"{relative}:{number} —"
            start = root if name.startswith("/") else page.parent
            target = local_path(start, name, location) if name else page
            if not (target.is_file() or target.is_dir()) or (name.endswith("/") and not target.is_dir()):
                raise ValueError(f"{location} fix the path to {name!r} or restore the missing destination")
            if url.fragment and target.is_file() and target.suffix.lower() == ".md":
                if target not in headings:
                    headings[target] = anchors(target.read_text(encoding="utf-8"))
                fragment = unquote(url.fragment)
                if fragment not in headings[target]:
                    raise ValueError(f"{location} correct #{fragment} or restore the heading in "
                                     f"{target.relative_to(root).as_posix()}")
