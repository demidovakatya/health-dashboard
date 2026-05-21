# dashboard/pages/4_sleep.py

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

import streamlit as st
st.set_page_config(page_title="Сон", page_icon="😴", layout="wide")

with st.sidebar:
    days = st.slider("Период (дней)", 7, 365, 30, 7, key="sleep_days")

import pandas as pd
from db import queries
from dashboard.components.charts import *
from dashboard.components.metrics import kpi_row, no_data_warning, data_table


st.header("😴 Анализ сна")
st.caption(f"Данные за последние {days} дней")

df = queries.get_sleep(days)
if df.empty:
    no_data_warning("сна")

# ─── KPI ──────────────────────────────────────────────────
avg_total = df["total_hours"].mean() if "total_hours" in df else 0
avg_deep = df["deep_hours"].mean() if "deep_hours" in df else 0
avg_rem = df["rem_hours"].mean() if "rem_hours" in df else 0
avg_score = df["sleep_score"].mean() if "sleep_score" in df and df["sleep_score"].notna().any() else None

kpi_row([
    {"label": "Avg продолжительность", "value": f"{avg_total:.1f} ч",
     "help": "Среднее время сна"},
    {"label": "Avg глубокий сон", "value": f"{avg_deep:.1f} ч",
     "help": "Deep sleep — восстановление тела"},
    {"label": "Avg REM", "value": f"{avg_rem:.1f} ч",
     "help": "REM — консолидация памяти"},
    {"label": "Sleep Score", "value": f"{avg_score:.0f}" if avg_score else "—",
     "help": "Оценка качества сна от Garmin (0–100)"},
])

st.markdown("---")

# ─── Фазы сна ─────────────────────────────────────────────
st.subheader("Фазы сна по дням")
fig = sleep_stages_chart(df)
st.plotly_chart(fig, use_container_width=True)

col1, col2 = st.columns(2)

with col1:
    st.subheader("Продолжительность сна")
    fig2 = line_chart(df, "date", "total_hours",
                      title="Часов сна", height=250)
    fig2.add_hline(y=8, line_dash="dot", line_color="gray",
                   annotation_text="цель 8ч")
    fig2.add_hrect(y0=7, y1=9, fillcolor="green", opacity=0.05, line_width=0)
    st.plotly_chart(fig2, use_container_width=True)

with col2:
    if "avg_spo2" in df.columns and df["avg_spo2"].notna().any():
        st.subheader("SpO₂ во сне")
        fig3 = line_chart(df, "date", "avg_spo2",
                          title="Насыщение кислородом, %", height=250)
        fig3.add_hline(y=95, line_dash="dot", line_color="orange",
                       annotation_text="мин. норма 95%")
        st.plotly_chart(fig3, use_container_width=True)
    elif "sleep_score" in df.columns and df["sleep_score"].notna().any():
        st.subheader("Sleep Score")
        fig3 = bar_chart(df, "date", "sleep_score",
                         title="Garmin Sleep Score", color="#7950F2", height=250)
        st.plotly_chart(fig3, use_container_width=True)

# ─── Дыхание ──────────────────────────────────────────────
if "avg_respiration" in df.columns and df["avg_respiration"].notna().any():
    st.subheader("Частота дыхания во сне (вдохов/мин)")
    fig4 = line_chart(df, "date", "avg_respiration", height=220)
    st.plotly_chart(fig4, use_container_width=True)

# ─── Время отхода ко сну ──────────────────────────────────
if "sleep_start" in df.columns and df["sleep_start"].notna().any():
    st.markdown("---")
    st.subheader("Время отхода ко сну и подъёма")
    df2 = df[["date", "sleep_start", "sleep_end"]].dropna()
    if not df2.empty:
        df2["bedtime"] = pd.to_datetime(df2["sleep_start"]).dt.strftime("%H:%M")
        df2["wakeup"] = pd.to_datetime(df2["sleep_end"]).dt.strftime("%H:%M")
        st.dataframe(
            df2[["date", "bedtime", "wakeup"]].rename(columns={
                "date": "Дата", "bedtime": "Отбой", "wakeup": "Подъём"
            }),
            use_container_width=True, hide_index=True,
        )
