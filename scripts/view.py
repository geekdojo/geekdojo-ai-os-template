"""Locate a Markdown page or serve a disposable, loopback-only DocFX build."""

import argparse
import errno
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from urllib.parse import quote, unquote, urlsplit

sys.dont_write_bytecode = True
from brain_links import links
from brain_paths import BRIEF_TEMPLATES, SECTIONS, is_brain_page
from preferences import load as load_preferences

ROOT = Path(__file__).resolve().parents[1]
HOME = "team/index.html"
GUIDES = ("rules", "autonomy", "boards", "checks", "drift-audit", "creating-work", "develop-one", "scheduling",
          "branding", "company-plugins", "content", "installations", "records", "dependencies",
          "closeout", "close-one", "updating")
# Include reusable blank forms. Setup illustrations stay out of DocFX search.
TEMPLATES = (*BRIEF_TEMPLATES, "decisions/template.md", "templates/exception.md",
             "templates/strategy.md", "templates/branding.md", "templates/plan.md",
             "templates/record.md", "templates/review.md", "templates/work.md")


def source(root, relative):
    path = root / relative
    if not path.is_relative_to(root) or path.resolve() != path or not path.is_file():
        raise ValueError(f"Missing or redirected file: {relative}")
    return path


def page_path(root, name):
    relative = Path(name)
    if not is_brain_page(relative):
        raise ValueError("Choose a brain page relative to the AI OS root, such as index.md or products/dispatch.md")
    return source(root, relative)


def stage(root, folder, page):
    """Copy only the selected and indexed pages, known process guides and linked forms."""
    documents = set()
    pending = [source(root, "index.md"), page_path(root, page.relative_to(root))]
    while pending:
        path = pending.pop()
        if path in documents:
            continue
        documents.add(path)
        text = path.read_text(encoding="utf-8")
        # Example and comment links must not bring unpublished draft profiles into search.
        for link in links(text):
            if ":" in link or link.startswith("/"):
                continue
            target = Path(os.path.normpath(path.parent / unquote(link)))
            if target.is_relative_to(root) and is_brain_page(target.relative_to(root)):
                pending.append(page_path(root, target.relative_to(root)))

    groups = {name.title(): [] for name in ("brain", *SECTIONS, "process")}

    def copy(path, dest, group):
        text = path.read_text(encoding="utf-8")
        # DocFX skips hidden directories. Mirror just the forms and settings below.
        text = re.sub(r"(\]\((?:\.\./)*)\.ai-os/(?=(?:boards|preferences|autonomy)\.json\b)",
                      r"\1settings/", text)
        if dest.as_posix() == "templates/work.md":
            text = text.replace("../.github/ISSUE_TEMPLATE/", "../forms/")
        if group == "Process":
            # Keep plugin implementation and initial setup instructions outside
            # the viewer. Give their checkout paths instead of broken site URLs.
            text = re.sub(r"\[([^\]\n]+)\]\(\.\./(plugins/geekdojo-ai-os/skills/[\w-]+/SKILL\.md)\)",
                          r"\1 (see `\2`)", text)
            text = re.sub(r"\[([^\]\n]+)\]\(setup\.md#[\w-]+\)", r"\1 (see `process/setup.md`)", text)
        output = folder / "team" / dest
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
        if group is None:
            return  # Keep forms and templates linkable without listing them as team records.
        title = re.search(r"^#\s+(.+)$", text, re.M)
        label = title[1] if title and "{{FILL}}" not in title[1] else path.stem.replace("-", " ").title()
        groups[group].append({"name": label, "href": dest.as_posix()})

    for path in sorted(documents, key=lambda p: (p.name != "index.md", p)):
        doc = path.relative_to(root)
        group = doc.parts[0].title()
        if doc.as_posix() not in TEMPLATES:
            copy(path, doc, group if group in groups else "Brain")

    for name in GUIDES:
        doc = Path("process") / (name + ".md")
        if (root / doc).is_file():
            copy(source(root, doc), doc, "Process")

    for name in TEMPLATES:
        if (root / name).is_file():
            copy(source(root, name), Path(name), None)

    for name in ("story", "feature", "epic", "work"):
        path = root / ".github/ISSUE_TEMPLATE" / (name + ".md")
        if path.is_file():
            (folder / "team/forms").mkdir(exist_ok=True)
            shutil.copyfile(source(root, path), folder / "team/forms" / path.name)

    resources = []
    for name in (".ai-os/boards.json", ".ai-os/autonomy.json", ".ai-os/preferences.json", "scripts/examples/queue.json"):
        path = root / name
        if path.is_file():
            dest = folder / "team" / name.replace(".ai-os/", "settings/")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source(root, path), dest)
            resources.append(dest.relative_to(folder).as_posix())

    sidebar = [*groups.pop("Brain"), *({"name": key, "items": items} for key, items in groups.items() if items)]
    navbar = [{"name": "Brain", "href": "team/", "topicHref": "team/index.md"}]
    config = {"build": {
        "content": [{"files": ["**/*.md", "**/toc.yml"]}],
        "resource": [{"files": resources}] if resources else [],
        "template": ["default", "modern"], "output": "site",
        "globalMetadata": {"_appName": "Geekdojo AI OS", "_enableSearch": True, "_disableContribution": True}
    }}
    for name, data in (("team/toc.yml", sidebar), ("toc.yml", navbar), ("docfx.json", config)):
        (folder / name).write_text(json.dumps(data), encoding="utf-8")
    return "team/" + page.relative_to(root).with_suffix(".html").as_posix()


def build(root, folder, page):
    docfx = shutil.which("docfx")
    if not docfx:
        raise ValueError("DocFX is unavailable. Choose --mode markdown or ask to install DocFX.")
    target = stage(root, folder, page)
    subprocess.run([docfx, "build", "docfx.json", "--warningsAsErrors", "--logLevel", "warning"],
                   cwd=folder, check=True, timeout=180)
    site = folder / "site"
    for output in (HOME, target, "index.json", "team/toc.json"):
        source(site, output)
    return site, target


class BrainPage(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Keep page names and query strings out of logs.

    def send_head(self):
        port = self.server.server_port
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            self.send_error(403)
            return None
        if urlsplit(self.path).path in ("/", "/index.html"):
            self.send_response(302)
            self.send_header("Location", "/" + HOME)
            self.end_headers()
            return None
        path = Path(self.translate_path(self.path))
        if not path.is_file() or path.resolve() != path:
            self.send_error(404)
            return None
        return super().send_head()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        # Permit the modern DocFX theme initializer, without allowing scripts in Markdown.
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' "
                         "'sha256-EqCpmPzzL1OBCKRrI480jhMLWMTYbVQgeZZftbEm4yE='; "
                         "style-src 'self' 'unsafe-inline'; "
                         "img-src 'self' data:; font-src 'self' data:; object-src 'none'; "
                         "base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        super().end_headers()


def server(site, port):
    handler = partial(BrainPage, directory=str(site))
    try:
        return ThreadingHTTPServer(("127.0.0.1", port), handler)
    except OSError as error:
        if error.errno != errno.EADDRINUSE:
            raise
        return ThreadingHTTPServer(("127.0.0.1", 0), handler)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("page", nargs="?", default="index.md", help="Brain page relative to the AI OS root")
    cli.add_argument("--mode", choices=("markdown", "docfx"), help="Override the team's viewer for this request")
    cli.add_argument("--build-only", action="store_true", help="Check a DocFX build, then discard it")
    cli.add_argument("--port", type=int, default=8899)
    args = cli.parse_args(argv)
    if not 0 <= args.port <= 65535 or (args.build_only and args.mode == "markdown"):
        cli.error("Choose a valid port. --build-only is for DocFX.")
    try:
        page = page_path(ROOT, args.page)
        mode = args.mode or load_preferences(ROOT)["viewer"]
        if mode == "markdown" and not args.build_only:
            print(page)
            return 0
        with tempfile.TemporaryDirectory(prefix="ai-os-view-") as tmp:
            site, target = build(ROOT, Path(tmp).resolve(), page)
            if args.build_only:
                print(f"DocFX verified {target}. No server started.")
                return 0
            with server(site, args.port) as http:
                print(f"http://127.0.0.1:{http.server_port}/{quote(target)}", flush=True)
                http.serve_forever()
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Can't show the brain. {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    sys.exit(main())
