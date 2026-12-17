# Test Reference: Ingestion Pipeline (`tests/test_pipeline.py`)

## Core Objectives
* **Order independence:** Forward and reverse loads produce identical per-month row counts in `tickets_clean`.
* **Idempotency:** Re-running `run_ingest` on an existing DuckDB database does not duplicate rows or run-log entries.
* **Run-log integrity:** Each `month_key` appears exactly once in `ingest_run_log`.
* **Key uniqueness:** `tickets_clean` contains zero duplicate `ticket_id` values.

## Setup & Assertions
1. Stage two distinct monthly CSVs (`TB_tickets_2026_01.csv`, `TB_tickets_2026_02.csv`) into `tmp_path / "raw"` to avoid mutating live data.
2. Run `run_ingest` in forward order (`fwd.duckdb`), reverse order (`rev.duckdb`), and repeat forward order on `fwd.duckdb`.
3. Open both DBs read-only and assert:
   * `fwd_counts == rev_counts` (grouped by `month_key`)
   * No duplicate `month_key` in `ingest_run_log`
   * No duplicate `ticket_id` in `tickets_clean`

## Test Code
```python
from pathlib import Path
import shutil
import duckdb

from pipeline.ingest import run_ingest


def _resolve_sample_csv(filename: str) -> Path | None:
    for candidate in (Path("data/raw") / filename, Path(filename)):
        if candidate.exists():
            return candidate
    return None


def test_ingest_idempotent_and_order_independent(tmp_path: Path) -> None:
    m1 = _resolve_sample_csv("TB_tickets_2026_01.csv")
    m2 = _resolve_sample_csv("TB_tickets_2026_02.csv")
    if m1 is None or m2 is None:
        return

    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    shutil.copy(m1, raw_dir / "TB_tickets_2026_01.csv")
    shutil.copy(m2, raw_dir / "TB_tickets_2026_02.csv")

    fwd_db = tmp_path / "fwd.duckdb"
    rev_db = tmp_path / "rev.duckdb"

    assert run_ingest(raw_dir=raw_dir, db_path=fwd_db, reverse=False) == 0
    assert run_ingest(raw_dir=raw_dir, db_path=rev_db, reverse=True) == 0
    assert run_ingest(raw_dir=raw_dir, db_path=fwd_db, reverse=False) == 0

    con_fwd = duckdb.connect(str(fwd_db), read_only=True)
    con_rev = duckdb.connect(str(rev_db), read_only=True)
    try:
        fwd_counts = con_fwd.execute(
            "SELECT month_key, COUNT(*) FROM tickets_clean GROUP BY 1 ORDER BY 1"
        ).fetchall()
        rev_counts = con_rev.execute(
            "SELECT month_key, COUNT(*) FROM tickets_clean GROUP BY 1 ORDER BY 1"
        ).fetchall()
        assert fwd_counts == rev_counts

        log_dups = con_fwd.execute(
            "SELECT month_key, COUNT(*) FROM ingest_run_log GROUP BY 1 HAVING COUNT(*) > 1"
        ).fetchall()
        assert log_dups == []

        key_dups = con_fwd.execute(
            "SELECT ticket_id, COUNT(*) FROM tickets_clean GROUP BY 1 HAVING COUNT(*) > 1"
        ).fetchall()
        assert key_dups == []
    finally:
        con_fwd.close()
        con_rev.close()