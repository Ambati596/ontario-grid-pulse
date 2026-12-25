# Ontario Grid Pulse
![CI](https://github.com/Ambati596/ontario-grid-pulse/actions/workflows/ci.yml/badge.svg)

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

## Data quality checks

The pipeline checks its data at several stages. dbt runs all of these tests with `dbt test`.

**Built-in checks (declared in YAML)**
- Every demand hour and every weather city-and-hour appears once (`unique`) and is never empty (`not_null`).
- IESO hour numbers must be 1 to 24 (`accepted_values`), so a change of numbering would fail immediately.
- Every city in the weather data must have a weight in the `city_weights` seed (`relationships`).
- `fct_hourly_demand` has an enforced contract: if its columns or types change, the build fails.

**Custom checks (SQL files in `dbt_project/tests/`)**

| Check | What it catches | Threshold |
|---|---|---|
| Complete days have 24 hours | Days with missing hours (the newest day is excluded because it may be partial) | exactly 24 rows per day |
| No missing hours | Gaps between the first and last demand hour | 0 missing hours |
| Demand in a plausible range | Wrong units or parsing mistakes | Ontario demand 5,000 to 35,000 MW; market demand 5,000 to 45,000 MW |
| One weather row per city and hour | Duplicates after combining overlapping downloads | at most 1 row |
| Ontario temperature in a plausible range | Corrupt weather values | -50 to 50 °C |

**About the thresholds.** The ranges are deliberately wide. They exist to catch obviously wrong data, such as a value in the wrong unit, not to describe normal behaviour. In the 2026 data loaded so far (1 January to 28 November), Ontario demand ranged from 11,884 to 25,646 MW, market demand from 14,035 to 27,678 MW, and the Ontario-wide temperature from -25.2 to 35.5 °C. The bounds are my own assumptions, not official IESO limits, and can be tightened with more history.

**Pipeline health.** `mart_pipeline_health` records the last download date, last load time, row counts and snapshot counts for each source, so freshness can be monitored.

## Orchestration (Dagster)

The pipeline runs as five Dagster assets in two jobs:

| Job | Assets | Schedule (UTC) |
|---|---|---|
| `ingest_weather_job` | `weather_raw_files` → `open_meteo` (one day per partition) | 11:00 daily, loads the day 7 days earlier |
| `refresh_job` | `ieso_raw_snapshot` → `ieso_demand` → dbt models (`dbt build`) | 11:30 daily |

- **Daily partitions** for weather make backfills a single click, and re-running a day replaces that day's data, so row counts do not grow (idempotent).
- **Weather lag:** the Open-Meteo archive trails real time by about a week, so the schedule requests the day seven days back.
- **One step at a time:** DuckDB allows one writer, so jobs use Dagster's in-process executor.
- **Asset check** `ieso_complete_days_have_24_hours` flags incomplete days.
- **Failure alert:** a run-failure sensor reports failed runs (optional Slack webhook through the `SLACK_WEBHOOK_URL` environment variable, never committed).
- **Honest limitation:** schedules only fire while `dagster dev` is running. A hosted deployment (Docker on a server) is the next step.

### Run it locally

    $env:DAGSTER_HOME = (Resolve-Path .dagster_home).Path
    dagster dev

Open http://localhost:3000 and use **Lineage** to see the asset graph.

- **Relative paths broke under orchestration.** dbt worked from the terminal but failed in Dagster because
  the DuckDB path was relative and Dagster runs dbt from inside `dbt_project/`. Fixed by reading the
  project root from an environment variable (`GRID_PULSE_ROOT`) in `profiles.yml`.