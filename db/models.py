"""
db/models.py — SQL-схемы всех таблиц.
Запускается один раз через setup.py.
"""

SCHEMA_SQL = """
-- ─── Garmin: тренировки ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS workouts (
    id                  SERIAL PRIMARY KEY,
    source              VARCHAR(20) DEFAULT 'garmin',
    activity_id         BIGINT UNIQUE,
    start_time          TIMESTAMP NOT NULL,
    activity_type       VARCHAR(100),
    name                VARCHAR(255),
    duration_seconds    INTEGER,
    distance_meters     FLOAT,
    calories            INTEGER,
    avg_hr              INTEGER,
    max_hr              INTEGER,
    avg_pace_sec_per_km FLOAT,
    elevation_gain      FLOAT,
    raw_json            JSONB,
    created_at          TIMESTAMP DEFAULT NOW()
);

-- ─── Garmin: сон ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS sleep (
    id                  SERIAL PRIMARY KEY,
    source              VARCHAR(20) DEFAULT 'garmin',
    date                DATE UNIQUE NOT NULL,
    sleep_start         TIMESTAMP,
    sleep_end           TIMESTAMP,
    total_seconds       INTEGER,
    deep_seconds        INTEGER,
    light_seconds       INTEGER,
    rem_seconds         INTEGER,
    awake_seconds       INTEGER,
    avg_spo2            FLOAT,
    avg_respiration     FLOAT,
    sleep_score         INTEGER,
    raw_json            JSONB,
    created_at          TIMESTAMP DEFAULT NOW()
);

-- ─── Garmin: дневные метрики (шаги, стресс, calories) ────────
CREATE TABLE IF NOT EXISTS daily_stats (
    id                  SERIAL PRIMARY KEY,
    source              VARCHAR(20) DEFAULT 'garmin',
    date                DATE UNIQUE NOT NULL,
    steps               INTEGER,
    distance_meters     FLOAT,
    active_calories     INTEGER,
    total_calories      INTEGER,
    floors_climbed      INTEGER,
    avg_stress          INTEGER,
    max_stress          INTEGER,
    rest_hr             INTEGER,
    avg_spo2            FLOAT,
    intensity_minutes   INTEGER,
    raw_json            JSONB,
    created_at          TIMESTAMP DEFAULT NOW()
);

-- ─── Garmin: пульс по часам ───────────────────────────────────
CREATE TABLE IF NOT EXISTS heart_rate (
    id                  SERIAL PRIMARY KEY,
    source              VARCHAR(20) DEFAULT 'garmin',
    recorded_at         TIMESTAMP UNIQUE NOT NULL,
    hr_value            INTEGER,
    created_at          TIMESTAMP DEFAULT NOW()
);

-- ─── Garmin: HRV ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS hrv (
    id                  SERIAL PRIMARY KEY,
    source              VARCHAR(20) DEFAULT 'garmin',
    date                DATE UNIQUE NOT NULL,
    weekly_avg          FLOAT,
    last_night_avg      FLOAT,
    last_night_5min_high FLOAT,
    baseline_low        FLOAT,
    baseline_high       FLOAT,
    status              VARCHAR(50),
    raw_json            JSONB,
    created_at          TIMESTAMP DEFAULT NOW()
);

-- ─── Garmin: Body Battery ─────────────────────────────────────
CREATE TABLE IF NOT EXISTS body_battery (
    id                  SERIAL PRIMARY KEY,
    source              VARCHAR(20) DEFAULT 'garmin',
    date                DATE NOT NULL,
    recorded_at         TIMESTAMP UNIQUE NOT NULL,
    battery_level       INTEGER,
    status              VARCHAR(50),
    created_at          TIMESTAMP DEFAULT NOW()
);

-- ─── Apple Health: менструальный цикл ────────────────────────
CREATE TABLE IF NOT EXISTS menstrual_cycle (
    id                  SERIAL PRIMARY KEY,
    source              VARCHAR(20) DEFAULT 'apple_health',
    date                DATE UNIQUE NOT NULL,
    cycle_phase         VARCHAR(50),   -- menstruation / follicular / ovulation / luteal
    flow_level          VARCHAR(50),   -- none / light / medium / heavy
    raw_value           VARCHAR(100),
    created_at          TIMESTAMP DEFAULT NOW()
);

-- ─── Apple Health: вес ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS body_weight (
    id                  SERIAL PRIMARY KEY,
    source              VARCHAR(20) DEFAULT 'apple_health',
    recorded_at         TIMESTAMP UNIQUE NOT NULL,
    weight_kg           FLOAT,
    bmi                 FLOAT,
    created_at          TIMESTAMP DEFAULT NOW()
);

-- ─── Apple Health: доп. метрики (гибко) ──────────────────────
CREATE TABLE IF NOT EXISTS apple_metrics (
    id                  SERIAL PRIMARY KEY,
    source              VARCHAR(20) DEFAULT 'apple_health',
    metric_type         VARCHAR(200) NOT NULL,
    recorded_at         TIMESTAMP NOT NULL,
    value               FLOAT,
    unit                VARCHAR(50),
    created_at          TIMESTAMP DEFAULT NOW(),
    UNIQUE(metric_type, recorded_at)
);

-- ─── FatSecret: питание по дням ──────────────────────────────
CREATE TABLE IF NOT EXISTS nutrition (
    id                  SERIAL PRIMARY KEY,
    source              VARCHAR(20) DEFAULT 'fatsecret',
    date                DATE UNIQUE NOT NULL,
    calories            FLOAT,
    protein_g           FLOAT,
    carbs_g             FLOAT,
    fat_g               FLOAT,
    fiber_g             FLOAT,
    sugar_g             FLOAT,
    sodium_mg           FLOAT,
    raw_json            JSONB,
    created_at          TIMESTAMP DEFAULT NOW()
);

-- ─── FatSecret: приёмы пищи ───────────────────────────────────
CREATE TABLE IF NOT EXISTS meals (
    id                  SERIAL PRIMARY KEY,
    source              VARCHAR(20) DEFAULT 'fatsecret',
    date                DATE NOT NULL,
    meal_name           VARCHAR(100),   -- Breakfast / Lunch / Dinner / Other
    food_name           VARCHAR(255),
    brand               VARCHAR(255),
    calories            FLOAT,
    protein_g           FLOAT,
    carbs_g             FLOAT,
    fat_g               FLOAT,
    serving_description VARCHAR(255),
    raw_json            JSONB,
    created_at          TIMESTAMP DEFAULT NOW()
);

-- ─── Индексы ─────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_workouts_start       ON workouts(start_time);
CREATE INDEX IF NOT EXISTS idx_sleep_date           ON sleep(date);
CREATE INDEX IF NOT EXISTS idx_daily_stats_date     ON daily_stats(date);
CREATE INDEX IF NOT EXISTS idx_heart_rate_time      ON heart_rate(recorded_at);
CREATE INDEX IF NOT EXISTS idx_hrv_date             ON hrv(date);
CREATE INDEX IF NOT EXISTS idx_nutrition_date       ON nutrition(date);
CREATE INDEX IF NOT EXISTS idx_meals_date           ON meals(date);
CREATE INDEX IF NOT EXISTS idx_apple_metrics_type   ON apple_metrics(metric_type, recorded_at);
CREATE INDEX IF NOT EXISTS idx_menstrual_date       ON menstrual_cycle(date);
"""

# ─── Running: детали по кругам/интервалам ────────────────────
RUNNING_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS running_laps (
    id                  SERIAL PRIMARY KEY,
    activity_id         BIGINT NOT NULL,
    lap_index           INTEGER NOT NULL,
    start_time          TIMESTAMP,
    duration_seconds    FLOAT,
    distance_meters     FLOAT,
    avg_pace_sec_per_km FLOAT,
    avg_hr              INTEGER,
    max_hr              INTEGER,
    avg_cadence         INTEGER,
    avg_step_length_m   FLOAT,
    intensity           VARCHAR(50),   -- ACTIVE / REST / RECOVERY / WARMUP / COOLDOWN
    lap_type            VARCHAR(50),   -- run / rest / recovery
    elevation_gain      FLOAT,
    elevation_loss      FLOAT,
    raw_json            JSONB,
    created_at          TIMESTAMP DEFAULT NOW(),
    UNIQUE(activity_id, lap_index)
);

CREATE TABLE IF NOT EXISTS running_stats (
    id                  SERIAL PRIMARY KEY,
    activity_id         BIGINT UNIQUE NOT NULL,
    date                DATE,
    vo2max              FLOAT,
    lactate_threshold_hr INTEGER,
    lactate_threshold_pace FLOAT,
    training_effect_aerobic   FLOAT,
    training_effect_anaerobic FLOAT,
    training_load       FLOAT,
    avg_vertical_oscillation FLOAT,
    avg_ground_contact_ms    INTEGER,
    avg_stride_length_m      FLOAT,
    avg_cadence         INTEGER,
    hr_zone_1_seconds   INTEGER,
    hr_zone_2_seconds   INTEGER,
    hr_zone_3_seconds   INTEGER,
    hr_zone_4_seconds   INTEGER,
    hr_zone_5_seconds   INTEGER,
    raw_json            JSONB,
    created_at          TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS hr_zones_history (
    id          SERIAL PRIMARY KEY,
    date        DATE UNIQUE NOT NULL,
    max_hr      INTEGER,
    zone1_min   INTEGER, zone1_max INTEGER,
    zone2_min   INTEGER, zone2_max INTEGER,
    zone3_min   INTEGER, zone3_max INTEGER,
    zone4_min   INTEGER, zone4_max INTEGER,
    zone5_min   INTEGER, zone5_max INTEGER,
    created_at  TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_running_laps_activity ON running_laps(activity_id);
CREATE INDEX IF NOT EXISTS idx_running_laps_time     ON running_laps(start_time);
CREATE INDEX IF NOT EXISTS idx_running_stats_date    ON running_stats(date);
"""
