"""Check a local creative directory or compare one named asset with its recorded SHA-256."""

from contextlib import ExitStack, contextmanager
import hashlib
import os
from pathlib import Path
import re
import stat
import sys


@contextmanager
def directory(root, parents=()):
    """Open only the selected directory. Never list the library or create a path."""
    root = Path(root)
    if not root.is_absolute() or root == root.parent or ".." in root.parts:
        raise ValueError("Use a dedicated absolute directory outside Git.")
    if (os.open not in os.supports_dir_fd or os.stat not in os.supports_dir_fd
            or os.stat not in os.supports_follow_symlinks
            or not all(hasattr(os, flag) for flag in ("O_NOFOLLOW", "O_DIRECTORY", "O_NONBLOCK"))):
        raise ValueError("Secure file lookup is unavailable here. Use the library version.")

    with ExitStack() as stack:
        flags = os.O_RDONLY | os.O_NOFOLLOW
        folder = os.open(root.anchor, flags | os.O_DIRECTORY)
        stack.callback(os.close, folder)
        for name in (*root.parts[1:], *parents):
            folder = os.open(name, flags | os.O_DIRECTORY, dir_fd=folder)
            stack.callback(os.close, folder)
            try:
                os.stat(".git", dir_fd=folder, follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise ValueError("Choose an external library outside Git.")
        yield folder


def fingerprint(root, relative):
    """Keep each lookup under the opened directory, even if a name is replaced."""
    parts = relative.split("/")
    if (any(not p or p.startswith((".", "~")) for p in parts)
            or "\\" in relative or ":" in relative or not relative.isprintable()):
        raise ValueError("Use a plain relative file name.")
    with directory(root, parts[:-1]) as folder, ExitStack() as stack:

        def identity(info):
            if not stat.S_ISREG(info.st_mode):
                raise ValueError("Select one regular file.")
            return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns

        name = parts[-1]
        before = identity(os.stat(name, dir_fd=folder, follow_symlinks=False))
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
        stack.callback(os.close, fd)
        if identity(os.fstat(fd)) != before:
            raise ValueError("File changed before the check.")
        digest = hashlib.sha256()
        while chunk := os.read(fd, 1024 * 1024):
            digest.update(chunk)
        if identity(os.stat(name, dir_fd=folder, follow_symlinks=False)) != before:
            raise ValueError("File changed during the check.")
        return digest.hexdigest()


def main(args):
    root_only = args == ["--check-root"]
    if not root_only and (len(args) != 2 or not re.fullmatch(r"[0-9a-fA-F]{64}", args[1])):
        print("Usage: python3 scripts/design_system.py --check-root | RELATIVE_FILE EXPECTED_SHA256")
        return 2
    root = os.environ.get("AI_OS_CREATIVE_ROOT")
    if not root:
        print("Unverified. AI_OS_CREATIVE_ROOT is unset.")
        return 2
    try:
        if root_only:
            with directory(root):
                print("Directory reachable. Team identity, write access and assets remain unverified.")
            return 0
        observed = fingerprint(root, args[0])
    except OSError:
        print("Unverified. Check the local root, file name, symlinks and access.")
        return 2
    except ValueError as error:
        print(f"Unverified. {error}")
        return 2
    if observed != args[1].lower():
        print("Design drift. The file differs from the recorded SHA-256.")
        return 1
    print("SHA-256 matches. Check usage and rights separately.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
