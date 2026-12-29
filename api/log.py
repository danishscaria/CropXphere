"""Shows the log of checks. Run it on the computer that runs the server.

    python -m api.log                 the last 20 checks
    python -m api.log --csv log.csv   everything, as a spreadsheet file
"""
import argparse
import csv

from .db import Database, PredictionRow
from .settings import from_env

COLUMNS = [c.name for c in PredictionRow.__table__.columns]


def main() -> None:
    parser = argparse.ArgumentParser(description="Shows the log of checks.")
    parser.add_argument("--csv", metavar="FILE")
    args = parser.parse_args()
    db = Database(from_env().database_url)
    rows = db.latest(None if args.csv else 20)
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            out = csv.writer(f)
            out.writerow(COLUMNS)
            out.writerows([getattr(r, c) for c in COLUMNS] for r in rows)
        print(f"{len(rows)} checks written to {args.csv}")
        return
    for r in rows:
        confidence = "" if r.confidence is None else f"{r.confidence:.0%}"
        severity = "" if r.severity_pct is None else f"{r.severity_level} {r.severity_pct}%"
        print(f"{r.ts}  {r.crop:8} {r.status:11} {r.disease or '':24} {confidence:5} {severity:16} "
              f"{r.duration_ms} ms{'  sample' if r.sample else ''}")
    print(f"{len(rows)} checks shown.")


if __name__ == "__main__":
    main()
