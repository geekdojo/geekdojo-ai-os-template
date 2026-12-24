"""Reproduce a split merchant name, then check the corrected CSV by reading it."""

import argparse
import csv
from io import StringIO
import sys

ROWS = [
    ["date", "merchant", "amount"],
    ["2026-12-01", "Market, East", "12.50"],
    ["2026-12-02", 'Market, "East"', "7.00"],
    ["2026-12-03", "Two\nLines", "0.99"],
    ["2026-12-04", "Cafe", "3.25"],
]


def export(rows, broken=False):
    if broken:
        return "".join(",".join(row) + "\n" for row in rows)
    stream = StringIO(newline="")
    csv.writer(stream).writerows(rows)
    return stream.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--broken", action="store_true", help="demonstrate the original failure")
    data = export(ROWS, parser.parse_args().broken)
    print(data, end="")
    actual = list(csv.reader(StringIO(data, newline="")))
    if actual != ROWS:
        sys.exit(f"FAIL. Expected {ROWS[1]!r}, read {actual[1]!r}")
    print("PASS. All four expenses read back as the original three fields.")
