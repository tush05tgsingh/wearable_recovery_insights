"""Load Fitbit raw JSON exports into DailyMetrics."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path

from app.db import init_db, sessionLocal
from app.models import DailyMetrics

RAW_DIR = Path(__file__).resolve().parents[1] / "app" / "raw"
DEFAULT_SLEEP_NEEDED_MINUTES = 480


def _parse_fitbit_date(raw: dict) -> date:
    return date(raw["year"], raw["month"], raw["day"])


def _stage_minutes(stages_summary: list[dict], stage_type: str) -> int | None:
    for stage in stages_summary:
        if stage.get("type") == stage_type:
            return int(stage["minutes"])
    return None


def _fitbit_sleep_score(sleep_minutes: int | None) -> int | None:
    if sleep_minutes is None:
        return None
    raw_score = 55 + (sleep_minutes / DEFAULT_SLEEP_NEEDED_MINUTES) * 40
    return int(min(100, max(0, raw_score)))


def load_raw_json() -> tuple[dict, dict, dict]:
    with open(RAW_DIR / "hrv.json") as file:
        hrv_data = json.load(file)
    with open(RAW_DIR / "rhr.json") as file:
        rhr_data = json.load(file)
    with open(RAW_DIR / "sleep.json") as file:
        sleep_data = json.load(file)
    return hrv_data, rhr_data, sleep_data


def parse_hrv(hrv_data: dict) -> dict[date, float]:
    by_date: dict[date, float] = {}
    for point in hrv_data.get("dataPoints", []):
        daily = point["dailyHeartRateVariability"]
        d = _parse_fitbit_date(daily["date"])
        by_date[d] = float(daily["averageHeartRateVariabilityMilliseconds"])
    return by_date


def parse_rhr(rhr_data: dict) -> dict[date, int]:
    by_date: dict[date, int] = {}
    for point in rhr_data.get("dataPoints", []):
        daily = point["dailyRestingHeartRate"]
        d = _parse_fitbit_date(daily["date"])
        by_date[d] = int(daily["beatsPerMinute"])
    return by_date


def parse_sleep(sleep_data: dict) -> dict[date, dict]:
    by_date: dict[date, dict] = {}
    for point in sleep_data.get("dataPoints", []):
        sleep = point["sleep"]
        end_time = sleep["interval"]["endTime"]
        d = date.fromisoformat(end_time[:10])
        summary = sleep.get("summary", {})
        stages_summary = summary.get("stagesSummary", [])

        by_date[d] = {
            "sleep_minutes": int(summary["minutesAsleep"]) if summary.get("minutesAsleep") else None,
            "sleep_deep_minutes": _stage_minutes(stages_summary, "DEEP"),
            "sleep_rem_minutes": _stage_minutes(stages_summary, "REM"),
        }
    return by_date


def build_daily_metrics(
    hrv_by_date: dict[date, float],
    rhr_by_date: dict[date, int],
    sleep_by_date: dict[date, dict],
) -> list[DailyMetrics]:
    all_dates = sorted(set(hrv_by_date) | set(rhr_by_date) | set(sleep_by_date))
    rows: list[DailyMetrics] = []

    for d in all_dates:
        sleep = sleep_by_date.get(d, {})
        sleep_minutes = sleep.get("sleep_minutes")
        rows.append(
            DailyMetrics(
                date=d,
                hrv_rmssd_ms=hrv_by_date.get(d),
                resting_hr=rhr_by_date.get(d),
                sleep_minutes=sleep_minutes,
                sleep_needed_minutes=DEFAULT_SLEEP_NEEDED_MINUTES,
                sleep_deep_minutes=sleep.get("sleep_deep_minutes"),
                sleep_rem_minutes=sleep.get("sleep_rem_minutes"),
                fitbit_sleep_score=_fitbit_sleep_score(sleep_minutes),
                created_at=datetime.now(timezone.utc),
            )
        )

    return rows


def upsert_daily_metrics(rows: list[DailyMetrics]) -> tuple[int, int]:
    inserted = 0
    updated = 0

    with sessionLocal() as session:
        for row in rows:
            existing = session.query(DailyMetrics).filter_by(date=row.date).one_or_none()
            if existing is None:
                session.add(row)
                inserted += 1
                continue

            existing.hrv_rmssd_ms = row.hrv_rmssd_ms
            existing.resting_hr = row.resting_hr
            existing.sleep_minutes = row.sleep_minutes
            existing.sleep_needed_minutes = row.sleep_needed_minutes
            existing.sleep_deep_minutes = row.sleep_deep_minutes
            existing.sleep_rem_minutes = row.sleep_rem_minutes
            existing.fitbit_sleep_score = row.fitbit_sleep_score
            updated += 1

        session.commit()

    return inserted, updated


def add_to_db(replace: bool = False) -> None:
    init_db()
    hrv_data, rhr_data, sleep_data = load_raw_json()

    hrv_by_date = parse_hrv(hrv_data)
    rhr_by_date = parse_rhr(rhr_data)
    sleep_by_date = parse_sleep(sleep_data)
    rows = build_daily_metrics(hrv_by_date, rhr_by_date, sleep_by_date)

    if replace:
        with sessionLocal() as session:
            session.query(DailyMetrics).delete()
            session.commit()

    inserted, updated = upsert_daily_metrics(rows)
    print(
        f"Loaded {len(rows)} days from raw Fitbit exports "
        f"({inserted} inserted, {updated} updated)."
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Load Fitbit raw JSON into DailyMetrics")
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Delete existing DailyMetrics rows before loading",
    )
    args = parser.parse_args()
    add_to_db(replace=args.replace)
