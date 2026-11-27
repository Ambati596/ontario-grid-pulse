# Source contract: Open-Meteo historical weather API

- Provider: Open-Meteo
- Endpoint: https://archive-api.open-meteo.com/v1/archive
- Access: public, no key (free for non-commercial use; check current terms)
- Format: JSON
- Request: latitude, longitude, start_date, end_date, hourly variables, timezone=UTC
- Variables used: temperature_2m (°C), relative_humidity_2m (%), wind_speed_10m (km/h)
- Shape: hourly lists named in `hourly`, equal length; `time` in ISO format, UTC
- Rows per request: 24 per day (720 for September)
- Cities: toronto, ottawa, london, windsor, thunder_bay (coordinates in extract/open_meteo.py)
- Lag: recent days may be missing or revised; request periods at least a week in the past
- Terms of use: to check
- Verified on: 2026-11-26