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
        fact_rows, distinct_ids, fact_closed, fact_open = con.execute(
            """
            SELECT 
                COUNT(*), 
                COUNT(DISTINCT ticket_id), 
                SUM(CASE WHEN is_closed THEN 1 ELSE 0 END),
                SUM(CASE WHEN NOT is_closed THEN 1 ELSE 0 END) 
            FROM fact_tickets
            """
        ).fetchone()
        assert fact_rows == distinct_ids, "fact_tickets contains duplicate ticket_id values"

        # daily_tickets conservation: created and closed totals match fact_tickets
        daily_created, daily_closed = con.execute(
            """
            SELECT
                SUM(tickets_created),
                SUM(tickets_closed)
            FROM daily_tickets
            """
        ).fetchone()
        assert daily_created == fact_rows
        assert daily_closed == fact_closed

        # End-of-period open backlog matches currently open tickets in fact_tickets
        final_open = con.execute(
            """
            SELECT SUM (tickets_open)
            FROM daily_tickets
            WHERE ticket_date = (SELECT MAX(ticket_date) FROM daily_tickets)
            """
        ).fetchone()[0]
        assert final_open == fact_open
    finally:
        con.close()

        # Re-running build_tables is idempotent (kept outside finally)
        rerun_counts = build_tables(db_path=temp_db, sql_dir=DEFAULT_SQL_DIR)
        assert rerun_counts == counts