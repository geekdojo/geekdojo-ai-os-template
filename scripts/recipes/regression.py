"""Require one known failure and a successful round trip of the same fixture."""
import csv
import io
from pathlib import Path
import subprocess
import sys

EXAMPLE = Path("scripts/examples/expense.py")
EXPECTED = [["date", "merchant", "amount"],
            ["2026-12-01", "Market, East", "12.50"],
            ["2026-12-02", 'Market, "East"', "7.00"],
            ["2026-12-03", "Two\nLines", "0.99"],
            ["2026-12-04", "Cafe", "3.25"]]
SPLIT = ["2026-12-01", "Market", " East", "12.50"]
FAIL = f"FAIL. Expected {EXPECTED[1]!r}, read {SPLIT!r}\n"
PASS = "PASS. All four expenses read back as the original three fields.\n"


def check(broken, fixed):
    if (broken.returncode != 1 or broken.stderr != FAIL.encode("utf-8")
            or broken.stdout != "".join(",".join(r) + "\n" for r in EXPECTED).encode("utf-8")):
        raise ValueError("The broken exporter must fail on the split merchant field.")
    if fixed.returncode != 0 or fixed.stderr or not fixed.stdout.endswith(PASS.encode("utf-8")):
        raise ValueError("Missing successful run of the corrected exporter.")
    text = fixed.stdout.decode("utf-8").removesuffix(PASS)
    rows = csv.reader(io.StringIO(text, newline=""), strict=True)
    if list(rows) != EXPECTED:
        raise ValueError("The corrected export lost or changed a value.")


def run(*args):
    # Keep record terminators and newlines in quoted fields distinct, even on Windows.
    driver = """
import runpy
import sys
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", newline="")
runpy.run_path("scripts/examples/expense.py", run_name="__main__")
"""
    return subprocess.run([sys.executable, "-IB", "-c", driver, *args],
                          timeout=10, capture_output=True)


if __name__ == "__main__":
    if any(p.is_symlink() for p in (EXAMPLE, EXAMPLE.parent, EXAMPLE.parent.parent)):
        sys.exit("Use the regular expense fixture.")
    try:
        check(run("--broken"), run())
    except (ValueError, csv.Error, OSError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"Regression check failed. {exc}")
    print("Caught the split merchant. All four corrected rows round-trip exactly.")
