-- Daily summary by UTC date. Filter on hours = 24 to use complete days only.
select
    cast(hour_start_utc as date) as date_utc,
    count(*) as hours,
    avg(province_temp_c) as avg_temp_c,
    min(province_temp_c) as min_temp_c,
    max(province_temp_c) as max_temp_c,
    avg(ontario_demand_mw) as avg_demand_mw,
    max(ontario_demand_mw) as peak_demand_mw,
    sum(heating_degree_hours) / 24.0 as heating_degree_days,
    sum(cooling_degree_hours) / 24.0 as cooling_degree_days
from {{ ref('mart_demand_vs_temperature_hourly') }}
group by 1