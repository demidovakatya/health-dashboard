"""
db/queries.py — готовые запросы для дэшборда.
Все функции возвращают pandas DataFrame.
"""
import pandas as pd
from sqlalchemy import create_engine, text
import os
from dotenv import load_dotenv
from db.connection import get_connection

load_dotenv()


def _engine():
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    db = os.getenv("DB_NAME", "health_dashboard")
    user = os.getenv("DB_USER", "postgres")
    pw = os.getenv("DB_PASSWORD", "")
    return create_engine(f"postgresql+psycopg2://{user}:{pw}@{host}:{port}/{db}")


def _df(sql: str, params: dict = None) -> pd.DataFrame:
    with _engine().connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})


# ==================== ОСНОВНЫЕ ФУНКЦИИ ДЛЯ HOME.PY ====================

def get_daily_stats(days: int = 30) -> pd.DataFrame:
    """
    Получает ежедневную статистику (шаги, калории, стресс, пульс)
    """
    query = """
        SELECT 
            date, 
            steps, 
            active_calories, 
            total_calories,
            avg_stress, 
            rest_hr,
            avg_spo2, 
            intensity_minutes,
            distance_meters / 1000.0 as distance_km
        FROM daily_stats
        WHERE date >= CURRENT_DATE - %s * INTERVAL '1 DAY'
        ORDER BY date
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (days,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=[
                'date', 'steps', 'active_calories', 'total_calories',
                'avg_stress', 'rest_hr', 'avg_spo2', 'intensity_minutes', 'distance_km'
            ])
            return df


def get_hrv(days: int = 30) -> pd.DataFrame:
    """
    Получает HRV данные (вариабельность сердечного ритма)
    """
    query = """
        SELECT 
            date, 
            weekly_avg, 
            last_night_avg, 
            last_night_5min_high,
            baseline_low,
            baseline_high,
            status
        FROM hrv
        WHERE date >= CURRENT_DATE - %s * INTERVAL '1 DAY'
        ORDER BY date DESC
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (days,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=[
                'date', 'weekly_avg', 'last_night_avg', 'last_night_5min_high',
                'baseline_low', 'baseline_high', 'status'
            ])
            return df


def get_sleep(days: int = 30) -> pd.DataFrame:
    """
    Получает данные о сне
    """
    query = """
        SELECT 
            date,
            total_seconds / 3600.0 as total_hours,
            deep_seconds / 3600.0 as deep_hours,
            light_seconds / 3600.0 as light_hours,
            rem_seconds / 3600.0 as rem_hours,
            awake_seconds / 60.0 as awake_min,
            avg_spo2,
            avg_respiration,
            sleep_score,
            sleep_start,
            sleep_end
        FROM sleep
        WHERE date >= CURRENT_DATE - %s * INTERVAL '1 DAY'
        ORDER BY date
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (days,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=[
                'date', 'total_hours', 'deep_hours', 'light_hours', 'rem_hours',
                'awake_min', 'avg_spo2', 'avg_respiration', 'sleep_score',
                'sleep_start', 'sleep_end'
            ])
            return df


def get_nutrition(days: int = 30) -> pd.DataFrame:
    """
    Получает данные о питании (калории, КБЖУ)
    """
    query = """
        SELECT 
            date, 
            calories, 
            protein_g, 
            carbs_g, 
            fat_g,
            fiber_g,
            sugar_g,
            sodium_mg
        FROM nutrition
        WHERE date >= CURRENT_DATE - %s * INTERVAL '1 DAY'
        ORDER BY date
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (days,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=[
                'date', 'calories', 'protein_g', 'carbs_g', 'fat_g', 
                'fiber_g', 'sugar_g', 'sodium_mg'
            ])
            return df


def get_workouts(days: int = 30) -> pd.DataFrame:
    """
    Получает все тренировки (не только бег)
    """
    query = """
        SELECT 
            DATE(start_time) as date,
            activity_type,
            name,
            duration_seconds / 60.0 as duration_min,
            distance_meters / 1000.0 as distance_km,
            calories,
            avg_hr,
            max_hr,
            elevation_gain,
            avg_pace_sec_per_km
        FROM workouts
        WHERE start_time >= CURRENT_DATE - %s * INTERVAL '1 DAY'
        ORDER BY start_time DESC
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (days,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=[
                'date', 'activity_type', 'name', 'duration_min', 'distance_km',
                'calories', 'avg_hr', 'max_hr', 'elevation_gain', 'pace_sec_km'
            ])
            return df


def get_running_workouts(days: int = 60) -> pd.DataFrame:
    """
    Получает детальные данные по беговым тренировкам (с VO2max, каденсом и т.д.)
    """
    query = """
        SELECT 
            DATE(w.start_time) as date,
            w.activity_id,
            w.name,
            w.duration_seconds / 60.0 as duration_min,
            w.distance_meters / 1000.0 as distance_km,
            w.avg_pace_sec_per_km as pace_sec_km,
            w.avg_hr,
            w.max_hr,
            w.calories,
            w.elevation_gain,
            rs.vo2max,
            rs.lactate_threshold_hr,
            rs.lactate_threshold_pace,
            rs.training_effect_aerobic as te_aerobic,
            rs.training_effect_anaerobic as te_anaerobic,
            rs.training_load,
            rs.avg_cadence,
            rs.avg_stride_length_m,
            rs.avg_vertical_oscillation,
            rs.avg_ground_contact_ms,
            rs.hr_zone_1_seconds,
            rs.hr_zone_2_seconds,
            rs.hr_zone_3_seconds,
            rs.hr_zone_4_seconds,
            rs.hr_zone_5_seconds
        FROM workouts w
        LEFT JOIN running_stats rs ON rs.activity_id = w.activity_id
        WHERE w.start_time >= CURRENT_DATE - %s * INTERVAL '1 DAY'
          AND LOWER(w.activity_type) IN (
              'running', 'track_running', 'trail_running',
              'treadmill_running', 'ultra_run', 'virtual_run'
          )
        ORDER BY w.start_time DESC
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (days,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=[
                'date', 'activity_id', 'name', 'duration_min', 'distance_km',
                'pace_sec_km', 'avg_hr', 'max_hr', 'calories', 'elevation_gain',
                'vo2max', 'lactate_threshold_hr', 'lactate_threshold_pace',
                'te_aerobic', 'te_anaerobic', 'training_load', 'avg_cadence',
                'avg_stride_length_m', 'avg_vertical_oscillation', 'avg_ground_contact_ms',
                'hr_zone_1_seconds', 'hr_zone_2_seconds', 'hr_zone_3_seconds',
                'hr_zone_4_seconds', 'hr_zone_5_seconds'
            ])
            return df


def get_workout_types_summary(days: int = 30) -> pd.DataFrame:
    """
    Сводка по типам тренировок
    """
    query = """
        SELECT 
            activity_type,
            COUNT(*) as count,
            SUM(duration_seconds) / 3600.0 as total_hours,
            SUM(calories) as total_calories,
            AVG(avg_hr) as avg_hr
        FROM workouts
        WHERE start_time >= CURRENT_DATE - %s * INTERVAL '1 DAY'
        GROUP BY activity_type
        ORDER BY count DESC
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (days,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=[
                'activity_type', 'count', 'total_hours', 'total_calories', 'avg_hr'
            ])
            return df


def get_running_weekly(days: int = 180) -> pd.DataFrame:
    """
    Недельная сводка по бегу
    """
    query = """
        SELECT 
            DATE_TRUNC('week', w.start_time)::date as week,
            COUNT(*) as runs,
            SUM(w.distance_meters) / 1000.0 as km,
            SUM(w.duration_seconds) / 3600.0 as hours,
            AVG(w.avg_pace_sec_per_km) as avg_pace,
            AVG(w.avg_hr) as avg_hr,
            SUM(rs.hr_zone_1_seconds) as z1,
            SUM(rs.hr_zone_2_seconds) as z2,
            SUM(rs.hr_zone_3_seconds) as z3,
            SUM(rs.hr_zone_4_seconds) as z4,
            SUM(rs.hr_zone_5_seconds) as z5
        FROM workouts w
        LEFT JOIN running_stats rs ON rs.activity_id = w.activity_id
        WHERE w.start_time >= CURRENT_DATE - %s * INTERVAL '1 DAY'
          AND LOWER(w.activity_type) IN (
              'running', 'track_running', 'trail_running',
              'treadmill_running', 'ultra_run', 'virtual_run'
          )
        GROUP BY DATE_TRUNC('week', w.start_time)
        ORDER BY week
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (days,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=[
                'week', 'runs', 'km', 'hours', 'avg_pace', 'avg_hr',
                'z1', 'z2', 'z3', 'z4', 'z5'
            ])
            return df


def get_vo2max_history(days: int = 365) -> pd.DataFrame:
    """
    История VO2max
    """
    query = """
        SELECT date, vo2max, lactate_threshold_hr, lactate_threshold_pace
        FROM running_stats
        WHERE date >= CURRENT_DATE - %s * INTERVAL '1 DAY'
          AND vo2max IS NOT NULL
        ORDER BY date
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (days,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=['date', 'vo2max', 'lactate_threshold_hr', 'lactate_threshold_pace'])
            return df


def get_hr_zones_history(days: int = 365) -> pd.DataFrame:
    """
    История зон пульса
    """
    query = """
        SELECT * FROM hr_zones_history
        WHERE date >= CURRENT_DATE - %s * INTERVAL '1 DAY'
        ORDER BY date
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (days,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            columns = [desc[0] for desc in cur.description]
            df = pd.DataFrame(rows, columns=columns)
            return df


def get_running_laps(activity_id: int) -> pd.DataFrame:
    """
    Детали по лапам (интервалам) тренировки
    """
    query = """
        SELECT 
            lap_index,
            start_time,
            duration_seconds,
            distance_meters,
            avg_pace_sec_per_km,
            avg_hr,
            max_hr,
            avg_cadence,
            avg_step_length_m,
            intensity,
            lap_type,
            elevation_gain
        FROM running_laps
        WHERE activity_id = %s
        ORDER BY lap_index
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (activity_id,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=[
                'lap_index', 'start_time', 'duration_seconds', 'distance_meters',
                'avg_pace_sec_per_km', 'avg_hr', 'max_hr', 'avg_cadence',
                'avg_step_length_m', 'intensity', 'lap_type', 'elevation_gain'
            ])
            return df


def get_meals_by_date(date: str) -> pd.DataFrame:
    """
    Получает приёмы пищи за конкретную дату
    """
    query = """
        SELECT 
            meal_name,
            food_name,
            brand,
            calories,
            protein_g,
            carbs_g,
            fat_g,
            serving_description
        FROM meals
        WHERE date = %s
        ORDER BY meal_name
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (date,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=[
                'meal_name', 'food_name', 'brand', 'calories',
                'protein_g', 'carbs_g', 'fat_g', 'serving_description'
            ])
            return df


def get_correlation_data(days: int = 90) -> pd.DataFrame:
    """
    Данные для корреляционного анализа (шаги, сон, стресс, питание)
    """
    query = """
        SELECT
            d.date,
            d.steps,
            d.active_calories,
            d.avg_stress,
            d.rest_hr,
            s.total_seconds / 3600.0 as sleep_hours,
            s.deep_seconds / 3600.0 as deep_hours,
            s.sleep_score,
            h.last_night_avg as hrv,
            n.calories as food_calories,
            n.protein_g,
            n.carbs_g,
            n.fat_g
        FROM daily_stats d
        LEFT JOIN sleep s ON s.date = d.date
        LEFT JOIN hrv h ON h.date = d.date
        LEFT JOIN nutrition n ON n.date = d.date
        WHERE d.date >= CURRENT_DATE - %s * INTERVAL '1 DAY'
        ORDER BY d.date
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (days,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=[
                'date', 'steps', 'active_calories', 'avg_stress', 'rest_hr',
                'sleep_hours', 'deep_hours', 'sleep_score', 'hrv',
                'food_calories', 'protein_g', 'carbs_g', 'fat_g'
            ])
            return df


def get_body_battery(days: int = 30) -> pd.DataFrame:
    """
    Получает данные Body Battery
    """
    query = """
        SELECT 
            DATE(recorded_at) as date,
            MAX(battery_level) as max_level,
            MIN(battery_level) as min_level,
            AVG(battery_level) as avg_level
        FROM body_battery
        WHERE recorded_at >= CURRENT_DATE - %s * INTERVAL '1 DAY'
        GROUP BY DATE(recorded_at)
        ORDER BY date
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (days,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=['date', 'max_level', 'min_level', 'avg_level'])
            return df


def get_weight(days: int = 180) -> pd.DataFrame:
    """
    Получает данные о весе
    """
    query = """
        SELECT DATE(recorded_at) as date, AVG(weight_kg) as weight_kg
        FROM body_weight
        WHERE recorded_at >= CURRENT_DATE - %s * INTERVAL '1 DAY'
        GROUP BY DATE(recorded_at)
        ORDER BY date
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (days,))
            rows = cur.fetchall()
            if not rows:
                return pd.DataFrame()
            
            df = pd.DataFrame(rows, columns=['date', 'weight_kg'])
            return df
