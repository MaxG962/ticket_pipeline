from __future__ import annotations

import shutil
from pathlib import Path

import duckdb
import pytest

from pipeline.build_tables import DEFAULT_DB_PATH, DEFAULT_SQL_DIR, build_tables


EXPECTED_TABLES = (
    "dim_category",
    "dim_area",
    "dim_calendar",
    "fact_tickets",
    "daily_tickets",
)


@pytest.fixture()
def temp_db(tmp_path: Path) -> Path:
    if not DEFAULT_DB_PATH.exists():
        pytest.skip(f"Database not found at {DEFAULT_DB_PATH}; run ingest first.")
    target = tmp_path / "civicpulse_test.duckdb"
    shutil.copy2(DEFAULT_DB_PATH, target)
    return target


def test_build_tables_populates_and_conserves_counts(temp_db: Path) -> None:
    counts = build_tables(db_path=temp_db, sql_dir=DEFAULT_SQL_DIR)

    # All five expected tables were built and are non-empty
    assert set(counts.keys()) == set(EXPECTED_TABLES)
    for table in EXPECTED_TABLES:
        assert counts[table] > 0, f"{table} should not be empty"

    con = duckdb.connect(str(temp_db), read_only=True)
    try:
        # fact_tickets grain: one row per unique ticket_id
        fact_rows, distinct_ids = con.execute(
            "SELECT COUNT(*), COUNT(DISTINCT ticket_id) FROM fact_tickets"
        ).fetchone()
        assert fact_rows == distinct_ids, "fact_tickets contains duplicate ticket_id values"

        # daily_tickets conservation: created == fact_rows, and closed + open == created
        daily_created, daily_closed, daily_open = con.execute(
            """
            SELECT
                SUM(tickets_created),
                SUM(tickets_closed),
                SUM(tickets_open)
            FROM daily_tickets
            """
        ).fetchone()
        assert daily_created == fact_rows
        assert daily_closed + daily_open == daily_created
    finally:
        con.close()

        # Re-running build_tables is idempotent
        rerun_counts = build_tables(db_path=temp_db, sql_dir=DEFAULT_SQL_DIR)
        assert rerun_counts == counts