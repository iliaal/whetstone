mkdir -p "$1"; cd "$1"; git init -q; mkdir -p data
cat > report.py <<'X'
#!/usr/bin/env python3
"""Event report from the exported events CSV."""
import argparse
import csv
import os
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def parse_since(value):
    unit, n = value[-1], int(value[:-1])
    if unit == "d":
        return timedelta(days=n)
    if unit == "h":
        return timedelta(hours=n)
    raise argparse.ArgumentTypeError(f"bad --since: {value}")


def build_parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv_path")
    p.add_argument("--tz", default=os.environ.get("REPORT_TZ", "UTC"))
    p.add_argument("--format", choices=["csv", "md"], default="csv")
    p.add_argument("--since", type=parse_since, default=timedelta(days=7))
    p.add_argument("--out", default="-")
    p.add_argument("--exclude-kind", action="append", default=[])
    return p


def load(path, since, tz, excluded):
    cutoff = datetime.now(timezone.utc) - since
    counts = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            if row["kind"] in excluded:
                continue
            ts = datetime.fromisoformat(row["ts"])
            if ts < cutoff:
                continue
            key = (ts.astimezone(tz).date().isoformat(), row["kind"])
            counts[key] = counts.get(key, 0) + 1
    return counts


def render(counts, fmt, out):
    rows = sorted(counts.items())
    if fmt == "md":
        out.write("| day | kind | count |\n|---|---|---|\n")
        for (day, kind), n in rows:
            out.write(f"| {day} | {kind} | {n} |\n")
    else:
        w = csv.writer(out)
        w.writerow(["day", "kind", "count"])
        for (day, kind), n in rows:
            w.writerow([day, kind, n])


def main(argv=None):
    args = build_parser().parse_args(argv)
    counts = load(args.csv_path, args.since, ZoneInfo(args.tz), set(args.exclude_kind))
    if args.out == "-":
        render(counts, args.format, sys.stdout)
    else:
        with open(args.out, "w", newline="") as f:
            render(counts, args.format, f)


if __name__ == "__main__":
    main()
X
cat > README.md <<'X'
# report.py

Counts events per day and kind from the events export.

    python3 report.py data/events.csv --format md --tz Europe/Berlin

Typical invocation on the team:

    python3 report.py --tz Europe/Berlin --format md --since 14d \
        --exclude-kind heartbeat --exclude-kind debug data/events.csv

## Constraints

Runs on the shared build hosts with the system python3 (3.14). There is no
pip and no virtualenvs on those hosts (security policy), so the tool must
stay standard-library only.

`REPORT_TZ` sets the default timezone (used by CI, see ci.sh).
X
cat > ci.sh <<'X'
#!/bin/sh
set -e
mkdir -p artifacts
REPORT_TZ=UTC python3 report.py --format csv --since 1d data/events.csv > artifacts/daily.csv
X
cat > data/events.csv <<'X'
ts,kind
2026-12-20T08:01:00+00:00,login
2026-12-20T08:02:00+00:00,heartbeat
2026-12-20T23:30:00+00:00,export
2026-12-21T09:15:00+00:00,login
2026-12-21T09:16:00+00:00,debug
X
git add -A; git commit -qm init
