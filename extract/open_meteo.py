"""Download hourly weather for Ontario cities from Open-Meteo and save raw JSON files."""
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

API_URL = "https://archive-api.open-meteo.com/v1/archive"
RAW_DIR = Path("data/raw/open_meteo")

CITIES = {
    "toronto": (43.65, -79.38),
    "ottawa": (45.42, -75.70),
    "london": (42.98, -81.25),
    "windsor": (42.31, -83.04),
    "thunder_bay": (48.38, -89.25),
}


def fetch_weather(latitude, longitude, start_date, end_date, retries=3):
    """Call the API and return (parameters used, response data). Retry on failure."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
        "timezone": "UTC",
    }
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(API_URL, params=params, timeout=30)
            response.raise_for_status()
            return params, response.json()
        except requests.RequestException as error:
            print(f"Attempt {attempt} of {retries} failed: {error}")
            if attempt == retries:
                raise
            time.sleep(2 ** attempt)


def save_raw(city, params, payload):
    """Save the response untouched, plus a little metadata, and return the file path."""
    folder = RAW_DIR / city
    folder.mkdir(parents=True, exist_ok=True)
    file_path = folder / f"{params['start_date']}_{params['end_date']}.json"
    record = {
        "_extracted_at": datetime.now(timezone.utc).isoformat(),
        "_request": params,
        "response": payload,
    }
    file_path.write_text(json.dumps(record), encoding="utf-8")
    return file_path


def main():
    start_date = "2026-09-01"
    end_date = "2026-09-30"
    for city, (latitude, longitude) in CITIES.items():
        params, payload = fetch_weather(latitude, longitude, start_date, end_date)
        path = save_raw(city, params, payload)
        print(f"{city}: saved {path}")


if __name__ == "__main__":
    main()