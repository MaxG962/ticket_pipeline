from pathlib import Path
import sys


def main() -> int:
    raw_dir = Path("data/raw")
    clean_dir = Path("data/clean")
    clean_dir.mkdir(parents=True, exist_ok=True)
    parquet_count = len(list(raw_dir.glob("*.parquet"))) if raw_dir.exists() else 0
    print(f"Pipeline stub ready: {parquet_count} raw parquet file(s) detected in {raw_dir}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
