#!/usr/bin/env python3
"""
sync.py — главный скрипт синхронизации данных.

Использование:
    python sync.py                      # все источники, 30 дней
    python sync.py --days 90
    python sync.py --source garmin
    python sync.py --source running     # только беговые детали
    python sync.py --source fatsecret
"""
import argparse
import logging
import sys
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("sync.log", encoding="utf-8"),
    ],
)
log = logging.getLogger("sync")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--source", choices=["garmin", "running", "fatsecret", "all"], default="all")
    args = parser.parse_args()

    log.info("=" * 60)
    log.info("Синхронизация: источник=%s, дней=%d", args.source, args.days)
    log.info("=" * 60)
    start_time = time.time()

    garmin_client = None

    if args.source in ("garmin", "running", "all"):
        try:
            from collectors.garmin import _client, sync_all as garmin_sync
            garmin_client = _client()
            if args.source != "running":
                garmin_sync(days=args.days)
        except Exception as e:
            log.error("Garmin: ОШИБКА — %s", e, exc_info=True)

    if args.source in ("running", "all") and garmin_client:
        try:
            from collectors.running import sync_all as running_sync
            running_sync(client=garmin_client, days=args.days)
        except Exception as e:
            log.error("Running: ОШИБКА — %s", e, exc_info=True)

    if args.source in ("fatsecret", "all"):
        try:
            from collectors.fatsecret import sync_all as fatsecret_sync
            fatsecret_sync(days=args.days)
        except Exception as e:
            log.error("FatSecret: ОШИБКА — %s", e, exc_info=True)

    elapsed = time.time() - start_time
    log.info("Синхронизация завершена за %.1f сек.", elapsed)
    log.info("streamlit run dashboard/app.py")


if __name__ == "__main__":
    main()
