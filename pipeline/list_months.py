from pathlib import Path
import re
import sys


def extract_month_key(file_path: Path) -> str:
    match = re.search(r"(\d{4})[_-](\d{2})", file_path.stem)
    if match:
        return f"{match.group(1)}-{match.group(2)}"
    return file_path.stem


def discover_files(raw_dir: Path = Path("data/raw"), reverse: bool = False) -> list[Path]:
    if not raw_dir.exists():
        return []
    files = [
        f for f in raw_dir.iterdir()
        if f.is_file()
        and f.suffix.lower() in {".csv", ".parquet"}
        and "target" not in f.stem.lower()
    ]
    files_sorted = sorted(files, key=lambda p: (extract_month_key(p), p.name))
    return list(reversed(files_sorted)) if reverse else files_sorted


def main() -> int:
    reverse = "--reverse" in sys.argv
    raw_dir = Path("data/raw")
    files = discover_files(raw_dir=raw_dir, reverse=reverse)
    print(f"Found {len(files)} monthly file(s) in {raw_dir} (reverse={reverse}):")
    for idx, f in enumerate(files, start=1):
        print(f"  {idx:2d}. {extract_month_key(f)} -> {f.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())