# dashboard/pages/1_workouts.py
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

import streamlit as st
st.set_page_config(page_title="Тренировки", page_icon="🏃", layout="wide")

with st.sidebar:
    days = st.slider("Период (дней)", 7, 365, 30, 7, key="workouts_days")

import pandas as pd
from db import queries
from dashboard.components.charts import line_chart, bar_chart, donut_chart, hr_zone_bar
from dashboard.components.metrics import kpi_row, no_data_warning, data_table

st.header("🏃 Тренировки")
st.caption(f"Данные за последние {days} дней")

df = queries.get_workouts(days)
if df.empty:
    no_data_warning("тренировок")
    st.stop()

summary = queries.get_workout_types_summary(days)

total_workouts = len(df)
total_hours = df["duration_min"].sum() / 60 if "duration_min" in df else 0
total_dist = df["distance_km"].sum() if "distance_km" in df else 0
avg_hr_all = df["avg_hr"].mean() if "avg_hr" in df else 0

kpi_row([
    {"label": "Тренировок", "value": str(total_workouts)},
    {"label": "Часов", "value": f"{total_hours:.1f}"},
    {"label": "Км", "value": f"{total_dist:.1f}"},
    {"label": "Avg пульс", "value": f"{avg_hr_all:.0f} bpm" if avg_hr_all else "—"},
])

st.markdown("---")
col1, col2 = st.columns([1, 2])

with col1:
    if not summary.empty:
        fig = donut_chart(summary["activity_type"].tolist(), summary["count"].tolist(), title="По типам")
        st.plotly_chart(fig, use_container_width=True)

with col2:
    if "date" in df.columns and "duration_min" in df.columns:
        daily_dur = df.groupby("date")["duration_min"].sum().reset_index()
        fig = bar_chart(daily_dur, "date", "duration_min", title="Минут тренировок", color="#4dabf7")
        st.plotly_chart(fig, use_container_width=True)

if df["avg_hr"].notna().any():
    st.markdown("---")
    col3, col4 = st.columns(2)
    with col3:
        fig = line_chart(df.sort_values("date"), "date", ["avg_hr", "max_hr"],
                         title="Пульс", labels={"avg_hr": "Avg HR", "max_hr": "Max HR"},
                         colors=["#74C0FC", "#F03E3E"])
        st.plotly_chart(fig, use_container_width=True)
    with col4:
        fig = hr_zone_bar(df["avg_hr"].dropna().mean())
        st.plotly_chart(fig, use_container_width=True)

st.markdown("---")
st.subheader("Все тренировки")
data_table(df.sort_values("date", ascending=False), col_rename={
    "date": "Дата", "activity_type": "Тип", "name": "Название",
    "duration_min": "Мин", "distance_km": "Км",
    "calories": "Ккал", "avg_hr": "Avg HR", "max_hr": "Max HR",
})
