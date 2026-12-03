-- One row per demand hour. IESO revises recent hours, so the newest download wins.
with source as (

    select * from {{ source('raw', 'ieso_demand') }}

),

latest as (

    select *
    from source
    qualify row_number() over (
        partition by demand_date, hour_ending
        order by extract_date desc
    ) = 1

)

select
    cast(demand_date as date) as demand_date_est,
    hour_ending,
    -- IESO hours are hour ending in fixed EST (UTC-5).
    -- Hour 1 covers 00:00 to 01:00 EST, so it starts at 05:00 UTC.
    cast(demand_date as timestamp) + interval 5 hour + to_hours(hour_ending - 1) as hour_start_utc,
    market_demand_mw,
    ontario_demand_mw,
    extract_date as last_extract_date
from latest