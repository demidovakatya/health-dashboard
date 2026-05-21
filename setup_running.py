#!/usr/bin/env python3
"""Добавляет таблицы running_laps, running_stats, hr_zones_history."""
import logging, sys
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger("setup_running")

from db.connection import execute
from db.models import RUNNING_SCHEMA_SQL

try:
    execute(RUNNING_SCHEMA_SQL)
    log.info("✓ Таблицы running_laps, running_stats, hr_zones_history созданы")
    log.info("Следующий шаг: python sync.py --source running --days 60")
except Exception as e:
    log.error("Ошибка: %s", e)
    sys.exit(1)
