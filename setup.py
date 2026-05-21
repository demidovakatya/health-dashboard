#!/usr/bin/env python3
"""
setup.py — первоначальная инициализация БД.
Запустите один раз: python setup.py
"""
import logging
import sys
from db.connection import execute
from db.models import SCHEMA_SQL

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger("setup")


def main():
    log.info("Инициализация схемы БД...")
    try:
        execute(SCHEMA_SQL)
        log.info("✓ Схема создана успешно")
        log.info("")
        log.info("Следующие шаги:")
        log.info("  1. Заполните .env своими данными")
        log.info("  2. python sync.py          — загрузить данные")
        log.info("  3. streamlit run dashboard/app.py  — запустить дэшборд")
    except Exception as e:
        log.error("Ошибка: %s", e)
        log.error("Проверьте настройки PostgreSQL в .env")
        sys.exit(1)


if __name__ == "__main__":
    main()
