from pathlib import Path
import shutil
import duckdb

from pipeline.ingest import run_ingest


def test_ingest_idempotent_and_order_independent(tmp_path: Path) -> None:
    m1 = Path("data/raw/TB_tickets_2026_01.csv")
    m2 = Path("data/raw/TB_tickets_2026_02.csv")
    if not m1.exists():
        m1 = Path("TB_tickets_2026_01.csv")
    if not m2.exists():
        m2 = Path("TB_tickets_2026_02.csv")
    if not (m1.exists() and m2.exists()):
        return

    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    shutil.copy(m1, raw_dir / "TB_tickets_2026_01.csv")
    shutil.copy(m2, raw_dir / "TB_tickets_2026_02.csv")

    fwd_db = tmp_path / "fwd.duckdb"
    rev_db = tmp_path / "rev.duckdb"

    assert run_ingest(raw_dir=raw_dir, db_path=fwd_db, reverse=False) == 0
    assert run_ingest(raw_dir=raw_dir, db_path=rev_db, reverse=True) == 0
    # Re-running on the same DB should keep counts identical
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