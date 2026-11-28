"""Download hourly weather for Ontario cities from Open-Meteo and save raw JSON files."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from extract.http import get_with_retries

API_URL = "https://archive-api.open-meteo.com/v1/archive"
RAW_DIR = Path("data/raw/open_meteo")
HOURLY = "temperature_2m,relative_humidity_2m,wind_speed_10m"

CITIES = {
    "toronto": (43.65, -79.38),
    "ottawa": (45.42, -75.70),
    "london": (42.98, -81.25),
    "windsor": (42.31, -83.04),
    "thunder_bay": (48.38, -89.25),
}


def fetch_weather(latitude, longitude, start_date, end_date):
    """Call the API once and return (parameters used, response data)."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": HOURLY,
        "timezone": "UTC",
    }
    response = get_with_retries(API_URL, params=params)
    return params, response.json()


def save_raw(city, params, payload, raw_dir=RAW_DIR):
    """Save the response untouched, plus a little metadata, and return the file path."""
    folder = Path(raw_dir) / city
    folder.mkdir(parents=True, exist_ok=True)
    file_path = folder / f"{params['start_date']}_{params['end_date']}.json"
    record = {
        "_extracted_at": datetime.now(timezone.utc).isoformat(),
        "_request": params,
        "response": payload,
    }
    file_path.write_text(json.dumps(record), encoding="utf-8")
    return file_path


def extract_weather(start_date, end_date, raw_dir=RAW_DIR, cities=CITIES):
    """Download every city for a date range. Rerunning a range overwrites the same files."""
    paths = []
    for city, (latitude, longitude) in cities.items():
        params, payload = fetch_weather(latitude, longitude, start_date, end_date)
        path = save_raw(city, params, payload, raw_dir)
        print(f"{city}: saved {path}")
        paths.append(path)
    return paths


def main():
    parser = argparse.ArgumentParser(description="Download Open-Meteo weather")
    parser.add_argument("--start", required=True, help="first day, YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="last day, YYYY-MM-DD")
    args = parser.parse_args()
    extract_weather(args.start, args.end)


if __name__ == "__main__":
    main()