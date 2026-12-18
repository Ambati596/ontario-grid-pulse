"""Load raw files into the DuckDB raw schema. Safe to re-run: each load replaces its own partition."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd

from extract.contracts import (
    IESO_DEMAND_COLUMNS,
    IESO_DEMAND_HEADER_LINES,
    SchemaDriftError,
)

DB_PATH = Path("warehouse/grid_pulse.duckdb")
RAW_ROOT = Path("data/raw")

DDL = [
    "create schema if not exists raw",
    """
    create table if not exists raw.ieso_demand (
        demand_date varchar,
        hour_ending integer,
        market_demand_mw integer,
        ontario_demand_mw integer,
        extract_date date,
        source_file varchar,
        loaded_at timestamp
    )
    """,
    """
    create table if not exists raw.open_meteo (
        city varchar,
        time_utc varchar,
        temperature_2m_c double,
        relative_humidity_pct double,
        wind_speed_10m_kmh double,
        request_start date,
        request_end date,
        extracted_at timestamp,
        source_file varchar,
        loaded_at timestamp
    )
    """,
]

IESO_RENAMES = {
    "Date": "demand_date",
    "Hour": "hour_ending",
    "Market Demand": "market_demand_mw",
    "Ontario Demand": "ontario_demand_mw",
}
IESO_COLUMNS = [
    "demand_date", "hour_ending", "market_demand_mw", "ontario_demand_mw",
    "extract_date", "source_file", "loaded_at",
]
WEATHER_COLUMNS = [
    "city", "time_utc", "temperature_2m_c", "relative_humidity_pct", "wind_speed_10m_kmh",
    "request_start", "request_end", "extracted_at", "source_file", "loaded_at",
]


def connect(db_path=DB_PATH):
    """Open the warehouse file (creating it if needed) with the raw tables in place."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    for statement in DDL:
        con.execute(statement)
    return con


def _now_utc():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _replace_partition(con, table, delete_sql, delete_params, df, columns):
    """Delete one partition and insert its new rows inside a single transaction."""
    column_list = ", ".join(columns)
    con.execute("begin")
    try:
        con.execute(delete_sql, delete_params)
        con.register("batch", df[columns])
        con.execute(f"insert into {table} ({column_list}) select {column_list} from batch")
        con.unregister("batch")
        con.execute("commit")
    except Exception:
        con.execute("rollback")
        raise


def load_ieso_snapshot(con, snapshot_dir):
    """Load one IESO snapshot folder (extract_date=YYYY-MM-DD)."""
    snapshot_dir = Path(snapshot_dir)
    extract_date = snapshot_dir.name.split("=", 1)[1]
    csv_path = snapshot_dir / "PUB_Demand.csv"

    df = pd.read_csv(csv_path, skiprows=IESO_DEMAND_HEADER_LINES)
    if list(df.columns) != IESO_DEMAND_COLUMNS:
        raise SchemaDriftError(
            f"{csv_path}: expected {IESO_DEMAND_COLUMNS}, found {list(df.columns)}"
        )
    df = df.rename(columns=IESO_RENAMES)
    df["extract_date"] = pd.to_datetime(extract_date).date()
    df["source_file"] = str(csv_path)
    df["loaded_at"] = _now_utc()

    _replace_partition(
        con,
        "raw.ieso_demand",
        "delete from raw.ieso_demand where extract_date = cast(? as date)",
        [extract_date],
        df,
        IESO_COLUMNS,
    )
    return len(df)


def load_weather_file(con, json_path):
    """Load one Open-Meteo file (one city, one date range)."""
    json_path = Path(json_path)
    city = json_path.parent.name
    record = json.loads(json_path.read_text(encoding="utf-8"))
    hourly = record["response"]["hourly"]
    request = record["_request"]

    df = pd.DataFrame(
        {
            "time_utc": hourly["time"],
            "temperature_2m_c": hourly["temperature_2m"],
            "relative_humidity_pct": hourly["relative_humidity_2m"],
            "wind_speed_10m_kmh": hourly["wind_speed_10m"],
        }
    )
    df["city"] = city
    df["request_start"] = pd.to_datetime(request["start_date"]).date()
    df["request_end"] = pd.to_datetime(request["end_date"]).date()
    df["extracted_at"] = pd.to_datetime(record["_extracted_at"]).tz_convert("UTC").tz_localize(None)
    df["source_file"] = str(json_path)
    df["loaded_at"] = _now_utc()

    _replace_partition(
        con,
        "raw.open_meteo",
        "delete from raw.open_meteo where city = ? "
        "and request_start = cast(? as date) and request_end = cast(? as date)",
        [city, request["start_date"], request["end_date"]],
        df,
        WEATHER_COLUMNS,
    )
    return len(df)


def load_weather_day(con, day, raw_root=RAW_ROOT):
    """Load the files of one single-day request (used by Dagster partitions)."""
    total = 0
    for json_path in sorted((Path(raw_root) / "open_meteo").glob(f"*/{day}_{day}.json")):
        total += load_weather_file(con, json_path)
    return total

def load_ieso_all(con, raw_root=RAW_ROOT):
    """Load every IESO snapshot under the raw root."""
    total = 0
    for snapshot in sorted((Path(raw_root) / "ieso" / "demand").glob("extract_date=*")):
        total += load_ieso_snapshot(con, snapshot)
    return total

def load_all(con, raw_root=RAW_ROOT):
    """Load every snapshot and weather file under the raw root."""
    raw_root = Path(raw_root)
    counts = {"ieso_rows": 0, "weather_rows": 0}
    for snapshot in sorted((raw_root / "ieso" / "demand").glob("extract_date=*")):
        counts["ieso_rows"] += load_ieso_snapshot(con, snapshot)
    for json_path in sorted((raw_root / "open_meteo").glob("*/*.json")):
        counts["weather_rows"] += load_weather_file(con, json_path)
    return counts


def main():
    parser = argparse.ArgumentParser(description="Load raw files into DuckDB")
    parser.add_argument("--raw-root", default=str(RAW_ROOT))
    parser.add_argument("--db", default=str(DB_PATH))
    args = parser.parse_args()
    con = connect(args.db)
    print(load_all(con, args.raw_root))
    con.close()


if __name__ == "__main__":
    main()