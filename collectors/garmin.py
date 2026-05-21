"""
collectors/garmin.py — сбор данных из Garmin Connect.

Использует неофициальную библиотеку garminconnect.
Garmin может потребовать 2FA — при первом запуске возможен
интерактивный ввод кода из приложения Garmin.
"""
import os
import json
import logging
from datetime import date, timedelta

import garminconnect
from dotenv import load_dotenv

from db.connection import execute, executemany

load_dotenv()
log = logging.getLogger(__name__)


def _client() -> garminconnect.Garmin:
    email = os.getenv("GARMIN_EMAIL")
    password = os.getenv("GARMIN_PASSWORD")
    if not email or not password:
        raise ValueError("Установите GARMIN_EMAIL и GARMIN_PASSWORD в .env")
    client = garminconnect.Garmin(email, password)
    client.login()
    return client


def sync_all(days: int = 30):
    log.info("Garmin: начинаем синхронизацию за %d дней", days)
    client = _client()
    end = date.today()
    start = end - timedelta(days=days)

    sync_daily_stats(client, start, end)
    sync_sleep(client, start, end)
    sync_workouts(client, start, end)
    sync_hrv(client, start, end)
    log.info("Garmin: синхронизация завершена")


# ─── Дневная статистика ───────────────────────────────────────

def sync_daily_stats(client, start: date, end: date):
    log.info("Garmin: daily stats %s → %s", start, end)
    current = start
    rows = []
    while current <= end:
        try:
            d = client.get_stats(current.isoformat())
            rows.append((
                current,
                d.get("totalSteps"),
                d.get("totalDistanceMeters"),
                d.get("activeKilocalories"),
                d.get("totalKilocalories"),
                d.get("floorsAscended"),
                d.get("averageStressLevel"),
                d.get("maxStressLevel"),
                d.get("restingHeartRate"),
                d.get("averageSpo2"),
                d.get("moderateIntensityMinutes", 0) + d.get("vigorousIntensityMinutes", 0) * 2,
                json.dumps(d),
            ))
        except Exception as e:
            log.warning("daily_stats %s: %s", current, e)
        current += timedelta(days=1)

    executemany(
        """
        INSERT INTO daily_stats
            (date, steps, distance_meters, active_calories, total_calories,
             floors_climbed, avg_stress, max_stress, rest_hr, avg_spo2,
             intensity_minutes, raw_json)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (date) DO UPDATE SET
            steps=EXCLUDED.steps, distance_meters=EXCLUDED.distance_meters,
            active_calories=EXCLUDED.active_calories, total_calories=EXCLUDED.total_calories,
            floors_climbed=EXCLUDED.floors_climbed, avg_stress=EXCLUDED.avg_stress,
            max_stress=EXCLUDED.max_stress, rest_hr=EXCLUDED.rest_hr,
            avg_spo2=EXCLUDED.avg_spo2, intensity_minutes=EXCLUDED.intensity_minutes,
            raw_json=EXCLUDED.raw_json
        """,
        rows,
    )
    log.info("Garmin: daily_stats сохранено %d строк", len(rows))


# ─── Сон ──────────────────────────────────────────────────────

def sync_sleep(client, start: date, end: date):
    log.info("Garmin: sleep %s → %s", start, end)
    current = start
    rows = []
    while current <= end:
        try:
            s = client.get_sleep_data(current.isoformat())
            sd = s.get("dailySleepDTO", {})
            rows.append((
                current,
                sd.get("sleepStartTimestampGMT"),
                sd.get("sleepEndTimestampGMT"),
                sd.get("sleepTimeSeconds"),
                sd.get("deepSleepSeconds"),
                sd.get("lightSleepSeconds"),
                sd.get("remSleepSeconds"),
                sd.get("awakeSleepSeconds"),
                sd.get("averageSpO2Value"),
                sd.get("averageRespirationValue"),
                sd.get("sleepScores", {}).get("overall", {}).get("value"),
                json.dumps(s),
            ))
        except Exception as e:
            log.warning("sleep %s: %s", current, e)
        current += timedelta(days=1)

    executemany(
        """
        INSERT INTO sleep
            (date, sleep_start, sleep_end, total_seconds, deep_seconds,
             light_seconds, rem_seconds, awake_seconds, avg_spo2,
             avg_respiration, sleep_score, raw_json)
        VALUES (%s, to_timestamp(%s/1000), to_timestamp(%s/1000),
                %s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (date) DO UPDATE SET
            sleep_start=EXCLUDED.sleep_start, sleep_end=EXCLUDED.sleep_end,
            total_seconds=EXCLUDED.total_seconds, deep_seconds=EXCLUDED.deep_seconds,
            light_seconds=EXCLUDED.light_seconds, rem_seconds=EXCLUDED.rem_seconds,
            awake_seconds=EXCLUDED.awake_seconds, avg_spo2=EXCLUDED.avg_spo2,
            avg_respiration=EXCLUDED.avg_respiration, sleep_score=EXCLUDED.sleep_score,
            raw_json=EXCLUDED.raw_json
        """,
        rows,
    )
    log.info("Garmin: sleep сохранено %d строк", len(rows))


# ─── Тренировки ───────────────────────────────────────────────

def sync_workouts(client, start: date, end: date):
    log.info("Garmin: workouts %s → %s", start, end)
    try:
        activities = client.get_activities_by_date(
            start.isoformat(), end.isoformat()
        )
    except Exception as e:
        log.error("workouts: %s", e)
        return

    rows = []
    for a in activities:
        pace = None
        if a.get("averageSpeed") and a["averageSpeed"] > 0:
            pace = 1000 / a["averageSpeed"]
        rows.append((
            a.get("activityId"),
            a.get("startTimeLocal"),
            a.get("activityType", {}).get("typeKey"),
            a.get("activityName"),
            a.get("duration"),
            a.get("distance"),
            a.get("calories"),
            a.get("averageHR"),
            a.get("maxHR"),
            pace,
            a.get("elevationGain"),
            json.dumps(a),
        ))

    executemany(
        """
        INSERT INTO workouts
            (activity_id, start_time, activity_type, name, duration_seconds,
             distance_meters, calories, avg_hr, max_hr, avg_pace_sec_per_km,
             elevation_gain, raw_json)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (activity_id) DO UPDATE SET
            activity_type=EXCLUDED.activity_type, name=EXCLUDED.name,
            duration_seconds=EXCLUDED.duration_seconds, distance_meters=EXCLUDED.distance_meters,
            calories=EXCLUDED.calories, avg_hr=EXCLUDED.avg_hr, max_hr=EXCLUDED.max_hr,
            avg_pace_sec_per_km=EXCLUDED.avg_pace_sec_per_km,
            elevation_gain=EXCLUDED.elevation_gain, raw_json=EXCLUDED.raw_json
        """,
        rows,
    )
    log.info("Garmin: workouts сохранено %d строк", len(rows))


# ─── HRV ──────────────────────────────────────────────────────

def sync_hrv(client, start: date, end: date):
    log.info("Garmin: HRV %s → %s", start, end)
    current = start
    rows = []
    while current <= end:
        try:
            h = client.get_hrv_data(current.isoformat())
            summary = h.get("hrvSummary", {})
            rows.append((
                current,
                summary.get("weeklyAvg"),
                summary.get("lastNight"),
                summary.get("lastNight5MinHigh"),
                summary.get("baseline", {}).get("lowUpper"),
                summary.get("baseline", {}).get("balancedLow"),
                summary.get("status"),
                json.dumps(h),
            ))
        except Exception as e:
            log.warning("hrv %s: %s", current, e)
        current += timedelta(days=1)

    executemany(
        """
        INSERT INTO hrv
            (date, weekly_avg, last_night_avg, last_night_5min_high,
             baseline_low, baseline_high, status, raw_json)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (date) DO UPDATE SET
            weekly_avg=EXCLUDED.weekly_avg, last_night_avg=EXCLUDED.last_night_avg,
            last_night_5min_high=EXCLUDED.last_night_5min_high,
            baseline_low=EXCLUDED.baseline_low, baseline_high=EXCLUDED.baseline_high,
            status=EXCLUDED.status, raw_json=EXCLUDED.raw_json
        """,
        rows,
    )
    log.info("Garmin: hrv сохранено %d строк", len(rows))
