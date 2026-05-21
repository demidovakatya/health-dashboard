# 🏃‍♀️ Health Dashboard

Персональный дашборд для анализа здоровья и тренировок с интеграцией Garmin Connect, FatSecret и поддержкой AI-инсайтов.

## Возможности

- 📊 **Сводная таблица** по дням и неделям (шаги, сон, питание, тренировки)
- 🏃 **Беговая аналитика**: VO2max, темп, каденс, зоны пульса
- 💪 **Тренировки** всех типов с графиками нагрузки
- 🥗 **Питание** из FatSecret API (КБЖУ, приёмы пищи)
- 😴 **Анализ сна**: фазы, продолжительность, Sleep Score
- ❤️ **HRV и стресс** для контроля восстановления
- 🤖 **Локальный AI-анализ** через Ollama (опционально)

## 🚀 Быстрый старт

### 1. Клонирование репозитория
```bash
git clone https://github.com/YOUR_USERNAME/health-dashboard.git
cd health-dashboard
```

### 2. Настройка окружения

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows

pip install -r requirements.txt
```

### 3. Настройка базы данных (PostgreSQL)

```sql
CREATE DATABASE health_dashboard;
```

### 4. Конфигурация (.env)

```bash
cp .env.example .env
# Отредактируйте .env с вашими ключами
vim .env
```

### 5. Настройка API ключей

- **Garmin**: `GARMIN_EMAIL` и `GARMIN_PASSWORD` в .env
- **FatSecret**: зарегистрируйтесь на [FatSecret Platform](https://platform.fatsecret.com/api/), получите `CLIENT_ID` и `CLIENT_SECRET`
- **Anthropic** (опционально): `ANTHROPIC_API_KEY` для AI-инсайтов

### 6. Создание таблиц

```bash
python setup.py
```

### 7. Синхронизация данных

```bash
python sync.py --source all --days 30
```

### 8. Запуск дашборда

```bash
streamlit run dashboard/app.py
```

## 📁 Структура проекта

```
health-dashboard/
├── dashboard/           # Streamlit pages
│   ├── app.py          # Главный entry point
│   ├── app_pages/      # Страницы дашборда
│   └── components/     # UI компоненты
├── db/                 # База данных
│   ├── models.py       # SQL схемы
│   ├── queries.py      # SQL запросы
│   └── connection.py   # Подключение к БД
├── collectors/         # Синхронизация данных
│   ├── garmin.py
│   ├── running.py      # Беговая аналитика
│   └── fatsecret.py
├── utils/              # Утилиты
│   ├── smart_insights.py # AI и rule-based инсайты
│   └── ai_insights.py    # Ollama интеграция
├── sync.py             # Главный скрипт синхронизации
└── .env                # Конфигурация (не в git)
```

## 🛠️ Технологии

- **Frontend**: Streamlit, Plotly
- **Backend**: Python 3.9+, PostgreSQL
- **Data**: Pandas, NumPy
- **Sync**: GarminConnect API, FatSecret API
- **AI**: Ollama (локально) / Claude API

## 📊 Источники данных

- **Garmin Connect**: тренировки, беговые метрики, сон, HRV, шаги, стресс
- **FatSecret**: питание (калории, КБЖУ, приёмы пищи)
- **Apple Health** (в разработке): вес, менструальный цикл

## 🤝 Лицензия

MIT
