"""
collectors/apple_health.py — парсинг экспорта Apple Health (export.xml).

Как получить файл:
  iPhone → Здоровье → Профиль (аватар) → Экспорт данных здоровья
  Распаковать zip, положить export.xml в ./apple_health_export/
"""
import os
import logging
from datetime import datetime
from lxml import etree
from dotenv import load_dotenv

from db.connection import execute, executemany

load_dotenv()
log = logging.getLogger(__name__)

EXPORT_PATH = os.getenv("APPLE_HEALTH_EXPORT_PATH", "./apple_health_export/export.xml")

# Типы записей, которые нас интересуют
METRIC_TYPES = {
    "HKQuantityTypeIdentifierBodyMass":               ("body_weight", "kg"),
    "HKQuantityTypeIdentifierHeartRate":              ("apple_metrics", "count/min"),
    "HKQuantityTypeIdentifierOxygenSaturation":       ("apple_metrics", "%"),
    "HKQuantityTypeIdentifierRespiratoryRate":        ("apple_metrics", "count/min"),
    "HKQuantityTypeIdentifierBloodPressureSystolic":  ("apple_metrics", "mmHg"),
    "HKQuantityTypeIdentifierBloodPressureDiastolic": ("apple_metrics", "mmHg"),
    "HKQuantityTypeIdentifierVO2Max":                 ("apple_metrics", "mL/min·kg"),
    "HKQuantityTypeIdentifierStepCount":              ("apple_metrics", "count"),
    "HKCategoryTypeIdentifierMenstrualFlow":          ("menstrual", None),
    "HKCategoryTypeIdentifierOvulationTestResult":    ("menstrual_extra", None),
}

FLOW_MAP = {
    "HKCategoryValueMenstrualFlowUnspecified": ("menstruation", "unspecified"),
    "HKCategoryValueMenstrualFlowLight":       ("menstruation", "light"),
    "HKCategoryValueMenstrualFlowMedium":      ("menstruation", "medium"),
    "HKCategoryValueMenstrualFlowHeavy":       ("menstruation", "heavy"),
    "HKCategoryValueMenstrualFlowNone":        ("follicular", "none"),
}


def sync_all(days: int = 365):
    if not os.path.exists(EXPORT_PATH):
        log.warning("Apple Health: файл не найден: %s. Пропускаем.", EXPORT_PATH)
        return

    log.info("Apple Health: парсим %s", EXPORT_PATH)
    tree = etree.parse(EXPORT_PATH)
    root = tree.getroot()

    _parse_weight(root)
    _parse_menstrual(root)
    _parse_generic_metrics(root)
    log.info("Apple Health: готово")


def _parse_datetime(s: str) -> datetime:
    # Apple Health использует формат "2024-03-15 08:30:00 +0100"
    for fmt in ("%Y-%m-%d %H:%M:%S %z", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    raise ValueError(f"Не удалось распарсить дату: {s}")


def _parse_weight(root):
    rows = []
    for rec in root.findall(".//Record[@type='HKQuantityTypeIdentifierBodyMass']"):
        try:
            unit = rec.get("unit", "kg")
            value = float(rec.get("value", 0))
            # Конвертация фунтов в кг
            if unit == "lb":
                value = value * 0.453592
            ts = _parse_datetime(rec.get("startDate"))
            rows.append((ts, value, None))
        except Exception as e:
            log.debug("weight parse error: %s", e)

    if rows:
        executemany(
            """
            INSERT INTO body_weight (recorded_at, weight_kg, bmi)
            VALUES (%s, %s, %s)
            ON CONFLICT (recorded_at) DO UPDATE SET weight_kg=EXCLUDED.weight_kg
            """,
            rows,
        )
        log.info("Apple Health: weight сохранено %d строк", len(rows))


def _parse_menstrual(root):
    rows = []
    for rec in root.findall(".//Record[@type='HKCategoryTypeIdentifierMenstrualFlow']"):
        try:
            raw_val = rec.get("value", "")
            cycle_phase, flow_level = FLOW_MAP.get(raw_val, ("unknown", "unknown"))
            ts = _parse_datetime(rec.get("startDate"))
            rows.append((ts.date(), cycle_phase, flow_level, raw_val))
        except Exception as e:
            log.debug("menstrual parse error: %s", e)

    if rows:
        executemany(
            """
            INSERT INTO menstrual_cycle (date, cycle_phase, flow_level, raw_value)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (date) DO UPDATE SET
                cycle_phase=EXCLUDED.cycle_phase,
                flow_level=EXCLUDED.flow_level,
                raw_value=EXCLUDED.raw_value
            """,
            rows,
        )
        log.info("Apple Health: menstrual сохранено %d строк", len(rows))


def _parse_generic_metrics(root):
    """Все остальные количественные метрики → таблица apple_metrics."""
    interesting = {
        "HKQuantityTypeIdentifierHeartRate",
        "HKQuantityTypeIdentifierOxygenSaturation",
        "HKQuantityTypeIdentifierRespiratoryRate",
        "HKQuantityTypeIdentifierVO2Max",
        "HKQuantityTypeIdentifierBloodPressureSystolic",
        "HKQuantityTypeIdentifierBloodPressureDiastolic",
    }
    rows = []
    for metric_type in interesting:
        for rec in root.findall(f".//Record[@type='{metric_type}']"):
            try:
                value = float(rec.get("value", 0))
                unit = rec.get("unit", "")
                ts = _parse_datetime(rec.get("startDate"))
                rows.append((metric_type, ts, value, unit))
            except Exception as e:
                log.debug("%s parse error: %s", metric_type, e)

    if rows:
        executemany(
            """
            INSERT INTO apple_metrics (metric_type, recorded_at, value, unit)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (metric_type, recorded_at) DO NOTHING
            """,
            rows,
        )
        log.info("Apple Health: apple_metrics сохранено %d строк", len(rows))
