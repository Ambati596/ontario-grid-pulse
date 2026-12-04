-- Every date except the newest (which may be partial) must have 24 hourly rows.
select
    demand_date_est,
    count(*) as hours
from {{ ref('stg_ieso_demand') }}
where demand_date_est < (select max(demand_date_est) from {{ ref('stg_ieso_demand') }})
group by demand_date_est
having count(*) <> 24