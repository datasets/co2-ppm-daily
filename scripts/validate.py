#!/usr/bin/env python3
"""Fail closed: check data/co2-ppm-daily.csv before the workflow commits it.

Checks every resource in datapackage.json:
  - the file exists, has no BOM and no HTML / error-page text
  - it parses as CSV and its header equals the schema's field names
  - every row has the right number of fields, a valid ISO date and a
    plausible CO2 value (ppm)
  - dates are unique and strictly increasing
  - the row count is at least MIN_ROWS and at least FLOOR of the row
    count in the baseline git ref (default HEAD, the last committed data)
  - no more than MAX_REMOVED of the baseline's dates have disappeared,
    and the latest date has not gone backwards

Exits non-zero on any failure, so the workflow step goes red and nothing
is committed.

usage: python3 scripts/validate.py [--root DIR] [--baseline-ref REF]
"""
import argparse
import csv
import datetime
import io
import json
import re
import subprocess
import sys
from pathlib import Path

FLOOR = 0.9  # new row count must be >= 90% of the baseline's
MAX_REMOVED = 0.05  # at most 5% of the baseline's dates may disappear
MIN_ROWS = 18000  # absolute minimum, in case the baseline itself is bad
VALUE_RANGE = (250.0, 600.0)  # plausible ppm at Mauna Loa, 1958 onwards
KEY = "date"
VALUE = "value"

# Text that means a server error page was saved as data.
BAD_CONTENT = re.compile(
    r"error code|<html|<!doctype|<body|<head|not found|cloudflare|access denied|too many requests|rate limit",
    re.IGNORECASE,
)


def baseline_text(ref, path):
    """Return the file at ref; raise if it cannot be read, so a missing baseline never skips the checks."""
    try:
        return subprocess.run(
            ["git", "show", f"{ref}:{path}"],
            capture_output=True, text=True, check=True,
        ).stdout
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        detail = getattr(e, "stderr", "") or str(e)
        raise RuntimeError(f"cannot read baseline {ref}:{path}: {detail.strip()}")


def records(text):
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return [], []
    return rows[0], [r for r in rows[1:] if r]


def check_resource(res, root, ref):
    path = res["path"]
    fields = [f["name"] for f in res["schema"]["fields"]]
    errors = []
    file = root / path
    if not file.is_file():
        return [f"{path}: missing"]
    try:
        text = file.read_text(encoding="utf-8")
    except UnicodeDecodeError as e:
        return [f"{path}: not UTF-8 ({e})"]

    if "﻿" in text:
        errors.append(f"{path}: contains a byte order mark")
    m = BAD_CONTENT.search(text)
    if m:
        errors.append(f"{path}: looks like an error page (found {m.group(0)!r})")

    header, body = records(text)
    if header != fields:
        errors.append(f"{path}: header {header or None} != schema {fields}")
        return errors

    ki, vi = fields.index(KEY), fields.index(VALUE)
    dates = []
    prev = None
    for i, row in enumerate(body, start=2):
        if len(errors) > 20:
            errors.append(f"{path}: too many errors, stopping")
            return errors
        if len(row) != len(fields):
            errors.append(f"{path}:{i}: {len(row)} fields, expected {len(fields)}")
            continue
        d, v = row[ki], row[vi]
        try:
            day = datetime.date.fromisoformat(d)
            if day.isoformat() != d:
                raise ValueError
        except ValueError:
            errors.append(f"{path}:{i}: bad date {d!r}")
            continue
        try:
            x = float(v)
            if not VALUE_RANGE[0] <= x <= VALUE_RANGE[1]:
                errors.append(f"{path}:{i}: value {v!r} outside {VALUE_RANGE}")
        except ValueError:
            errors.append(f"{path}:{i}: value {v!r} is not a number")
        if prev is not None and day <= prev:
            errors.append(f"{path}:{i}: date {d} not after previous {prev} (duplicate or out of order)")
        if day > datetime.date.today() + datetime.timedelta(days=1):
            errors.append(f"{path}:{i}: date {d} is in the future")
        prev = day
        dates.append(d)

    n = len(body)
    if n < MIN_ROWS:
        errors.append(f"{path}: {n} rows, minimum is {MIN_ROWS}")

    try:
        base = baseline_text(ref, path) if ref else None
    except RuntimeError as e:
        errors.append(str(e))
        return errors
    b = "n/a"
    if base is not None:
        bh, bbody = records(base)
        b = len(bbody)
        if n < FLOOR * b:
            errors.append(f"{path}: {n} rows, below {FLOOR:.0%} of {b} in {ref}")
        if KEY in bh:
            old = {r[bh.index(KEY)] for r in bbody if len(r) == len(bh)}
            removed = sorted(old - set(dates))
            if removed:
                print(f"     {path}: {len(removed)} dates removed since {ref}: {removed[:10]}")
            if old and len(removed) > MAX_REMOVED * len(old):
                errors.append(f"{path}: {len(removed)} of {len(old)} dates removed since {ref}")
            if old and dates and max(dates) < max(old):
                errors.append(f"{path}: latest date {max(dates)} is before {max(old)} in {ref}")

    latest = dates[-1] if dates else None
    print(f"{'FAIL' if errors else 'ok  '} {path}: {n} rows, latest {latest} (baseline {b})")
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".", help="directory holding datapackage.json and data/")
    ap.add_argument("--baseline-ref", default="HEAD", help="git ref to compare against (pass '' to skip; an unreadable ref is a failure)")
    args = ap.parse_args()
    root = Path(args.root)
    pkg = json.loads((root / "datapackage.json").read_text(encoding="utf-8"))

    errors = []
    for res in pkg["resources"]:
        errors += check_resource(res, root, args.baseline_ref)
    if errors:
        print("\nValidation FAILED, not committing:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1
    print("Validation passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
