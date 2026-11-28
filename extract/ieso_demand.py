"""Download the IESO hourly demand file and save it untouched as a dated snapshot."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from extract.contracts import SchemaDriftError, check_ieso_demand
from extract.http import get_with_retries

URL = "https://reports-public.ieso.ca/public/Demand/PUB_Demand.csv"
RAW_DIR = Path("data/raw/ieso/demand")
REJECTED_DIR = Path("data/rejected/ieso/demand")


def extract_ieso_demand(extract_date=None, raw_dir=RAW_DIR, url=URL, rejected_dir=REJECTED_DIR):
    """Download the file, check it against the contract, and save it as a snapshot."""
    now = datetime.now(timezone.utc)
    extract_date = extract_date or now.date().isoformat()

    response = get_with_retries(url)
    content = response.content

    try:
        check_ieso_demand(content.decode("utf-8", errors="replace"))
    except SchemaDriftError:
        rejected_dir = Path(rejected_dir)
        rejected_dir.mkdir(parents=True, exist_ok=True)
        rejected_path = rejected_dir / f"PUB_Demand_{now.strftime('%Y%m%dT%H%M%SZ')}.csv"
        rejected_path.write_bytes(content)
        print(f"File failed the contract check and was moved to {rejected_path}")
        raise

    folder = Path(raw_dir) / f"extract_date={extract_date}"
    folder.mkdir(parents=True, exist_ok=True)
    data_path = folder / "PUB_Demand.csv"
    data_path.write_bytes(content)

    meta = {
        "url": url,
        "extract_date": extract_date,
        "extracted_at": now.isoformat(),
        "bytes": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
    }
    (folder / "_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return data_path


def main():
    path = extract_ieso_demand()
    print(f"Saved {path}")


if __name__ == "__main__":
    main()