from pathlib import Path

import duckdb

from pipeline.ingest import load_month


def test_loading_same_month_twice_keeps_row_counts_unchanged(tmp_path: Path) -> None:
    raw_dir = tmp_path / "data" / "raw"
    clean_dir = tmp_path / "data" / "clean"
    raw_dir.mkdir(parents=True)
    source = raw_dir / "tickets_2024-01.parquet"
    with duckdb.connect() as connection:
        connection.execute(
            "COPY (SELECT * FROM (VALUES (1, 'open'), (2, 'closed')) "
            "AS tickets(ticket_id, state)) TO '" + str(source).replace("'", "''") + "' "
            "(FORMAT PARQUET)"
        )

    first_count = load_month("2024-01", raw_dir, clean_dir)
    second_count = load_month("2024-01", raw_dir, clean_dir)

    print(f"Row counts: first load={first_count}, second load={second_count}")
    assert first_count == second_count == 2
