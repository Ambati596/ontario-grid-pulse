"""Dagster definitions: assets, jobs, schedules, an asset check and a failure alert."""
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import duckdb
import requests
from dagster import (
    AssetCheckResult,
    AssetExecutionContext,
    AssetKey,
    AssetSelection,
    DailyPartitionsDefinition,
    DefaultSensorStatus,
    Definitions,
    MaterializeResult,
    MetadataValue,
    RunFailureSensorContext,
    RunRequest,
    ScheduleDefinition,
    ScheduleEvaluationContext,
    asset,
    asset_check,
    define_asset_job,
    in_process_executor,
    run_failure_sensor,
    schedule,
)
from dagster_dbt import DagsterDbtTranslator, DbtCliResource, DbtProject, dbt_assets

from extract.ieso_demand import extract_ieso_demand
from extract.open_meteo import extract_weather
from load.raw_loader import DB_PATH, connect, load_ieso_all, load_weather_day

DBT_DIR = Path("dbt_project").resolve()
os.environ.setdefault("GRID_PULSE_ROOT", str(DBT_DIR.parent))

dbt_project = DbtProject(project_dir=DBT_DIR)
dbt_project.prepare_if_dev()

weather_partitions = DailyPartitionsDefinition(start_date="2026-01-01")
LAG_DAYS = 7  # Open-Meteo's archive lags real time


@asset(partitions_def=weather_partitions, group_name="extract")
def weather_raw_files(context: AssetExecutionContext) -> MaterializeResult:
    """Download one day of weather for every city into data/raw/open_meteo."""
    day = context.partition_key
    paths = extract_weather(day, day)
    return MaterializeResult(metadata={"day": day, "files": len(paths)})


@asset(partitions_def=weather_partitions, deps=[weather_raw_files], group_name="load")
def open_meteo(context: AssetExecutionContext) -> MaterializeResult:
    """Load that day's raw files into raw.open_meteo (also the dbt source of the same name)."""
    con = connect()
    try:
        rows = load_weather_day(con, context.partition_key)
    finally:
        con.close()
    return MaterializeResult(metadata={"rows_loaded": rows})


@asset(group_name="extract")
def ieso_raw_snapshot() -> MaterializeResult:
    """Download today's IESO demand snapshot, checked against the source contract."""
    path = extract_ieso_demand()
    return MaterializeResult(metadata={"path": MetadataValue.path(str(path))})


@asset(deps=[ieso_raw_snapshot], group_name="load")
def ieso_demand() -> MaterializeResult:
    """Load every IESO snapshot into raw.ieso_demand (also the dbt source of the same name)."""
    con = connect()
    try:
        rows = load_ieso_all(con)
    finally:
        con.close()
    return MaterializeResult(metadata={"rows_loaded": rows})


@asset_check(asset=ieso_demand, description="Every complete day in the newest snapshot has 24 hourly rows")
def ieso_complete_days_have_24_hours() -> AssetCheckResult:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        bad = con.execute(
            """
            with latest as (
                select * from raw.ieso_demand
                where extract_date = (select max(extract_date) from raw.ieso_demand)
            ),
            per_day as (
                select demand_date, count(*) as hours from latest group by demand_date
            )
            select demand_date, hours
            from per_day
            where hours <> 24 and demand_date < (select max(demand_date) from per_day)
            """
        ).fetchall()
    finally:
        con.close()
    return AssetCheckResult(passed=len(bad) == 0, metadata={"days_with_wrong_row_count": len(bad)})


class GridPulseTranslator(DagsterDbtTranslator):
    """Make dbt sources point at our loader assets, so the graph is connected end to end."""

    def get_asset_key(self, dbt_resource_props):
        if dbt_resource_props["resource_type"] == "source":
            return AssetKey(dbt_resource_props["name"])
        return super().get_asset_key(dbt_resource_props)


@dbt_assets(manifest=dbt_project.manifest_path, dagster_dbt_translator=GridPulseTranslator())
def dbt_models(context: AssetExecutionContext, dbt: DbtCliResource):
    yield from dbt.cli(["build"], context=context).stream()


ingest_weather_job = define_asset_job(
    "ingest_weather_job",
    selection=AssetSelection.assets(weather_raw_files, open_meteo),
    partitions_def=weather_partitions,
    executor_def=in_process_executor,
)

refresh_job = define_asset_job(
    "refresh_job",
    selection=AssetSelection.assets(ieso_raw_snapshot, ieso_demand, dbt_models),
    executor_def=in_process_executor,
)


@schedule(job=ingest_weather_job, cron_schedule="0 11 * * *", execution_timezone="UTC")
def weather_schedule(context: ScheduleEvaluationContext):
    run_time = context.scheduled_execution_time or datetime.now(timezone.utc)
    day = (run_time.date() - timedelta(days=LAG_DAYS)).isoformat()
    return RunRequest(run_key=day, partition_key=day)


refresh_schedule = ScheduleDefinition(
    job=refresh_job, cron_schedule="30 11 * * *", execution_timezone="UTC"
)


@run_failure_sensor(default_status=DefaultSensorStatus.RUNNING)
def alert_on_failure(context: RunFailureSensorContext):
    message = (
        f"Pipeline run {context.dagster_run.run_id} of job {context.dagster_run.job_name} failed: "
        f"{context.failure_event.message}"
    )
    print(message)
    webhook = os.environ.get("SLACK_WEBHOOK_URL")
    if webhook:
        requests.post(webhook, json={"text": message}, timeout=10)


defs = Definitions(
    assets=[weather_raw_files, open_meteo, ieso_raw_snapshot, ieso_demand, dbt_models],
    asset_checks=[ieso_complete_days_have_24_hours],
    jobs=[ingest_weather_job, refresh_job],
    schedules=[weather_schedule, refresh_schedule],
    sensors=[alert_on_failure],
    resources={"dbt": DbtCliResource(project_dir=dbt_project)},
)