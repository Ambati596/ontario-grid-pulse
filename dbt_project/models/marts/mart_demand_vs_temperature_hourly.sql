-- One row per hour where both demand and weather exist.
select
    demand.hour_start_utc,
    demand.ontario_demand_mw,
    demand.market_demand_mw,
    weather.province_temp_c,
    weather.province_humidity_pct,
    weather.province_wind_kmh,
    weather.cities_reporting,
    greatest({{ var('degree_base_c') }} - weather.province_temp_c, 0) as heating_degree_hours,
    greatest(weather.province_temp_c - {{ var('degree_base_c') }}, 0) as cooling_degree_hours
from {{ ref('fct_hourly_demand') }} as demand
inner join {{ ref('int_weather_province_hourly') }} as weather
    on demand.hour_start_utc = weather.hour_start_utc