from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

DEFAULT_DB_PATH = Path("data/clean/civicpulse.duckdb")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Print row counts for the CivicPulse DuckDB warehouse tables."
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help=f"Path to the DuckDB database (default: {DEFAULT_DB_PATH})",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.db_path.exists():
        print(f"Database not found: {args.db_path}")
        return 1

    with duckdb.connect(str(args.db_path), read_only=True) as con:
        clean_count = con.execute("SELECT COUNT(*) FROM tickets_clean").fetchone()[0]
        quarantine_count = con.execute(
            "SELECT COUNT(*) FROM tickets_quarantine"
        ).fetchone()[0]
        run_log_count = con.execute("SELECT COUNT(*) FROM ingest_run_log").fetchone()[0]

    total_rows = clean_count + quarantine_count

    print(f"Database: {args.db_path}")
    print(f"  tickets_clean        {clean_count:,}")
    print(f"  tickets_quarantine   {quarantine_count:,}")
    print(f"  rows_set_aside       {quarantine_count:,}")
    print(f"  total                {total_rows:,}")
    print(f"  ingest_run_log       {run_log_count:,}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())