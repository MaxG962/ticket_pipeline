from datetime import datetime, timezone
from pathlib import Path
import sys
import time
import duckdb
import pandas as pd

from pipeline.list_months import discover_files, extract_month_key

DATE_FORMATS = (
    "%d-%m-%Y %H:%M",
    "%d-%m-%Y %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M:%S",
    "%d/%m/%y %I:%M %p",
    "%d/%m/%Y %I:%M %p",
)

AREA_MAP = {
    "ALUVA": "ALUVA",
    "ALWAYE": "ALUVA",
    "EDAPPALLY": "EDAPPALLY",
    "EDAPALLY": "EDAPPALLY",
    "KAKKANAD": "KAKKANAD",
    "KAKKANAD EAST": "KAKKANAD EAST",
    "KKD": "KAKKANAD",
}


def parse_timestamp(series: pd.Series) -> pd.Series:
    cleaned = series.fillna("").astype(str).str.strip()
    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    for fmt in DATE_FORMATS:
        mask = parsed.isna() & (cleaned != "")
        if not mask.any():
            break
        parsed.loc[mask] = pd.to_datetime(cleaned.loc[mask], format=fmt, errors="coerce")
    return parsed


def normalize_area(val: str) -> str:
    v = (val or "").strip()
    if not v:
        return "Unallocated"
    upper = " ".join(v.upper().split())
    return AREA_MAP.get(upper, upper)


def prepare_month_frames(
    csv_path: Path, month_key: str
) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    raw_df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    rows_read = len(raw_df)

    df = raw_df.copy()
    df["source_file"] = csv_path.name
    df["month_key"] = month_key
    df["ticket_id"] = df["TICKET_ID"].astype(str).str.strip()
    df["issue_raw"] = df["ISSUE"].astype(str).str.strip()
    df["issue_norm"] = (
        df["issue_raw"].str.upper().str.replace(r"\s+", " ", regex=True)
    )
    df["area_clean"] = df["AREA"].apply(normalize_area)
    df["state_clean"] = df["STATE"].astype(str).str.strip().str.upper()
    df["via_clean"] = df["VIA"].astype(str).str.strip().str.upper()
    df["cust_id_clean"] = df["CUST_ID"].astype(str).str.strip()
    df["plan_clean"] = df["PLAN"].astype(str).str.strip()
    df["created_at"] = parse_timestamp(df["CREATED"])
    df["closed_at"] = parse_timestamp(df["CLOSED"])
    df["_row_order"] = range(rows_read)

    # Set aside invalid, test, non-fault, or reversed-timestamp rows with a reason code
    reason = pd.Series("", index=df.index, dtype="object")
    reason.loc[(df["ticket_id"] == "") & (reason == "")] = "MISSING_TICKET_ID"
    reason.loc[df["created_at"].isna() & (reason == "")] = "INVALID_CREATED_TS"
    reason.loc[(df["issue_norm"] == "TEST") & (reason == "")] = "TEST_TICKET"
    reason.loc[
        df["issue_norm"].isin({"INSTALLATION", "BILLING"}) & (reason == "")
    ] = "EXCLUDED_NON_FAULT"
    reason.loc[
        df["created_at"].notna()
        & df["closed_at"].notna()
        & (df["closed_at"] < df["created_at"])
        & (reason == "")
    ] = "CLOSED_BEFORE_CREATED"

    # Keep one canonical row per ticket_id among valid fault rows; quarantine duplicates
    candidates = df[reason == ""].sort_values(["ticket_id", "_row_order"])
    dup_mask = candidates.duplicated(subset=["ticket_id"], keep="first")
    reason.loc[candidates.index[dup_mask]] = "DUPLICATE_TICKET_ID"

    df["quarantine_reason"] = reason

    clean_cols = [
        "ticket_id",
        "month_key",
        "source_file",
        "created_at",
        "closed_at",
        "issue_raw",
        "issue_norm",
        "area_clean",
        "state_clean",
        "via_clean",
        "cust_id_clean",
        "plan_clean",
    ]
    loaded_df = df[df["quarantine_reason"] == ""][clean_cols].copy()

    # Never carry CUST_NAME or PHONE into quarantined or warehouse tables
    quarantine_cols = [
        "ticket_id",
        "month_key",
        "source_file",
        "CREATED",
        "CLOSED",
        "ISSUE",
        "AREA",
        "STATE",
        "VIA",
        "CUST_ID",
        "PLAN",
        "quarantine_reason",
    ]
    quarantined_df = df[df["quarantine_reason"] != ""][quarantine_cols].copy()

    assert rows_read == len(loaded_df) + len(quarantined_df), (
        f"Row reconciliation mismatch for {csv_path.name}: "
        f"read={rows_read}, loaded={len(loaded_df)}, quarantined={len(quarantined_df)}"
    )
    return loaded_df, quarantined_df, rows_read


def init_db(db_path: Path) -> duckdb.DuckDBPyConnection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS tickets_clean (
            ticket_id VARCHAR PRIMARY KEY,
            month_key VARCHAR,
            source_file VARCHAR,
            created_at TIMESTAMP,
            closed_at TIMESTAMP,
            issue_raw VARCHAR,
            issue_norm VARCHAR,
            area_clean VARCHAR,
            state_clean VARCHAR,
            via_clean VARCHAR,
            cust_id_clean VARCHAR,
            plan_clean VARCHAR
        );

        CREATE TABLE IF NOT EXISTS tickets_quarantine (
            ticket_id VARCHAR,
            month_key VARCHAR,
            source_file VARCHAR,
            CREATED VARCHAR,
            CLOSED VARCHAR,
            ISSUE VARCHAR,
            AREA VARCHAR,
            STATE VARCHAR,
            VIA VARCHAR,
            CUST_ID VARCHAR,
            PLAN VARCHAR,
            quarantine_reason VARCHAR
        );

        CREATE TABLE IF NOT EXISTS ingest_run_log (
            month_key VARCHAR PRIMARY KEY,
            source_file VARCHAR,
            rows_read BIGINT,
            rows_loaded BIGINT,
            rows_quarantined BIGINT,
            duration_seconds DOUBLE,
            updated_at TIMESTAMP
        );
        """
    )
    return con


def ingest_file(con: duckdb.DuckDBPyConnection, file_path: Path) -> None:
    start = time.perf_counter()
    month_key = extract_month_key(file_path)
    loaded_df, quarantined_df, rows_read = prepare_month_frames(file_path, month_key)

    con.execute("BEGIN TRANSACTION;")
    try:
        con.execute("DELETE FROM tickets_clean WHERE month_key = ?;", [month_key])
        con.execute("DELETE FROM tickets_quarantine WHERE month_key = ?;", [month_key])

        con.register("loaded_batch", loaded_df)
        con.execute("INSERT OR REPLACE INTO tickets_clean SELECT * FROM loaded_batch;")
        con.unregister("loaded_batch")

        con.register("quarantined_batch", quarantined_df)
        con.execute("INSERT INTO tickets_quarantine SELECT * FROM quarantined_batch;")
        con.unregister("quarantined_batch")

        rows_loaded = len(loaded_df)
        rows_quarantined = len(quarantined_df)
        elapsed = round(time.perf_counter() - start, 4)
        now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

        con.execute(
            """
            INSERT OR REPLACE INTO ingest_run_log (
                month_key, source_file, rows_read, rows_loaded, rows_quarantined, duration_seconds, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            [month_key, file_path.name, rows_read, rows_loaded, rows_quarantined, elapsed, now_utc],
        )
        con.execute("COMMIT;")
    except Exception:
        con.execute("ROLLBACK;")
        raise

    print(
        f"[{month_key}] file={file_path.name} read={rows_read} "
        f"loaded={rows_loaded} quarantined={rows_quarantined} time={elapsed}s"
    )


def run_ingest(
    raw_dir: Path = Path("data/raw"),
    db_path: Path = Path("data/clean/civicpulse.duckdb"),
    limit: int | None = None,
    reverse: bool = False,
) -> int:
    files = discover_files(raw_dir=raw_dir, reverse=reverse)
    if limit is not None:
        files = files[:limit]

    if not files:
        print(f"No data files found in {raw_dir}.")
        return 0

    con = init_db(db_path)
    try:
        for file_path in files:
            ingest_file(con, file_path)
    finally:
        con.close()

    return 0


def main() -> int:
    limit = None
    reverse = "--reverse" in sys.argv
    raw_dir = Path("data/raw")
    db_path = Path("data/clean/civicpulse.duckdb")

    for arg in sys.argv[1:]:
        if arg == "--reverse":
            reverse = True
        elif arg.startswith("--limit="):
            limit = int(arg.split("=", 1)[1])
        elif arg.startswith("--raw-dir="):
            raw_dir = Path(arg.split("=", 1)[1])
        elif arg.startswith("--db-path="):
            db_path = Path(arg.split("=", 1)[1])

    return run_ingest(raw_dir=raw_dir, db_path=db_path, limit=limit, reverse=reverse)


if __name__ == "__main__":
    sys.exit(main())