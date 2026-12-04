select
    hour_start_utc,
    demand_date_est,
    hour_ending,
    ontario_demand_mw,
    market_demand_mw,
    market_demand_mw - ontario_demand_mw as market_minus_ontario_mw,
    last_extract_date
from {{ ref('stg_ieso_demand') }}