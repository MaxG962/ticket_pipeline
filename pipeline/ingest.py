
from pathlib import Path
from datetime import datetime
import sys
import uuid

import duckdb
import pandas as pd

from pipeline.validate import validate_tickets


# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data" / "raw"
CLEAN_DIR = PROJECT_DIR / "data" / "clean"

DATABASE_PATH = PROJECT_DIR / "data" / "tarang.duckdb"
SQL_FILE = PROJECT_DIR / "sql" / "staging.sql"


def create_staging_tables(connection):
    """Create staging tables if they do not already exist."""

    if not SQL_FILE.exists():
        raise FileNotFoundError(f"SQL file not found: {SQL_FILE}")

    sql_script = SQL_FILE.read_text(encoding="utf-8")
    connection.execute(sql_script)


def load_monthly_file(file_name: str) -> None:
    """Load one monthly CSV file into DuckDB."""

    source_file = RAW_DIR / file_name

    if not source_file.exists() or source_file.suffix.lower() != ".csv":
        raise FileNotFoundError(f"Monthly CSV file not found: {source_file}")

    if file_name == "TB_tickets_targets.csv":
        raise ValueError("The targets file is not a monthly ticket file.")

    # Read source CSV without automatically converting blanks to NaN.
    data = pd.read_csv(
        source_file,
        dtype="string",
        keep_default_na=False
    )

    rows_read = len(data)

    # Keep the original CSV row number (header is row 1).
    data["source_row_number"] = range(2, rows_read + 2)

    # Validate the ticket records.
    valid_rows, rejected_rows = validate_tickets(data)

    rows_loaded = len(valid_rows)
    rows_set_aside = len(rejected_rows)

    # Reconciliation check.
    if rows_read != rows_loaded + rows_set_aside:
        raise ValueError("Row reconciliation failed.")

    load_run_id = str(uuid.uuid4())
    started_at = datetime.now()

    # Extract the month from a filename such as TB_tickets_2025_11.csv.
    try:
        date_part = file_name.removeprefix("TB_tickets_").removesuffix(".csv")
        source_month = datetime.strptime(date_part, "%Y_%m").date().replace(day=1)
    except ValueError:
        raise ValueError(f"Unexpected monthly filename format: {file_name}")

    connection = duckdb.connect(str(DATABASE_PATH))

    try:
        create_staging_tables(connection)

        # Prevent accidental repeat loading of a successful file.
        previous_run = connection.execute(
            """
            SELECT COUNT(*)
            FROM load_run_log
            WHERE source_file = ? AND status = 'SUCCESS'
            """,
            [file_name]
        ).fetchone()[0]

        if previous_run > 0:
            print(f"{file_name} has already been loaded successfully.")
            return

        connection.execute("BEGIN TRANSACTION")

        # Find the next reject ID.
        next_reject_id = connection.execute(
            "SELECT COALESCE(MAX(reject_id), 0) + 1 FROM ticket_rejects"
        ).fetchone()[0]

        # Insert valid records into raw_tickets.
        raw_records = []

        for _, row in valid_rows.iterrows():
            raw_records.append((
                str(row["TICKET_ID"]),
                str(row["CREATED"]),
                str(row["CLOSED"]),
                str(row["ISSUE"]),
                str(row["AREA"]),
                str(row["STATE"]),
                str(row["VIA"]),
                str(row["CUST_ID"]),
                str(row["PLAN"]),
                file_name,
                int(row["source_row_number"]),
                load_run_id
            ))

        if raw_records:
            connection.executemany(
                """
                INSERT INTO raw_tickets (
                    ticket_id, created_raw, closed_raw,
                    issue_raw, area_raw, state_raw,
                    via, cust_id, plan_raw,
                    source_file, source_row_number, load_run_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                raw_records
            )

        # Insert rejected records into ticket_rejects.
        reject_records = []

        for position, (_, row) in enumerate(rejected_rows.iterrows()):
            reason_code = row["reason_code"]

            reject_records.append((
                next_reject_id + position,
                load_run_id,
                file_name,
                int(row["source_row_number"]),
                str(row["TICKET_ID"]) or None,
                reason_code,
                f"Validation failed: {reason_code}",
                datetime.now()
            ))

        if reject_records:
            connection.executemany(
                """
                INSERT INTO ticket_rejects (
                    reject_id, load_run_id, source_file,
                    source_row_number, ticket_id,
                    reason_code, reason_detail, rejected_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                reject_records
            )

        completed_at = datetime.now()
        duration_seconds = (completed_at - started_at).total_seconds()

        # Record the loading results.
        connection.execute(
            """
            INSERT INTO load_run_log (
                load_run_id, source_file, source_month,
                started_at, completed_at,
                rows_read, rows_loaded, rows_set_aside,
                status, duration_seconds
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                load_run_id,
                file_name,
                source_month,
                started_at,
                completed_at,
                rows_read,
                rows_loaded,
                rows_set_aside,
                "SUCCESS",
                duration_seconds
            ]
        )

        connection.execute("COMMIT")

        print("\nMonthly file loaded successfully!")
        print(f"Source file: {file_name}")
        print(f"Rows read: {rows_read}")
        print(f"Rows loaded: {rows_loaded}")
        print(f"Rows set aside: {rows_set_aside}")
        print(f"Reconciliation: {rows_read} = {rows_loaded} + {rows_set_aside}")
        print(f"Load run ID: {load_run_id}")

    except Exception:
        connection.execute("ROLLBACK")
        raise

    finally:
        connection.close()


import duckdb


def load_month(month: str, raw_dir: Path, clean_dir: Path) -> int:
    """Replace a month's clean Parquet output from matching raw CSV or Parquet files.

    Source files must include YYYY-MM in their filename. Replacing the monthly
    output makes reruns idempotent: each run starts from the raw source files.
    Returns the number of rows written.
    """
    if len(month) != 7 or month[4] != "-" or not month[:4].isdigit() or not month[5:].isdigit():
        raise ValueError("month must use YYYY-MM format")

    filename_month = month.replace("-", "_")
    sources = sorted(
        [*raw_dir.glob(f"*{month}*.parquet"), *raw_dir.glob(f"*{filename_month}*.csv")]
    )
    if not sources:
        raise FileNotFoundError(f"No CSV or parquet files found for {month} in {raw_dir}")

    clean_dir.mkdir(parents=True, exist_ok=True)
    output = clean_dir / f"tickets_{month}.parquet"
    source_sqls = []
    for path in sources:
        path_sql = "'" + str(path.resolve()).replace("'", "''") + "'"
        if path.suffix.lower() == ".csv":
            source_sqls.append(f"read_csv_auto({path_sql}, header = true)")
        else:
            source_sqls.append(f"read_parquet({path_sql})")
    output_sql = str(output.resolve()).replace("'", "''")
    output.unlink(missing_ok=True)

    with duckdb.connect() as connection:
        connection.execute(
            f"COPY ({' UNION ALL BY NAME '.join(f'SELECT * FROM {source}' for source in source_sqls)}) "
            f"TO '{output_sql}' (FORMAT PARQUET)"
        )
        return connection.execute(
            "SELECT COUNT(*) FROM read_parquet(?)", [str(output.resolve())]
        ).fetchone()[0]


def main() -> int:
    """Load all 12 monthly ticket CSV files."""

    try:
        CLEAN_DIR.mkdir(parents=True, exist_ok=True)

        monthly_files = sorted(
            file
            for file in RAW_DIR.glob("TB_tickets_*.csv")
            if file.name != "TB_tickets_targets.csv"
        )

        if len(monthly_files) != 12:
            raise ValueError(
                f"Expected 12 monthly files, found {len(monthly_files)}"
            )

        print(f"Found {len(monthly_files)} monthly files.")

        for file in monthly_files:
            print(f"\n{'=' * 50}")
            print(f"Processing: {file.name}")
            print("=" * 50)

            load_monthly_file(file.name)

        print("\nAll 12 monthly files processed.")
        return 0

    except Exception as error:
        print(f"Loader failed: {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())

