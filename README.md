# Ontario Grid Pulse
A data pipeline that combines Ontario electricity demand (IESO) with weather data (Open-Meteo) to study how temperature drives demand.

Status: in progress. Personal project built on public data.

Questions this project answers
How strongly does temperature drive hourly Ontario electricity demand?
What does a typical daily load profile look like by season?

## Limitations and assumptions

This project studies how temperature relates to Ontario electricity demand. Please read these limits before drawing conclusions from the charts.

**1. Weather is a proxy, not a full picture of Ontario.**
IESO demand covers the whole province. Weather data comes from five cities only: Toronto, Ottawa, London, Windsor and Thunder Bay. They were chosen to cover the centre, east, southwest and northwest of the province. Other places, such as Hamilton, Niagara, Sudbury and Kingston, are not included. Southern Ontario weather tends to move together, so five cities give a reasonable single temperature series, but it is an approximation.

**2. The city weights are illustrative placeholders.**
The five temperatures are combined into one Ontario-wide temperature using a weighted average (`dbt_project/seeds/city_weights.csv`). The weights (Toronto 0.50, Ottawa 0.15, London 0.10, Windsor 0.10, Thunder Bay 0.05) are my own estimates. They are not an official method and are not based on measured population or load shares. The SQL divides by the weights actually present, so they do not need to add up to 1.

**3. Temperature is not the only driver of demand.**
Demand also depends on the time of day, day of the week, holidays, and industrial activity. The relationship shown here is an association, not a full explanation or a forecast.

**4. Time conventions.**
IESO reports "Hour" as hour ending in fixed Eastern Standard Time (UTC-5, with no daylight saving). The pipeline converts every hour to UTC start time before joining. This was checked against IESO's published peak-demand hour.

**5. Recent data can change.**
IESO revises recent values, and the weather archive lags real time by about a week. The pipeline keeps the newest download of each hour, and the most recent days may be incomplete or later corrected.

### Possible improvements

- Add more cities (for example Hamilton and Sudbury) and compare the results.
- Replace the placeholder weights with population or regional load shares.
- Run a sensitivity check: change the weights or add a city, and see how much the temperature-to-demand relationship moves.
- Report a measure of fit (such as a correlation) next to the charts.