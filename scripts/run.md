# Default: data/clean/civicpulse.duckdb
python scripts/check_load_summary.py

# Custom path (for example, an isolated test DB)
python scripts/check_load_summary.py --db-path /tmp/test_civicpulse.duckdb