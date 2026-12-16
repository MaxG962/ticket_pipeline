
CREATE TABLE IF NOT EXISTS raw_tickets (
    ticket_id VARCHAR,
    created_raw VARCHAR,
    closed_raw VARCHAR,
    issue_raw VARCHAR,
    area_raw VARCHAR,
    state_raw VARCHAR,
    via VARCHAR,
    cust_id VARCHAR,
    plan_raw VARCHAR,
    source_file VARCHAR,
    source_row_number INTEGER,
    load_run_id VARCHAR
);

CREATE TABLE IF NOT EXISTS ticket_rejects (
    reject_id BIGINT,
    load_run_id VARCHAR,
    source_file VARCHAR,
    source_row_number INTEGER,
    ticket_id VARCHAR,
    reason_code VARCHAR,
    reason_detail VARCHAR,
    rejected_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS load_run_log (
    load_run_id VARCHAR PRIMARY KEY,
    source_file VARCHAR,
    source_month DATE,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    rows_read BIGINT,
    rows_loaded BIGINT,
    rows_set_aside BIGINT,
    status VARCHAR,
    duration_seconds DOUBLE
);
