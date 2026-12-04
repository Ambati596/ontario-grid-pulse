with hours as (

    select hour_start_utc
    from generate_series(
        timestamp '2019-01-01 00:00:00',
        timestamp '2027-12-31 23:00:00',
        interval 1 hour
    ) as t(hour_start_utc)

)

select
    hour_start_utc,
    cast(hour_start_utc as date) as date_utc,
    extract(hour from hour_start_utc) as hour_of_day_utc,
    isodow(hour_start_utc) as iso_day_of_week,
    month(hour_start_utc) as month_utc,
    year(hour_start_utc) as year_utc
from hours