-- Every hour between the first and last demand hour must exist.
with bounds as (

    select min(hour_start_utc) as first_hour, max(hour_start_utc) as last_hour
    from {{ ref('fct_hourly_demand') }}

),

expected as (

    select unnest(generate_series(first_hour, last_hour, interval 1 hour)) as hour_start_utc
    from bounds

)

select expected.hour_start_utc
from expected
left join {{ ref('fct_hourly_demand') }} as demand
    on expected.hour_start_utc = demand.hour_start_utc
where demand.hour_start_utc is null