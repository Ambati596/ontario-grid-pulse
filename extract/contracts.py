"""Expected shape of each source file. Change these only when a source contract changes."""
from datetime import date

IESO_DEMAND_HEADER_LINES = 3
IESO_DEMAND_COLUMNS = ["Date", "Hour", "Market Demand", "Ontario Demand"]


class SchemaDriftError(Exception):
    """Raised when a downloaded file does not match its source contract."""


def check_ieso_demand(text):
    """Validate the raw CSV text of the IESO demand file."""
    lines = text.splitlines()
    header_index = IESO_DEMAND_HEADER_LINES
    if len(lines) < header_index + 2:
        raise SchemaDriftError(f"IESO demand file is too short: {len(lines)} lines")

    found = [name.strip() for name in lines[header_index].split(",")]
    if found != IESO_DEMAND_COLUMNS:
        raise SchemaDriftError(
            f"IESO demand header changed. Expected {IESO_DEMAND_COLUMNS} "
            f"on line {header_index + 1}, found {found}"
        )

    first_row = lines[header_index + 1].split(",")
    if len(first_row) != len(IESO_DEMAND_COLUMNS):
        raise SchemaDriftError(
            f"First data row has {len(first_row)} fields, expected {len(IESO_DEMAND_COLUMNS)}"
        )
        
        
OPEN_METEO_UNITS = {
    "temperature_2m": "\u00b0C",
    "relative_humidity_2m": "%",
    "wind_speed_10m": "km/h",
}


def check_open_meteo(payload, start_date, end_date):
    """Stop loudly if the Open-Meteo response is not what we expect."""
    hourly = payload.get("hourly", {})
    units = payload.get("hourly_units", {})
    days = (date.fromisoformat(end_date) - date.fromisoformat(start_date)).days + 1
    expected_hours = days * 24

    for name, unit in OPEN_METEO_UNITS.items():
        if name not in hourly:
            raise SchemaDriftError(f"Open-Meteo is missing variable: {name}")
        if units.get(name) != unit:
            raise SchemaDriftError(
                f"Open-Meteo unit changed for {name}: {units.get(name)!r}, expected {unit!r}"
            )
        if len(hourly[name]) != expected_hours:
            raise SchemaDriftError(
                f"Open-Meteo {name} has {len(hourly[name])} hours, expected {expected_hours}"
            )

    if len(hourly.get("time", [])) != expected_hours:
        raise SchemaDriftError("Open-Meteo time list has the wrong number of hours")