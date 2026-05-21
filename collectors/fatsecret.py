"""
collectors/fatsecret.py — синхронизация питания через FatSecret REST API.

Регистрация приложения: https://platform.fatsecret.com/api/
API использует OAuth 2.0 (client credentials flow).

FatSecret API документация: https://platform.fatsecret.com/api/Default.aspx?screen=rapiref2
"""
import os
import json
import logging
from datetime import date, timedelta

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from requests_oauthlib import OAuth2Session
from oauthlib.oauth2 import BackendApplicationClient
from dotenv import load_dotenv

from db.connection import executemany

load_dotenv()
log = logging.getLogger(__name__)

TOKEN_URL = "https://oauth.fatsecret.com/connect/token"
API_URL = "https://platform.fatsecret.com/rest/server.api"


def _get_token() -> str:
    client_id = os.getenv("FATSECRET_CLIENT_ID")
    client_secret = os.getenv("FATSECRET_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise ValueError("Установите FATSECRET_CLIENT_ID и FATSECRET_CLIENT_SECRET в .env")

    client = BackendApplicationClient(client_id=client_id)
    oauth = OAuth2Session(client=client)
    token = oauth.fetch_token(
        token_url=TOKEN_URL,
        client_id=client_id,
        client_secret=client_secret,
        scope="basic"
    )
    return token["access_token"]


def _date_to_fatsecret_int(d: date) -> int:
    """FatSecret использует количество дней с 01.01.2000."""
    epoch = date(2000, 1, 1)
    return (d - epoch).days


def _get_session_with_retries():
    session = requests.Session()
    retries = Retry(total=3, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
    session.mount('https://', HTTPAdapter(max_retries=retries))
    return session


def _api_call(token: str, method: str, params: dict) -> dict:
    params.update({"method": method, "format": "json"})
    session = _get_session_with_retries()
    resp = session.get(
        API_URL,
        headers={"Authorization": f"Bearer {token}"},
        params=params,
        timeout=30,  # увеличен таймаут
    )
    resp.raise_for_status()
    return resp.json()


def sync_all(days: int = 30):
    log.info("FatSecret: синхронизация за %d дней", days)
    try:
        token = _get_token()
    except Exception as e:
        log.error("FatSecret: ошибка авторизации: %s", e)
        return

    end = date.today()
    start = end - timedelta(days=days)
    current = start

    nutrition_rows = []
    meal_rows = []

    while current <= end:
        try:
            day_int = _date_to_fatsecret_int(current)
            data = _api_call(token, "food_entries.get_month", {"date": day_int})
            entries = data.get("food_entries", {}).get("food_entry", [])
            if isinstance(entries, dict):
                entries = [entries]  # один элемент приходит как dict

            day_calories = day_protein = day_carbs = day_fat = 0
            day_fiber = day_sugar = day_sodium = 0

            for entry in entries:
                # Нутриенты
                nutr = entry.get("nutritional_contents", {})
                cal = float(nutr.get("calories", 0) or 0)
                prot = float(nutr.get("protein", 0) or 0)
                carb = float(nutr.get("carbohydrate", 0) or 0)
                fat = float(nutr.get("fat", 0) or 0)
                fiber = float(nutr.get("fiber", 0) or 0)
                sugar = float(nutr.get("sugar", 0) or 0)
                sodium = float(nutr.get("sodium", 0) or 0)

                day_calories += cal
                day_protein += prot
                day_carbs += carb
                day_fat += fat
                day_fiber += fiber
                day_sugar += sugar
                day_sodium += sodium

                meal_rows.append((
                    current,
                    entry.get("meal"),
                    entry.get("food_entry_name"),
                    entry.get("brand"),
                    cal, prot, carb, fat,
                    entry.get("serving_description"),
                    json.dumps(entry),
                ))

            if entries:
                nutrition_rows.append((
                    current,
                    day_calories, day_protein, day_carbs, day_fat,
                    day_fiber, day_sugar, day_sodium,
                    json.dumps(data),
                ))
        except Exception as e:
            log.warning("FatSecret %s: %s", current, e)

        current += timedelta(days=1)

    if nutrition_rows:
        executemany(
            """
            INSERT INTO nutrition
                (date, calories, protein_g, carbs_g, fat_g, fiber_g, sugar_g, sodium_mg, raw_json)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (date) DO UPDATE SET
                calories=EXCLUDED.calories, protein_g=EXCLUDED.protein_g,
                carbs_g=EXCLUDED.carbs_g, fat_g=EXCLUDED.fat_g,
                fiber_g=EXCLUDED.fiber_g, sugar_g=EXCLUDED.sugar_g,
                sodium_mg=EXCLUDED.sodium_mg, raw_json=EXCLUDED.raw_json
            """,
            nutrition_rows,
        )
        log.info("FatSecret: nutrition сохранено %d строк", len(nutrition_rows))

    if meal_rows:
        executemany(
            """
            INSERT INTO meals
                (date, meal_name, food_name, brand, calories, protein_g,
                 carbs_g, fat_g, serving_description, raw_json)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            meal_rows,
        )
        log.info("FatSecret: meals сохранено %d строк", len(meal_rows))
