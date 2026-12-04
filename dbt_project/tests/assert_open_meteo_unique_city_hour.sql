select city, hour_start_utc, count(*) as copies
from {{ ref('stg_open_meteo') }}
group by city, hour_start_utc
having count(*) > 1