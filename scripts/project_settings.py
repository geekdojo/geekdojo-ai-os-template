"""Scope installed team plugins to one trusted project without changing other plugins."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import tempfile

from company_plugin import valid_name
from schedule import unique_object

try:
    import tomllib
except ImportError:  # Python 3.10
    tomllib = None


def _identifiers(market, names):
    if (not isinstance(market, str) or not re.fullmatch(r"ai-os-[1-9][0-9]*", market)
            or not isinstance(names, (list, tuple)) or not names or not all(map(valid_name, names))
            or len(names) != len(set(names))):
        raise ValueError("Expected an AI OS marketplace and distinct plugin names.")
    return [f"{name}@{market}" for name in names]


def _check(entries, requested):
    for key, enabled in entries.items():
        if (key == "geekdojo-ai-os" or key.startswith("geekdojo-ai-os@")
                or re.search(r"@(?:ai-os-[1-9][0-9]*|geekdojo-ai-os-marketplace)$", key)):
            if key not in requested and enabled is not False:
                raise ValueError(f"Another AI OS plugin is active here ({key}). Check this project's installation.")


def _claude(text, ids, enable):
    settings = json.loads(text or "{}", object_pairs_hook=unique_object)
    if not isinstance(settings, dict) or not isinstance(settings.get("enabledPlugins", {}), dict):
        raise ValueError("Check enabledPlugins in the local Claude Code settings.")
    entries = settings.setdefault("enabledPlugins", {})
    if not all(isinstance(value, bool) for value in entries.values()):
        raise ValueError("Review non-boolean entries in enabledPlugins before continuing.")
    if enable:
        _check(entries, ids)
    changes = [key for key in ids if (entries.get(key) is not True if enable else key in entries)]
    if not changes:
        return text
    for key in changes:
        if enable:
            entries[key] = True
        else:
            del entries[key]
    if not entries:
        del settings["enabledPlugins"]
    return json.dumps(settings, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def _simple_toml(text):
    """On 3.10 accept simple CLI tables and scalars only. Never guess about multiline strings."""
    key = r'(?:[a-zA-Z0-9_-]+|"[^"\\\x00-\x1f]+")'
    error = "Review config.toml or use Python 3.11+ for more complex TOML."
    config = table = {}
    for line in text.split("\n"):
        line = line.strip(" \t\r")
        if not line or line.startswith("#"):
            continue
        header = re.fullmatch(rf'\[({key}(?:\.{key})*)\][ \t]*(?:#.*)?', line)
        if header:
            table = config
            keys = [k.strip('"') for k in re.findall(key, header[1])]
            for field in keys[:-1]:
                table = table.setdefault(field, {})
                if not isinstance(table, dict):
                    raise ValueError(error)
            if keys[-1] in table:
                raise ValueError(error)
            table[keys[-1]] = {}
            table = table[keys[-1]]
            continue
        scalar = r'(true|false|0|[1-9][0-9]{0,17}|"[^"\\\x00-\x1f]*")'
        row = re.fullmatch(rf"([a-zA-Z0-9_-]+)[ \t]*=[ \t]*{scalar}[ \t]*(?:#.*)?", line)
        if not row or row[1] in table:
            raise ValueError(error)
        table[row[1]] = json.loads(row[2])
    return config


def _parse(text):
    return tomllib.loads(text) if tomllib else _simple_toml(text)


def _set_enabled(text, key, target, remove_header):
    """Update one table in place, preserving comments. A semantic comparison follows."""
    name = re.escape(key)
    tail = r"[ \t]*(?P<comment>#[^\n\r]*)?(?P<newline>\r?\n|$)"
    header = re.search(rf"""(?m)^[ \t]*\[[ \t]*plugins[ \t]*\.[ \t]*("{name}"|'{name}')[ \t]*\]""" + tail, text)
    newline = "\r\n" if "\r\n" in text else "\n"
    setting = f"enabled = {str(target).lower()}"
    if not header:
        if target is None:
            raise ValueError("Check the plugin table in config.toml. Use a separate table for each plugin.")
        if text and not text.endswith("\n"):
            text += newline
        return text + f'[plugins."{key}"]{newline}{setting}{newline}'
    end = header.end()
    stop = re.search(r"(?m)^[ \t]*\[", text[end:])
    block = text[end:end + stop.start()] if stop else text[end:]
    rest = text[end + len(block):]
    flag = re.search(r"(?m)^[ \t]*enabled[ \t]*=[ \t]*(true|false)" + tail, block)
    if target is not None:
        if flag:
            block = block[:flag.start(1)] + str(target).lower() + block[flag.end(1):]
        else:
            block = ("" if header["newline"] else newline) + setting + newline + block
        return text[:end] + block + rest
    if not flag:
        raise ValueError("Check the plugin's enabled setting in config.toml before removing it.")

    def comment(match):
        return match["comment"] + match["newline"] if match["comment"] else ""

    block = block[:flag.start()] + comment(flag) + block[flag.end():]
    prefix = text[:header.start()] + comment(header) if remove_header else text[:end]
    return prefix + block + rest


def _codex(text, ids, target):
    config = _parse(text)
    plugins = config.get("plugins", {})
    if not isinstance(plugins, dict) or any(not isinstance(item, dict) or
            not isinstance(item.get("enabled", False), bool) for item in plugins.values()):
        raise ValueError("Check the plugins section of config.toml before continuing.")
    if target is True:
        _check({key: item.get("enabled") for key, item in plugins.items()}, ids)
    for key in ids:
        if plugins.get(key, {}).get("enabled") is target:
            continue
        if target is None:
            del plugins[key]["enabled"]
            if not plugins[key]:
                del plugins[key]
        else:
            config.setdefault("plugins", plugins)
            plugins.setdefault(key, {})["enabled"] = target
        text = _set_enabled(text, key, target, key not in plugins)
    actual = _parse(text)
    # Removing the final plugin table can also remove its implicit parent.
    if config.get("plugins") == {} and "plugins" not in actual:
        del config["plugins"]
    if actual != config:
        raise ValueError("Review config.toml. Could not safely edit only the selected plugins.")
    return text


def _read(path):
    if not path.is_absolute() or path.resolve() != path or path.is_symlink():
        raise ValueError(f"Refusing a redirected or relative settings path at {path}.")
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError(f"Expected a regular, unshared settings file at {path}.")
    return path.read_bytes()


def _configure(path, ids, target, apply):
    original = _read(path)
    text = (original or b"").decode("utf-8")
    update = _claude if path.suffix == ".json" else _codex
    result = update(text, ids, target)
    if result == text:
        return False
    if apply:
        _replace(path, original, result.encode("utf-8"))
    return True


def _replace(path, original, data):
    path.parent.mkdir(mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        temporary = Path(out.name)
    try:
        temporary.write_bytes(data)
        if _read(path) != original:
            raise ValueError(f"Settings changed in {path}. Preview again.")
        if original is not None:
            temporary.chmod(path.stat().st_mode & 0o777)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def verified_activation(root, host, market, names):
    """Restore the exact previous project settings on failure, unless someone else edited them."""
    path = root / (".claude/settings.local.json" if host == "claude" else ".codex/config.toml")
    before = _read(path)
    update = _claude if host == "claude" else _codex
    expected = update((before or b"").decode("utf-8"), _identifiers(market, names), True).encode("utf-8")
    if expected == before:
        yield
        return
    _replace(path, before, expected)
    try:
        yield
    except BaseException:
        if _read(path) == expected:
            if before is None:
                path.unlink()
            else:
                _replace(path, expected, before)
        raise


def configure(root, host, market, names, *, enable, apply=False):
    """Return whether the selected project needs a local change. Only apply on request."""
    paths = {"claude": ".claude/settings.local.json", "codex": ".codex/config.toml"}
    if host not in paths or not isinstance(enable, bool):
        raise ValueError("Choose claude or codex and an explicit activation setting.")
    root = Path(root).absolute()
    if not root.is_dir():
        raise ValueError("Expected an existing project directory.")
    return _configure(root / paths[host], _identifiers(market, names), True if enable else None, apply)


def codex_defaults(market, names, *, apply=False):
    """Codex installs with user activation. Disable only these plugins outside trusted projects."""
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    return _configure(home / "config.toml", _identifiers(market, names), False, apply)
