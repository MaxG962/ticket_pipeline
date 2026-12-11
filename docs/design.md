
# CivicPulse Phase 1 – Technical Design

**Client:** Tarang Broadband Private Limited  
**Repository:** ticket_pipeline  
**Document Version:** 0.1  
**Status:** Draft – Pending Approval  
**Prepared by:** Data Warehouse Team  
**Date:** 09 December 2026

---

## 1. Purpose

This document describes the proposed DuckDB warehouse architecture, table definitions, data validation rules, row-check reason codes and monthly data-loading approach for CivicPulse Phase 1.

The solution will process 12 months of ticket data and support weekly and monthly service analytics.

## 2. Technology Stack

- Python 3.11+
- DuckDB
- Parquet
- Pandas / Polars
- Pandera
- Streamlit
- Docker
- GitHub Actions
- SQL

## 3. Warehouse Tables

### 3.1 raw_tickets

**Purpose:** Preserve source ticket records for traceability.

Proposed columns:

- ticket_id – VARCHAR
- created_raw – VARCHAR
- closed_raw – VARCHAR
- issue_raw – VARCHAR
- area_raw – VARCHAR
- state_raw – VARCHAR
- via – VARCHAR
- cust_id – VARCHAR
- plan_raw – VARCHAR
- source_file – VARCHAR
- source_row_number – BIGINT
- load_run_id – VARCHAR

Customer names and phone numbers must not be copied into analytical tables.

### 3.2 ticket_rejects

**Purpose:** Store records that fail validation.

Proposed columns:

- reject_id – BIGINT
- load_run_id – VARCHAR
- source_file – VARCHAR
- source_row_number – BIGINT
- ticket_id – VARCHAR
- reason_code – VARCHAR
- reason_detail – VARCHAR
- rejected_at – TIMESTAMP

### 3.3 load_run_log

**Purpose:** Maintain an audit record for every file load.

Proposed columns:

- load_run_id – VARCHAR
- source_file – VARCHAR
- source_month – DATE
- started_at – TIMESTAMP
- completed_at – TIMESTAMP
- rows_read – BIGINT
- rows_loaded – BIGINT
- rows_set_aside – BIGINT
- status – VARCHAR
- duration_seconds – DOUBLE

Reconciliation rule:

rows_read = rows_loaded + rows_set_aside

### 3.4 fact_tickets

**Purpose:** Store validated ticket-level analytical records.

Proposed columns:

- ticket_key – BIGINT
- ticket_id – VARCHAR
- customer_id – VARCHAR
- created_at – TIMESTAMP
- closed_at – TIMESTAMP
- ticket_state – VARCHAR
- issue_key – BIGINT
- area_key – BIGINT
- channel – VARCHAR
- plan_type – VARCHAR
- created_date_key – INTEGER
- closed_date_key – INTEGER
- source_file – VARCHAR
- source_row_number – BIGINT
- load_run_id – VARCHAR

### 3.5 dim_issue

**Purpose:** Maintain standard issue categories and issue groups.

Proposed columns:

- issue_key – BIGINT
- source_issue – VARCHAR
- standard_issue – VARCHAR
- issue_group – VARCHAR
- is_in_scope – BOOLEAN

### 3.6 dim_area

**Purpose:** Maintain standardised service areas.

Proposed columns:

- area_key – BIGINT
- area_name – VARCHAR
- source_area – VARCHAR
- is_unallocated – BOOLEAN

Blank area values will be mapped to Unallocated.

### 3.7 dim_date

**Purpose:** Support calendar-based reporting.

Proposed columns:

- date_key – INTEGER
- calendar_date – DATE
- day – INTEGER
- month – INTEGER
- month_name – VARCHAR
- quarter – INTEGER
- year – INTEGER
- week_start_date – DATE

### 3.8 sla_targets

**Purpose:** Store permitted resolution times by issue group and plan.

Proposed columns:

- target_id – BIGINT
- issue_group – VARCHAR
- plan_type – VARCHAR
- allowed_hours – DOUBLE

Final structure must be checked against the supplied SLA targets file.

### 3.9 daily_ticket_summary

**Purpose:** Store daily ticket measures by date, area and issue.

Proposed columns:

- summary_date – DATE
- area_key – BIGINT
- issue_key – BIGINT
- tickets_opened – BIGINT
- tickets_closed – BIGINT
- open_tickets_eod – BIGINT
- overdue_open_tickets – BIGINT

---

## 4. Row Validation Reason Codes

The following codes are proposed. They must be reviewed and approved before implementation.

| Reason Code | Meaning |
|---|---|
| MISSING_TICKET_ID | Ticket identifier is missing. |
| INVALID_CREATED_DATE | Creation timestamp is missing or invalid. |
| INVALID_CLOSED_DATE | Closing timestamp cannot be parsed. |
| CLOSED_BEFORE_CREATED | Closing timestamp is earlier than creation timestamp. |
| UNKNOWN_ISSUE | Issue category does not match an approved mapping. |
| UNKNOWN_AREA | Area cannot be matched to an approved mapping. |
| INVALID_STATE | Ticket state is not in the approved state list. |
| DUPLICATE_TICKET_RECORD | Duplicate source record is identified under the approved rule. |
| MISSING_CUSTOMER_ID | Customer ID is missing. |
| INVALID_PLAN | Plan value cannot be matched to an approved mapping. |

### Special Data Treatments

| Treatment | Meaning |
|---|---|
| TEST_TICKET | Test records are excluded from business measures. |
| OUT_OF_SCOPE_TICKET | Installation and billing tickets are excluded from Phase 1 measures. |
| AREA_UNALLOCATED | Blank area is mapped to Unallocated. |
| ISSUE_ALIAS_MAPPED | Approved issue spelling variations are standardised. |
| AREA_ALIAS_MAPPED | Approved area name variations are standardised. |
| STATE_NORMALISED | State capitalisation is standardised. |
| PLAN_ALIAS_MAPPED | Approved plan variations are standardised. |

Corrections and exclusions must remain traceable to the original source record. They must not be silently dropped.

---

## 5. Data Loading Process

1. Read one monthly source file per execution.
2. Identify the source month and filename.
3. Preserve the original raw source file.
4. Validate the source structure and ticket fields.
5. Apply approved standardisation rules.
6. Quarantine rejected rows with reason codes.
7. Load accepted records into DuckDB.
8. Record execution details in load_run_log.
9. Reconcile all source rows.
10. Prevent duplicate analytical records when the same month is loaded again.

The monthly files must be loadable in any order.

## 6. Business Rules

- A ticket belongs to the month in which it was created.
- The resolution clock runs 24 hours a day.
- Repeat tickets are assessed within seven days inclusive.
- Installation and billing tickets are excluded from Phase 1 measures.
- Blank area values are represented as Unallocated.
- TEST records are excluded from business measures.
- The same fault logged through two channels within one hour is treated as one ticket.
- Percentages are displayed to one decimal place.
- Customer names and phone numbers must not appear outside protected raw files.

## 7. Open Decisions Requiring Confirmation

1. Does the resolution clock stop at RESOLVED or CLOSED?
2. Which issue categories should be grouped as the same fault?
3. How should time spent in AWAITING CUSTOMER be measured?
4. How should incomplete seven-day repeat windows be handled?
5. Should area-wide outages count against the area team?
6. What is the approved handling of missing customer IDs and plans?
7. How should duplicate ticket IDs across channels be distinguished?

These decisions must be confirmed before dependent calculations are finalised.

## 8. Client Reporting Requirements

### Weekly Ticket Position

- Brought forward
- Created
- Resolved
- Pending
- Beyond time
- Remarks

### Monthly Service Report

- Tickets
- Percentage within time
- Repeat tickets
- Repeat rate
- First-time resolution percentage

Reports must support area-level analysis.

## 9. Data Protection

- Customer names and phone numbers must not appear in DuckDB analytical tables.
- Raw files must not be committed to Git.
- Customer IDs may be used for repeat-ticket analysis.
- Personal information must not appear in dashboards, logs, reports or screenshots.

## 10. Acceptance Criteria

- All 12 monthly files are accounted for.
- rows_read = rows_loaded + rows_set_aside.
- Repeated monthly loads do not create duplicate analytical tickets.
- Every rejected record has an identifiable reason code.
- Every correction and exclusion is traceable.
- Dashboard measures are reproducible using SQL.
- The pipeline can rebuild using one command.
- No customer name or phone number appears outside protected raw files.

## 11. Approval

| Reviewer | Responsibility | Status | Date |
|---|---|---|---|
| Prepared by | Warehouse design | Draft | Pending |
| Team Lead | Technical review | Pending | Pending |
| Mentor | Design review | Pending | Pending |
| Client Contact | Business approval | Pending | Pending |
