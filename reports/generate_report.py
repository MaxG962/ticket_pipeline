
from pathlib import Path

import duckdb
import pandas as pd

# Import the five centralized KPI calculations
from pipeline.measures import (
    ticket_volume,
    median_time_to_close,
    percentile_90_time_to_close,
    open_backlog,
    share_closed_within_allowed_time,
)

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "tarang.duckdb"
TARGETS_PATH = BASE_DIR / "data" / "raw" / "TB_tickets_targets.csv"
REPORT_PATH = BASE_DIR / "reports" / "civicpulse_report.md"


def load_tickets():
    """Load ticket records from the DuckDB database."""

    con = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        tickets = con.execute(
            "SELECT * FROM raw_tickets"
        ).fetchdf()
    finally:
        con.close()

    # Standardize column names for measures.py
    tickets = tickets.rename(columns={
        "ticket_id": "TICKET_ID",
        "created_raw": "CREATED",
        "closed_raw": "CLOSED",
        "issue_raw": "ISSUE",
        "area_raw": "AREA",
        "state_raw": "STATE",
        "plan_raw": "PLAN",
        "cust_id": "CUST_ID",
        "via": "VIA",
    })

    return tickets


def generate_report():
    """Generate the CivicPulse KPI report."""

    tickets = load_tickets()
    targets = pd.read_csv(TARGETS_PATH)

    # Use the centralized measures module.
    # Do not calculate KPIs separately in this report.
    metrics = {
        "Total Ticket Volume": ticket_volume(tickets),
        "Median Time to Close": median_time_to_close(tickets),
        "90th Percentile Time to Close":
            percentile_90_time_to_close(tickets),
        "Open Backlog": open_backlog(tickets),
        "Closed Within Allowed Time":
            share_closed_within_allowed_time(tickets, targets),
    }

    # Format report
    report = [
        "# CivicPulse Customer Experience Report",
        "",
        "## Broadband Ticket Performance Analytics",
        "",
        "### Key Performance Indicators",
        "",
        "| KPI | Result |",
        "|---|---:|",
        f"| Total Ticket Volume | {metrics['Total Ticket Volume']:,} |",
        f"| Median Time to Close | {metrics['Median Time to Close']:.2f} hours |",
        f"| 90th Percentile Time to Close | {metrics['90th Percentile Time to Close']:.2f} hours |",
        f"| Open Backlog | {metrics['Open Backlog']:,} |",
        f"| Closed Within Allowed Time | {metrics['Closed Within Allowed Time']:.2f}% |",
        "",
        "### Data Source",
        "",
        "- Database: `data/tarang.duckdb`",
        "- Source table: `raw_tickets`",
        "- SLA targets: `data/raw/TB_tickets_targets.csv`",
        "- KPI calculations: `pipeline/measures.py`",
        "",
        "### Methodology",
        "",
        "All five KPIs are calculated using the centralized "
        "`pipeline.measures` module. The dashboard and this report "
        "therefore use the same calculation logic.",
    ]

    REPORT_PATH.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("CivicPulse report generated successfully!")
    print(f"Report location: {REPORT_PATH}")

    print("\nKPI Results:")
    for name, value in metrics.items():
        print(f"{name}: {value}")


if __name__ == "__main__":
    generate_report()
