from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import duckdb

DEFAULT_DB_PATH = Path("data/clean/civicpulse.duckdb")
DEFAULT_SQL_DIR = Path("sql")


@dataclass(frozen=True)
class TableSpec:
    sql_file: str
    table_name: str


BUILD_ORDER: tuple[TableSpec, ...] = (
    TableSpec("dim_category.sql", "dim_category"),
    TableSpec("dim_area.sql", "dim_area"),
    TableSpec("dim_calendar.sql", "dim_calendar"),
    TableSpec("fact_tickets.sql", "fact_tickets"),
    TableSpec("daily_tickets.sql", "daily_tickets"),
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build analytical DuckDB tables from sql/*.sql in dependency order."
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help=f"Path to target DuckDB database (default: {DEFAULT_DB_PATH})",
    )
    parser.add_argument(
        "--sql-dir",
        type=Path,
        default=DEFAULT_SQL_DIR,
        help=f"Directory containing SQL definitions (default: {DEFAULT_SQL_DIR})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate SQL files exist and print execution order without modifying the DB.",
    )
    return parser.parse_args()


def validate_sql_files(sql_dir: Path, specs: tuple[TableSpec, ...]) -> list[Path]:
    resolved: list[Path] = []
    missing: list[Path] = []
    for spec in specs:
        path = sql_dir / spec.sql_file
        if not path.is_file():
            missing.append(path)
        else:
            resolved.append(path)

    if missing:
        missing_str = ", ".join(str(p) for p in missing)
        raise FileNotFoundError(f"Missing required SQL file(s): {missing_str}")
    return resolved


def build_tables(db_path: Path, sql_dir: Path, dry_run: bool = False) -> dict[str, int]:
    sql_paths = validate_sql_files(sql_dir, BUILD_ORDER)

    if dry_run:
        for spec, path in zip(BUILD_ORDER, sql_paths):
            print(f"[DRY RUN] {spec.table_name:<16} <- {path}")
        return {}

    if not db_path.exists():
        raise FileNotFoundError(f"Target DuckDB database not found: {db_path}")

    counts: dict[str, int] = {}
    empty_tables: list[str] = []

    with duckdb.connect(str(db_path)) as con:
        for spec, path in zip(BUILD_ORDER, sql_paths):
            sql = path.read_text(encoding="utf-8").strip()
            if not sql:
                raise ValueError(f"SQL file is empty: {path}")
            con.execute(sql)
            row = con.execute(f"SELECT COUNT(*) FROM {spec.table_name}").fetchone()
            count = int(row[0]) if row is not None else 0
            counts[spec.table_name] = count
            print(f"Built {spec.table_name:<16} ({count:,} rows) from {path}")
            if count == 0:
                empty_tables.append(spec.table_name)

    if empty_tables:
        raise RuntimeError(
            f"Build completed with empty table(s): {', '.join(empty_tables)}"
        )

    return counts


def main() -> int:
    args = parse_args()
    try:
        counts = build_tables(
            db_path=args.db_path,
            sql_dir=args.sql_dir,
            dry_run=args.dry_run,
        )
    except (FileNotFoundError, ValueError, RuntimeError, duckdb.Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if not args.dry_run:
        total = sum(counts.values())
        print(f"\nVerified {len(counts)} tables non-empty (sum of row counts: {total:,}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())