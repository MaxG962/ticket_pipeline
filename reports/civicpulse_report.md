# CivicPulse Customer Experience Report

## Broadband Ticket Performance Analytics

### Key Performance Indicators

| KPI | Result |
|---|---:|
| Total Ticket Volume | 34,760 |
| Median Time to Close | 12.75 hours |
| 90th Percentile Time to Close | 72.53 hours |
| Open Backlog | 3,416 |
| Closed Within Allowed Time | 78.83% |

### Data Source

- Database: `data/tarang.duckdb`
- Source table: `raw_tickets`
- SLA targets: `data/raw/TB_tickets_targets.csv`
- KPI calculations: `pipeline/measures.py`

### Methodology

All five KPIs are calculated using the centralized `pipeline.measures` module. The dashboard and this report therefore use the same calculation logic.