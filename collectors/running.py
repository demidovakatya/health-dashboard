"""
collectors/running.py — детальная синхронизация беговых тренировок из Garmin.

Дополнительно к основному garmin.py загружает:
- Лапы/интервалы с каденсом, длиной шага, типом нагрузки
- VO2max, лактатный порог, тренировочный эффект
- Зоны пульса
"""
import os
import json
import logging
from datetime import date, timedelta

from dotenv import load_dotenv
from db.connection import executemany, execute

load_dotenv()
log = logging.getLogger(__name__)

RUNNING_TYPES = {
    "running", "track_running", "trail_running", "treadmill_running",
    "ultra_run", "obstacle_run", "virtual_run",
}


def sync_all(client, days: int = 60):
    log.info("Running: синхронизация деталей за %d дней", days)
    end = date.today()
    start = end - timedelta(days=days)

    try:
        activities = client.get_activities_by_date(start.isoformat(), end.isoformat())
    except Exception as e:
        log.error("Running: не удалось получить список тренировок: %s", e)
        return

    running = [
        a for a in activities
        if (a.get("activityType", {}).get("typeKey", "")).lower() in RUNNING_TYPES
    ]
    log.info("Running: найдено %d беговых тренировок", len(running))

    for activity in running:
        activity_id = activity.get("activityId")
        if not activity_id:
            continue
        try:
            _sync_activity_details(client, activity_id, activity)
        except Exception as e:
            log.warning("Running: ошибка для activity %s: %s", activity_id, e)

    _sync_hr_zones(client)
    log.info("Running: синхронизация завершена")


def _sync_activity_details(client, activity_id: int, summary: dict):
    """Загружает лапы и детальную статистику одной тренировки."""
    # ── Детали тренировки ─────────────────────────────────────
    try:
        details = client.get_activity_details(activity_id)
    except Exception as e:
        log.warning("get_activity_details %s: %s", activity_id, e)
        details = {}

    # ── Лапы ─────────────────────────────────────────────────
    try:
        laps_data = client.get_activity_splits(activity_id)
        laps = laps_data.get("lapDTOs", []) or laps_data.get("laps", [])
    except Exception as e:
        log.warning("get_activity_splits %s: %s", activity_id, e)
        laps = []

    lap_rows = []
    for i, lap in enumerate(laps):
        duration = lap.get("duration") or lap.get("totalElapsedTime")
        distance = lap.get("distance") or lap.get("totalDistance")
        avg_speed = lap.get("averageSpeed") or lap.get("averageMovingSpeed")
        pace = (1000 / avg_speed) if avg_speed and avg_speed > 0 else None

        intensity = lap.get("intensity", "")
        lap_type_raw = lap.get("lapTrigger", "") or lap.get("event", "")

        lap_rows.append((
            activity_id, i,
            lap.get("startTimeLocal") or lap.get("startTime"),
            duration,
            distance,
            pace,
            lap.get("averageHR") or lap.get("averageHeartRate"),
            lap.get("maxHR") or lap.get("maxHeartRate"),
            lap.get("averageRunCadence") or lap.get("cadence"),
            _step_length(lap),
            intensity,
            _classify_lap_type(intensity, lap_type_raw),
            lap.get("elevationGain"),
            lap.get("elevationLoss"),
            json.dumps(lap),
        ))

    if lap_rows:
        executemany(
            """
            INSERT INTO running_laps
                (activity_id, lap_index, start_time, duration_seconds, distance_meters,
                 avg_pace_sec_per_km, avg_hr, max_hr, avg_cadence, avg_step_length_m,
                 intensity, lap_type, elevation_gain, elevation_loss, raw_json)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (activity_id, lap_index) DO UPDATE SET
                avg_pace_sec_per_km=EXCLUDED.avg_pace_sec_per_km,
                avg_hr=EXCLUDED.avg_hr, max_hr=EXCLUDED.max_hr,
                avg_cadence=EXCLUDED.avg_cadence,
                avg_step_length_m=EXCLUDED.avg_step_length_m,
                intensity=EXCLUDED.intensity, lap_type=EXCLUDED.lap_type,
                raw_json=EXCLUDED.raw_json
            """,
            lap_rows,
        )

    # ── Running stats (VO2max, зоны, etc.) ───────────────────
    meta = details.get("metaData", {})
    summ = details.get("summaryDTO", {}) or {}
    sport = details.get("activityDetailMetrics", [])

    # VO2max и лактатный порог из summary активности
    vo2max = summary.get("vO2MaxValue") or summ.get("vO2MaxValue")
    lt_hr = summ.get("lactateThresholdHeartRate")
    lt_pace_speed = summ.get("lactateThresholdSpeed")
    lt_pace = (1000 / lt_pace_speed) if lt_pace_speed and lt_pace_speed > 0 else None

    # Зоны пульса (секунды)
    hr_zones = summ.get("heartRateZones") or []
    zone_seconds = {f"hr_zone_{z.get('zoneLowBoundary', i+1)}_seconds": z.get("secsInZone", 0)
                    for i, z in enumerate(hr_zones)}

    start_time = summary.get("startTimeLocal", "")
    act_date = start_time[:10] if start_time else None

    execute(
        """
        INSERT INTO running_stats
            (activity_id, date, vo2max, lactate_threshold_hr, lactate_threshold_pace,
             training_effect_aerobic, training_effect_anaerobic, training_load,
             avg_vertical_oscillation, avg_ground_contact_ms, avg_stride_length_m,
             avg_cadence,
             hr_zone_1_seconds, hr_zone_2_seconds, hr_zone_3_seconds,
             hr_zone_4_seconds, hr_zone_5_seconds, raw_json)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (activity_id) DO UPDATE SET
            vo2max=EXCLUDED.vo2max,
            lactate_threshold_hr=EXCLUDED.lactate_threshold_hr,
            lactate_threshold_pace=EXCLUDED.lactate_threshold_pace,
            training_effect_aerobic=EXCLUDED.training_effect_aerobic,
            training_effect_anaerobic=EXCLUDED.training_effect_anaerobic,
            training_load=EXCLUDED.training_load,
            avg_vertical_oscillation=EXCLUDED.avg_vertical_oscillation,
            avg_ground_contact_ms=EXCLUDED.avg_ground_contact_ms,
            avg_cadence=EXCLUDED.avg_cadence,
            hr_zone_1_seconds=EXCLUDED.hr_zone_1_seconds,
            hr_zone_2_seconds=EXCLUDED.hr_zone_2_seconds,
            hr_zone_3_seconds=EXCLUDED.hr_zone_3_seconds,
            hr_zone_4_seconds=EXCLUDED.hr_zone_4_seconds,
            hr_zone_5_seconds=EXCLUDED.hr_zone_5_seconds,
            raw_json=EXCLUDED.raw_json
        """,
        (
            activity_id, act_date, vo2max, lt_hr, lt_pace,
            summ.get("trainingEffect"), summ.get("anaerobicTrainingEffect"),
            summ.get("trainingLoad") or summary.get("trainingLoad"),
            summ.get("avgVerticalOscillation"),
            summ.get("avgGroundContactTime"),
            summ.get("avgStrideLength"),
            summ.get("averageRunCadence") or summary.get("averageRunningCadenceInStepsPerMinute"),
            _zone_sec(hr_zones, 0), _zone_sec(hr_zones, 1),
            _zone_sec(hr_zones, 2), _zone_sec(hr_zones, 3), _zone_sec(hr_zones, 4),
            json.dumps({"summary": summ, "meta": meta}),
        ),
    )


def _sync_hr_zones(client):
    """Сохраняет текущие границы зон пульса."""
    try:
        zones = client.get_heart_rate_zones()
        if not zones:
            return
        today = date.today()
        z = zones if isinstance(zones, list) else zones.get("heartRateZones", [])
        if len(z) < 5:
            return

        def bounds(zone):
            return zone.get("lowBpm") or zone.get("zoneLowBoundary"), \
                   zone.get("highBpm") or zone.get("zoneHighBoundary")

        max_hr = z[-1].get("highBpm") or z[-1].get("zoneHighBoundary")
        execute(
            """
            INSERT INTO hr_zones_history
                (date, max_hr,
                 zone1_min, zone1_max, zone2_min, zone2_max,
                 zone3_min, zone3_max, zone4_min, zone4_max,
                 zone5_min, zone5_max)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (date) DO UPDATE SET
                max_hr=EXCLUDED.max_hr,
                zone1_min=EXCLUDED.zone1_min, zone1_max=EXCLUDED.zone1_max,
                zone2_min=EXCLUDED.zone2_min, zone2_max=EXCLUDED.zone2_max,
                zone3_min=EXCLUDED.zone3_min, zone3_max=EXCLUDED.zone3_max,
                zone4_min=EXCLUDED.zone4_min, zone4_max=EXCLUDED.zone4_max,
                zone5_min=EXCLUDED.zone5_min, zone5_max=EXCLUDED.zone5_max
            """,
            (today, max_hr,
             *bounds(z[0]), *bounds(z[1]), *bounds(z[2]), *bounds(z[3]), *bounds(z[4]))
        )
        log.info("Running: зоны пульса сохранены")
    except Exception as e:
        log.warning("hr_zones: %s", e)


def _step_length(lap: dict) -> float | None:
    """Длина шага в метрах из разных полей Garmin."""
    sl = lap.get("avgStrideLength") or lap.get("averageStrideLength")
    if sl:
        return sl / 100 if sl > 10 else sl  # см → м если нужно
    cadence = lap.get("averageRunCadence")
    speed = lap.get("averageSpeed")
    if cadence and speed and cadence > 0:
        # шаг = скорость / (каденс / 60 * 2) — приближённо
        return speed / (cadence / 60 * 2)
    return None


def _classify_lap_type(intensity: str, trigger: str) -> str:
    i = (intensity or "").upper()
    if i in ("REST", "RECOVERY"):
        return i.lower()
    if i == "ACTIVE":
        return "run"
    if i in ("WARMUP",):
        return "warmup"
    if i in ("COOLDOWN",):
        return "cooldown"
    return "run"


def _zone_sec(zones: list, idx: int) -> int:
    if idx < len(zones):
        return int(zones[idx].get("secsInZone") or 0)
    return 0


def calculate_stride_length(distance_km, cadence, duration_min):
    """
    Длина шага (м) = (дистанция в метрах) / (каденс * время в минутах)
    """
    if cadence and cadence > 0 and duration_min and duration_min > 0:
        distance_m = distance_km * 1000
        total_steps = cadence * duration_min
        return distance_m / total_steps if total_steps > 0 else None
    return None
