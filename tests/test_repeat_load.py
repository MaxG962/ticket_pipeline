from pathlib import Path
import shutil
import duckdb
import pytest

from pipeline.ingest import run_ingest


def _resolve_sample_csv(filename: str) -> Path | None:
    """Locate a real monthly ticket CSV in data/raw/ or the repo root."""
    for candidate in (Path("data/raw") / filename, Path(filename)):
        if candidate.exists():
            return candidate
    return None


def test_loading_same_month_twice_keeps_row_counts_unchanged(tmp_path: Path) -> None:
    source_csv = _resolve_sample_csv("TB_tickets_2026_01.csv")
    if source_csv is None:
        pytest.skip("TB_tickets_2026_01.csv not found in data/raw/ or repo root")

    raw_dir = tmp_path / "data" / "raw"
    raw_dir.mkdir(parents=True)
    db_path = tmp_path / "civicpulse.duckdb"

    # Copy the real CSV into an isolated temp directory so live data is never touched
    shutil.copy(source_csv, raw_dir / source_csv.name)

    # First load
    assert run_ingest(raw_dir=raw_dir, db_path=db_path) == 0
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        first_clean = con.execute("SELECT COUNT(*) FROM tickets_clean").fetchone()[0]
        first_quar = con.execute("SELECT COUNT(*) FROM tickets_quarantine").fetchone()[0]
        first_log = con.execute("SELECT COUNT(*) FROM ingest_run_log").fetchone()[0]
    finally:
        con.close()

    # Second (repeat) load of the exact same real CSV
    assert run_ingest(raw_dir=raw_dir, db_path=db_path) == 0
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        second_clean = con.execute("SELECT COUNT(*) FROM tickets_clean").fetchone()[0]
        second_quar = con.execute("SELECT COUNT(*) FROM tickets_quarantine").fetchone()[0]
        second_log = con.execute("SELECT COUNT(*) FROM ingest_run_log").fetchone()[0]
    finally:
        con.close()

    assert first_clean == second_clean > 0
    assert first_quar == second_quar
    assert first_log == second_log == 1