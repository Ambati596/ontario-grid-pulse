"""Create small synthetic raw files in the same layout and format as the real sources."""
import json
import math
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

CITIES = ["toronto", "ottawa", "london", "windsor", "thunder_bay"]
START = datetime(2026, 1, 1)
DAYS = 5
BACKSLASHES = chr(92) * 2  # IESO description lines start with two backslashes


def make_ieso(root, extract_date="2026-01-06"):
    """Write a synthetic IESO snapshot: DAYS complete days plus one partial day."""
    rng = random.Random(1)
    folder = Path(root) / "ieso" / "demand" / f"extract_date={extract_date}"
    folder.mkdir(parents=True, exist_ok=True)
    lines = [
        f"{BACKSLASHES}Hourly Demand Report,,,",
        f"{BACKSLASHES}Created at {extract_date} 07:30:14,,,",
        f"{BACKSLASHES}For 2026,,,",
        "Date,Hour,Market Demand,Ontario Demand",
    ]
    for day in range(DAYS + 1):
        date_text = (START + timedelta(days=day)).strftime("%Y-%m-%d")
        hours = 24 if day < DAYS else 1
        for hour in range(1, hours + 1):
            wave = 3000 * math.sin(math.pi * (hour - 6) / 12)
            ontario = int(16000 + wave + rng.randint(-300, 300))
            lines.append(f"{date_text},{hour},{ontario + 2500},{ontario}")
    (folder / "PUB_Demand.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


def make_weather(root):
    """Write one synthetic weather file per city covering the same DAYS days."""
    rng = random.Random(2)
    start_date = START.strftime("%Y-%m-%d")
    end_date = (START + timedelta(days=DAYS - 1)).strftime("%Y-%m-%d")
    for offset, city in enumerate(CITIES):
        times, temps, humidity, wind = [], [], [], []
        for hour_index in range(DAYS * 24):
            moment = START + timedelta(hours=hour_index)
            wave = 5 * math.sin(math.pi * (moment.hour - 9) / 12)
            times.append(moment.strftime("%Y-%m-%dT%H:%M"))
            temps.append(round(-6 + wave - offset + rng.uniform(-1, 1), 1))
            humidity.append(rng.randint(60, 90))
            wind.append(round(rng.uniform(5, 25), 1))
        record = {
            "_extracted_at": datetime.now(timezone.utc).isoformat(),
            "_request": {"start_date": start_date, "end_date": end_date},
            "response": {
                "hourly": {
                    "time": times,
                    "temperature_2m": temps,
                    "relative_humidity_2m": humidity,
                    "wind_speed_10m": wind,
                }
            },
        }
        folder = Path(root) / "open_meteo" / city
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{start_date}_{end_date}.json").write_text(json.dumps(record), encoding="utf-8")


def make_all(root):
    make_ieso(root)
    make_weather(root)


if __name__ == "__main__":
    make_all(sys.argv[1] if len(sys.argv) > 1 else "tests/fixtures/raw")