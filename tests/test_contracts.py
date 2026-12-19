import pytest

from extract.contracts import SchemaDriftError, check_ieso_demand, check_open_meteo
from tests.make_fixtures import make_ieso


def fixture_text(tmp_path):
    folder = make_ieso(tmp_path)
    return (folder / "PUB_Demand.csv").read_text(encoding="utf-8")


def test_valid_file_passes(tmp_path):
    check_ieso_demand(fixture_text(tmp_path))


def test_renamed_column_fails_loudly(tmp_path):
    text = fixture_text(tmp_path).replace("Ontario Demand", "Ontario Load")
    with pytest.raises(SchemaDriftError):
        check_ieso_demand(text)


def test_extra_description_line_fails(tmp_path):
    text = "An extra line,,,\n" + fixture_text(tmp_path)
    with pytest.raises(SchemaDriftError):
        check_ieso_demand(text)


def test_truncated_file_fails(tmp_path):
    text = "\n".join(fixture_text(tmp_path).splitlines()[:3])
    with pytest.raises(SchemaDriftError):
        check_ieso_demand(text)


def good_payload(hours=48):
    return {
        "hourly": {
            "time": ["t"] * hours,
            "temperature_2m": [1.0] * hours,
            "relative_humidity_2m": [50] * hours,
            "wind_speed_10m": [5.0] * hours,
        },
        "hourly_units": {
            "time": "iso8601",
            "temperature_2m": "°C",
            "relative_humidity_2m": "%",
            "wind_speed_10m": "km/h",
        },
    }


def test_open_meteo_valid_response_passes():
    check_open_meteo(good_payload(), "2026-01-01", "2026-01-02")


def test_open_meteo_missing_variable_fails():
    payload = good_payload()
    payload["hourly"].pop("wind_speed_10m")
    with pytest.raises(SchemaDriftError):
        check_open_meteo(payload, "2026-01-01", "2026-01-02")


def test_open_meteo_wrong_hour_count_fails():
    with pytest.raises(SchemaDriftError):
        check_open_meteo(good_payload(hours=47), "2026-01-01", "2026-01-02")


def test_open_meteo_unit_change_fails():
    payload = good_payload()
    payload["hourly_units"]["wind_speed_10m"] = "m/s"
    with pytest.raises(SchemaDriftError):
        check_open_meteo(payload, "2026-01-01", "2026-01-02")