-- Wide, defensible bounds (observed 2026 range was roughly 12,000 to 28,000 MW).
select *
from {{ ref('fct_hourly_demand') }}
where ontario_demand_mw not between 5000 and 35000
   or market_demand_mw not between 5000 and 45000