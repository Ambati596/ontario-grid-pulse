select *
from {{ ref('int_weather_province_hourly') }}
where province_temp_c not between -50 and 50