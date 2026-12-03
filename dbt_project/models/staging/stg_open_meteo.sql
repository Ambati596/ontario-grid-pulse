-- One row per city per hour. If a period was downloaded twice, the newest download wins.
with source as (

    select * from {{ source('raw', 'open_meteo') }}

),

latest as (

    select *
    from source
    qualify row_number() over (
        partition by city, time_utc
        order by extracted_at desc
    ) = 1

)

select
    city,
    cast(time_utc as timestamp) as hour_start_utc,
    temperature_2m_c,
    relative_humidity_pct,
    wind_speed_10m_kmh
from latest