
import duckdb

connection = duckdb.connect(
    "data/tarang.duckdb",
    read_only=True
)

total_records = connection.execute(
    "SELECT COUNT(*) FROM raw_tickets"
).fetchone()[0]

successful_runs = connection.execute(
    """
    SELECT COUNT(*)
    FROM load_run_log
    WHERE status = 'SUCCESS'
    """
).fetchone()[0]

total_rejected = connection.execute(
    "SELECT COUNT(*) FROM ticket_rejects"
).fetchone()[0]

print("Total records processed:", total_records)
print("Total successful monthly runs:", successful_runs)
print("Total rows set aside:", total_rejected)

connection.close()
