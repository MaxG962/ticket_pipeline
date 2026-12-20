from pathlib import Path
import shutil
import duckdb

from pipeline.ingest import run_ingest

from pipeline.ingest import prepare_month_frames, run_ingest


def test_missing_ticket_id_is_quarantined(tmp_path: Path) -> None:
    csv_path = tmp_path / "TB_tickets_2026_01.csv"
    csv_path.write_text(
        "TICKET_ID,CREATED,CLOSED,ISSUE,AREA,STATE,VIA,CUST_NAME,PHONE,CUST_ID,PLAN\n"
        "TB1001,21-11-2025 10:10,,NO INTERNET,KALOOR,OPEN,APP,Customer A,9999999999,C1001,HOME\n"
        ",22-11-2025 10:10,,NO INTERNET,KAKKANAD,OPEN,PHONE,Customer B,8888888888,C1002,HOME\n",
        encoding="utf-8",
    )

    loaded_df, quarantined_df, rows_read = prepare_month_frames(csv_path, "2026-01")

    assert rows_read == 2
    assert len(loaded_df) == 1
    assert len(quarantined_df) == 1
    assert quarantined_df.iloc[0]["quarantine_reason"] == "MISSING_TICKET_ID"
    assert "CUST_NAME" not in loaded_df.columns
    assert "PHONE" not in loaded_df.columns
    assert "CUST_NAME" not in quarantined_df.columns
    assert "PHONE" not in quarantined_df.columns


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