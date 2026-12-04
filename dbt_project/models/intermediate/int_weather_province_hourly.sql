-- One Ontario-wide weather row per hour: a weighted average over the cities that reported.
with weather as (

    select * from {{ ref('stg_open_meteo') }}
    where temperature_2m_c is not null

),

weights as (

    select city, weight from {{ ref('city_weights') }}

),

joined as (

    select
        weather.hour_start_utc,
        weather.temperature_2m_c,
        weather.relative_humidity_pct,
        weather.wind_speed_10m_kmh,
        weights.weight
    from weather
    inner join weights on weather.city = weights.city

)

select
    hour_start_utc,
    sum(temperature_2m_c * weight) / sum(weight) as province_temp_c,
    sum(relative_humidity_pct * weight) / sum(weight) as province_humidity_pct,
    sum(wind_speed_10m_kmh * weight) / sum(weight) as province_wind_kmh,
    count(*) as cities_reporting
from joined
group by hour_start_utc