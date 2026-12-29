"""Browse a read-only local snapshot of the team's design system."""

import argparse
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import signal
import sys
from xml.etree import ElementTree as XML

sys.dont_write_bytecode = True
import branding
import verify

ROOT = Path(__file__).resolve().parents[1]
STATIC = {"index.html": "text/html", "style.css": "text/css", "app.js": "text/javascript"}
COLUMNS = ["Asset ID and meaning", "Source and version", "Approved variant and medium", "Rights, credit and limits"]
FAILED = (ValueError, RuntimeError, OSError)
GEOMETRY = {"svg", "g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon"}
ATTRIBUTES = set("viewBox width height d x y rx ry cx cy r x1 x2 y1 y2 points fill fill-rule "
                 "stroke stroke-width stroke-linecap stroke-linejoin opacity".split())


def preview(root, filename):
    """Rebuild a tiny, explicitly permitted vector. Never return the source bytes."""
    path = root / "branding/previews" / filename
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*\.svg", filename) or path.resolve() != path):
        raise ValueError("Invalid preview")
    if not path.is_file():
        raise FileNotFoundError
    with path.open("rb") as source:
        data = source.read(16385)
    if len(data) > 16384 or b"<!" in data or b"<?" in data or b"\0" in data:
        raise ValueError("Expected at most 16 KiB of plain SVG geometry")
    image = XML.fromstring(data.decode("utf-8"))
    for node in image.iter():
        node.tag = node.tag.removeprefix("{http://www.w3.org/2000/svg}")
        if (node.tag not in GEOMETRY or (node.text or "").strip() or (node.tail or "").strip()
                or any(key not in ATTRIBUTES or not re.fullmatch(r"[a-zA-Z0-9 #.,%+\s-]+", value)
                       for key, value in node.items())):
            raise ValueError("Unsupported SVG content")
    if image.tag != "svg":
        raise ValueError("Expected SVG")
    image.set("xmlns", "http://www.w3.org/2000/svg")
    return XML.tostring(image, encoding="utf-8")


def plain(text):
    """Display labels as text. Never offer link targets, local mount paths or inline data."""
    text = re.sub(r"!?\[([^\]\n]*)\]\([^\n)]*\)", r"\1", text).replace("`", "")
    text = re.sub(r"(?i)\b(?:[a-z][\w+.-]*://|data:)[^\s]+", "[reference]", text)
    return re.sub(r"(?im)(?<!\S)(?:[a-z]:[\\/]|~?/|\\\\)\S+", "[local path]", text).strip()


def asset(root, cells, previews):
    label, source, variant, rights = cells
    parts = re.split(r"\s+[—·]\s+", label, maxsplit=1)
    item = dict(id=parts[0], meaning=parts[1] if len(parts) > 1 else "",
                source=source, variant=variant, rights=rights, status="reference")
    if re.search(r"\brestricted\b", rights, re.I):
        item.update(source="", status="restricted")
    elif not source or re.match(r"missing\b", source, re.I):
        item.update(status="missing")
    elif not rights or re.match(r"(unverified|unknown|pending|open)\b", rights, re.I):
        item.update(status="unverified")
    elif "preview=" in source and rights.partition(" · ")[0] == "Preview approved":
        files = re.findall(r"(?:^|\s)preview=(\S+)", source)
        try:
            if len(files) != 1:
                raise ValueError("Expected exactly one preview")
            picture = preview(root, files[0])
        except FileNotFoundError:
            item.update(status="missing")
        except (XML.ParseError, *FAILED):
            item.update(status="unverified")
        else:
            url = "/preview/" + sha256(picture).hexdigest() + ".svg"
            previews[url] = ("image/svg+xml", picture)
            item.update(previewUrl=url)
    return item


def profile(root, path, previews):
    page = verify.active(root, path)
    owner = branding._field(page, "Brand owner", path)
    sections, assets = [], []
    lines = "\n".join(branding.visible_lines(page))
    heading = re.search(r"^#[ \t]+(.+)$", lines, re.M)
    chunks = re.split(r"(?m)^##[ \t]+(.+)$", lines)
    for title, body in zip(chunks[1::2], chunks[2::2]):
        rows, table = [], False
        for line in body.splitlines():
            if title.strip().lower() == "assets and rights" and line.strip().startswith("|"):
                cells = [plain(c.replace(r"\|", "|")) for c in
                         re.split(r"(?<!\\)\|", line.strip()[1:].removesuffix("|"))]
                if cells == COLUMNS:
                    table = True
                    continue
                if table and re.fullmatch(r"[\s|:-]+", line):
                    continue
                if table and len(cells) == 4 and cells[0]:
                    assets.append(asset(root, cells, previews))
                    continue
            table = False
            rows.append(line)
        text = plain("\n".join(rows))
        if text or (title.strip() == "Assets and rights" and assets):
            sections.append({"title": plain(title), "text": text})
    return {"source": path, "owner": plain(owner), "title": plain(heading[1]) if heading else "",
            "sections": sections, "assets": assets}


def snapshot(root, previews):
    """Use the same inheritance and approval records as an ordinary brand lookup."""
    scopes, drift, cache = [], [], {}
    tree = "\n".join(branding.visible_lines(verify.read(root, "programs.md")))
    names = {}
    for label, path in re.findall(r"(?<!!)\[([^\]\n]+)\]\(((?:products|programs)/[A-Za-z0-9][\w-]*\.md)"
                                  r"(?:#[^()\n]*)?\)", tree, re.ASCII):
        names.setdefault(path, plain(label))

    def add(slug, name):
        key = "product-" + slug if slug else "company"
        scope = {"id": key, "name": name, "kind": "product" if slug else "company",
                 "mode": "none", "programs": [], "profiles": []}
        scopes.append(scope)
        try:
            if slug:
                brief = verify.active(root, f"products/{slug}.md")
                links = verify.links("\n".join(branding.visible_lines(brief)))
                scope["programs"] = [label for path, label in names.items()
                                     if path.startswith("programs/") and "../" + path in links]
            paths = branding.lookup(root, slug)
            if not paths:
                return
            for path in paths:
                if path not in cache:
                    cache[path] = profile(root, path, previews)
            scope["profiles"] = [cache[path] for path in paths]
            if not slug:
                scope["mode"] = "company"
                title = scope["profiles"][0]["title"]
                scope["name"] = re.sub(r" +brand$", "", title, flags=re.I) or name
            elif paths == ["branding/company.md"]:
                scope["mode"] = "inherit"
            else:
                scope["mode"] = "extend" if len(paths) == 2 else "independent"
        except FAILED:
            drift.append({"scope": key, "title": "Profile unavailable",
                          "text": "Check the registered brief, profile link, owner and inheritance."})
            scope["mode"] = "unavailable"
            return
        for record in scope["profiles"]:
            if slug and record["source"] == "branding/company.md":
                continue  # Report each inherited finding once, at its source.
            for item in record["assets"]:
                if item["status"] in ("missing", "unverified"):
                    drift.append({"scope": key, "title": item["id"],
                                  "text": f"Asset {item['status']}. Check the reference and rights with the owner."})

    add(None, "Company")
    for path, name in names.items():
        if path.startswith("products/"):
            add(Path(path).stem, name)
    return {"scopes": scopes, "drift": drift}


def resources(root):
    routes = {}
    for name, mime in STATIC.items():
        data = verify.read(root, "scripts/design-view/" + name)
        routes["/" + name] = (mime, data.encode())
    routes["/"] = routes["/index.html"]
    data = snapshot(root, routes)
    routes["/data.json"] = ("application/json", json.dumps(data).replace("<", r"\u003c").encode())
    return routes


class DesignPage(BaseHTTPRequestHandler):
    """Serve only the in-memory snapshot. Requests never name files on disk."""

    def log_message(self, *args):
        pass

    def do_GET(self):
        port = self.server.server_port
        host = self.headers.get("Host")
        if (host not in (f"127.0.0.1:{port}", f"localhost:{port}") or
                self.headers.get("Origin", "http://" + host) != "http://" + host or
                self.headers.get("Sec-Fetch-Site") not in (None, "same-origin", "none")):
            self.send_error(403)
            return
        entry = self.server.routes.get(self.path)
        if entry is None:
            self.send_error(404)
            return
        mime, data = entry
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; "
                         "connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        if self.command == "GET":
            self.wfile.write(data)

    do_HEAD = do_GET


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Prepare the snapshot without starting a server")
    args = parser.parse_args(argv)
    try:
        routes = resources(ROOT)
        if args.check:
            data = json.loads(routes["/data.json"][1])
            products = len(data["scopes"]) - 1
            noun = "product" if products == 1 else "products"
            print(f"Design system prepared for the company and {products} {noun}. No server started.")
            return 0
        with ThreadingHTTPServer(("127.0.0.1", 0), DesignPage) as server:
            server.routes = routes
            print(f"http://127.0.0.1:{server.server_port}/", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except FAILED as error:
        print(f"Cannot prepare the local design system. {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    sys.exit(main())
