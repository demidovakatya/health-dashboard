# dashboard/pages/2_running.py

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

import streamlit as st
st.set_page_config(page_title="Бег", page_icon="🏅", layout="wide")

with st.sidebar:
    days = st.slider("Период (дней)", 7, 365, 60, 7, key="running_days")

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from db import queries
from dashboard.components.charts import line_chart, bar_chart
from dashboard.components.metrics import kpi_row, no_data_warning, insight_card
from utils.smart_insights import SmartInsights

ZONE_COLORS = ["#51CF66", "#94D82D", "#FFD43B", "#FF922B", "#F03E3E"]
ZONE_NAMES  = ["З1 Лёгкая", "З2 Аэробная", "З3 Темп", "З4 Порог", "З5 Макс."]
LAP_COLORS  = {"run": "#4dabf7", "rest": "#adb5bd", "recovery": "#74c0fc",
               "warmup": "#a9e34b", "cooldown": "#63e6be"}

def fmt_pace(sec):
    if not sec or (isinstance(sec, float) and np.isnan(sec)): return "—"
    m, s = divmod(int(sec), 60)
    return f"{m}:{s:02d} /км"

st.header("🏅 Беговая аналитика")
st.caption(f"Данные за последние {days} дней")

df = queries.get_running_workouts(days)
if df.empty:
    no_data_warning("беговых тренировок")
    st.info("Запустите: `python sync.py --source running`")
    st.stop()

weekly = queries.get_running_weekly(days)
vo2_df = queries.get_vo2max_history(365)
zones_hist = queries.get_hr_zones_history(365)

kpi_row([
    {"label": "Пробежек", "value": str(len(df))},
    {"label": "Километров", "value": f"{df['distance_km'].sum():.1f} км"},
    {"label": "Avg темп", "value": fmt_pace(df['pace_sec_km'].mean())},
    {"label": "Avg пульс", "value": f"{df['avg_hr'].mean():.0f} bpm" if df['avg_hr'].notna().any() else "—"},
    {"label": "VO2max", "value": f"{df['vo2max'].dropna().iloc[0]:.1f}" if df['vo2max'].notna().any() else "—"},
])

st.markdown("---")
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📅 По неделям", "🏃 Каждая пробежка", "💓 Зоны пульса", "📈 VO2max", "💡 Инсайты"])

# ── По неделям ────────────────────────────────────────────────
with tab1:
    if not weekly.empty:
        col1, col2 = st.columns(2)
        with col1:
            st.plotly_chart(bar_chart(weekly, "week", "km", title="Километраж", color="#4dabf7", height=270), use_container_width=True)
        with col2:
            st.plotly_chart(bar_chart(weekly, "week", "runs", title="Пробежек", color="#94d82d", height=270), use_container_width=True)
        col3, col4 = st.columns(2)
        with col3:
            if weekly["avg_pace"].notna().any():
                st.plotly_chart(line_chart(weekly, "week", "avg_pace", title="Avg темп (сек/км)", height=260), use_container_width=True)
        with col4:
            if weekly["avg_hr"].notna().any():
                st.plotly_chart(line_chart(weekly, "week", "avg_hr", title="Avg пульс", height=260, colors=["#F03E3E"]), use_container_width=True)

# ── Каждая пробежка ───────────────────────────────────────────
with tab2:
    col1, col2 = st.columns(2)
    with col1:
        fig = go.Figure(go.Scatter(x=df["date"], y=df["distance_km"], mode="lines+markers",
                                   marker=dict(color="#4dabf7", size=8), line=dict(color="#4dabf7")))
        fig.update_layout(title="Дистанция (км)", height=260, margin=dict(l=10,r=10,t=40,b=10))
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        if df["pace_sec_km"].notna().any():
            fig2 = go.Figure(go.Scatter(
                x=df["date"], y=df["pace_sec_km"], mode="lines+markers",
                marker=dict(color="#ff922b", size=8), line=dict(color="#ff922b"),
                text=[fmt_pace(p) for p in df["pace_sec_km"]],
                hovertemplate="%{text}<extra></extra>"))
            fig2.update_layout(title="Темп (меньше = быстрее)", height=260, margin=dict(l=10,r=10,t=40,b=10))
            st.plotly_chart(fig2, use_container_width=True)

    if df["avg_cadence"].notna().any():
        col3, col4 = st.columns(2)
        with col3:
            fig3 = line_chart(df.sort_values("date"), "date", "avg_cadence", title="Каденс (шагов/мин)", height=250, colors=["#7950F2"])
            fig3.add_hline(y=180, line_dash="dot", line_color="gray", annotation_text="цель 180")
            st.plotly_chart(fig3, use_container_width=True)
        with col4:
            if df["avg_stride_length_m"].notna().any():
                st.plotly_chart(line_chart(df.sort_values("date"), "date", "avg_stride_length_m",
                                           title="Длина шага (м)", height=250, colors=["#63e6be"]), use_container_width=True)

    st.subheader("Все пробежки")
    view = df[["date","name","distance_km","pace_sec_km","avg_hr","max_hr","avg_cadence","elevation_gain","te_aerobic","training_load"]].copy()
    view["темп"] = view["pace_sec_km"].apply(fmt_pace)
    st.dataframe(view.drop(columns=["pace_sec_km"]).rename(columns={
        "date":"Дата","name":"Название","distance_km":"Км","avg_hr":"Avg HR",
        "max_hr":"Max HR","avg_cadence":"Каденс","elevation_gain":"Набор, м",
        "te_aerobic":"TE аэробный","training_load":"Нагрузка"}),
        use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("Детали тренировки (лапы)")
    options = {f"{r['date']} — {r['name']} ({r['distance_km']:.1f} км)": r["activity_id"]
               for _, r in df.iterrows() if pd.notna(r.get("activity_id"))}
    if options:
        selected = st.selectbox("Выберите тренировку", list(options.keys()))
        laps = queries.get_running_laps(int(options[selected]))
        if not laps.empty:
            laps["темп"] = laps["avg_pace_sec_per_km"].apply(fmt_pace)
            laps["дист_км"] = (laps["distance_meters"] / 1000).round(2)
            fig_laps = go.Figure()
            for lt, color in LAP_COLORS.items():
                mask = laps["lap_type"] == lt
                if not mask.any(): continue
                fig_laps.add_trace(go.Bar(x=laps[mask]["lap_index"], y=laps[mask]["avg_pace_sec_per_km"],
                                          name=lt, marker_color=color,
                                          text=laps[mask]["темп"], hovertemplate="Лап %{x}<br>%{text}<extra></extra>"))
            fig_laps.update_layout(barmode="stack", title="Темп по лапам", height=280, margin=dict(l=10,r=10,t=40,b=10))
            st.plotly_chart(fig_laps, use_container_width=True)
            st.dataframe(laps[["lap_index","lap_type","дист_км","темп","avg_hr","avg_cadence"]].rename(
                columns={"lap_index":"#","lap_type":"Тип","avg_hr":"HR","avg_cadence":"Каденс"}),
                use_container_width=True, hide_index=True)
        else:
            st.info("Нет данных по лапам.")

# ── Зоны пульса ───────────────────────────────────────────────
with tab3:
    zone_cols = ["hr_zone_1_seconds","hr_zone_2_seconds","hr_zone_3_seconds","hr_zone_4_seconds","hr_zone_5_seconds"]
    col1, col2 = st.columns(2)
    with col1:
        if all(c in df.columns for c in zone_cols) and df[zone_cols].notna().any().any():
            zone_min = df[zone_cols].mean() / 60
            fig = go.Figure(go.Bar(x=ZONE_NAMES, y=zone_min.values, marker_color=ZONE_COLORS))
            fig.update_layout(title="Avg время в зонах (мин/тренировка)", height=280, margin=dict(l=10,r=10,t=40,b=10))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Нет данных по зонам. Нужен sync --source running.")
    with col2:
        if not weekly.empty and "z1" in weekly.columns:
            wz = weekly[["week","z1","z2","z3","z4","z5"]].copy()
            for c in ["z1","z2","z3","z4","z5"]: wz[c] = wz[c] / 3600
            fig2 = go.Figure()
            for col, name, color in zip(["z1","z2","z3","z4","z5"], ZONE_NAMES, ZONE_COLORS):
                fig2.add_trace(go.Bar(x=wz["week"], y=wz[col], name=name, marker_color=color))
            fig2.update_layout(barmode="stack", title="Зоны по неделям (часов)", height=280, margin=dict(l=10,r=10,t=40,b=10))
            st.plotly_chart(fig2, use_container_width=True)
    if not zones_hist.empty:
        st.subheader("История границ зон пульса")
        fig3 = go.Figure()
        for i, (lo, hi, name, color) in enumerate(zip(
            ["zone1_min","zone2_min","zone3_min","zone4_min","zone5_min"],
            ["zone1_max","zone2_max","zone3_max","zone4_max","zone5_max"],
            ZONE_NAMES, ZONE_COLORS)):
            if hi in zones_hist.columns:
                fig3.add_trace(go.Scatter(x=zones_hist["date"], y=zones_hist[hi],
                                          fill="tonexty" if i > 0 else None,
                                          name=name, line=dict(color=color)))
        fig3.update_layout(height=300, margin=dict(l=10,r=10,t=10,b=10), yaxis_title="bpm")
        st.plotly_chart(fig3, use_container_width=True)

# ── VO2max ────────────────────────────────────────────────────
with tab4:
    col1, col2 = st.columns(2)
    with col1:
        if not vo2_df.empty and vo2_df["vo2max"].notna().any():
            fig = line_chart(vo2_df, "date", "vo2max", title="VO2max (мл/кг/мин)", height=280, colors=["#7950F2"])
            fig.add_hrect(y0=49, y1=60, fillcolor="#51cf66", opacity=0.07, line_width=0, annotation_text="Отлично")
            fig.add_hrect(y0=42, y1=49, fillcolor="#94d82d", opacity=0.07, line_width=0, annotation_text="Хорошо")
            st.plotly_chart(fig, use_container_width=True)
            last = vo2_df["vo2max"].dropna().iloc[-1]
            cat = "Отлично" if last>=49 else "Хорошо" if last>=42 else "Средне" if last>=35 else "Ниже среднего"
            st.metric("Текущий VO2max", f"{last:.1f}", help=f"Категория: {cat}")
        else:
            st.info("VO2max: нет данных. Запустите sync --source running.")
    with col2:
        if not vo2_df.empty and vo2_df["lactate_threshold_hr"].notna().any():
            fig2 = make_subplots(specs=[[{"secondary_y": True}]])
            fig2.add_trace(go.Scatter(x=vo2_df["date"], y=vo2_df["lactate_threshold_hr"],
                                      name="LT HR (bpm)", line=dict(color="#F03E3E")), secondary_y=False)
            if vo2_df["lactate_threshold_pace"].notna().any():
                fig2.add_trace(go.Scatter(x=vo2_df["date"], y=vo2_df["lactate_threshold_pace"],
                                          name="LT темп", line=dict(color="#ff922b", dash="dash")), secondary_y=True)
            fig2.update_layout(height=280, margin=dict(l=10,r=10,t=30,b=10))
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("Лактатный порог: нет данных.")
    if "te_aerobic" in df.columns and df["te_aerobic"].notna().any():
        st.markdown("---")
        fig3 = go.Figure()
        fig3.add_trace(go.Bar(x=df["date"], y=df["te_aerobic"], name="Аэробный TE", marker_color="#4dabf7"))
        if "te_anaerobic" in df.columns:
            fig3.add_trace(go.Bar(x=df["date"], y=df["te_anaerobic"], name="Анаэробный TE", marker_color="#ff922b"))
        fig3.add_hline(y=3, line_dash="dot", line_color="gray", annotation_text="поддержание")
        fig3.update_layout(barmode="group", title="Тренировочный эффект", height=280, margin=dict(l=10,r=10,t=40,b=10))
        st.plotly_chart(fig3, use_container_width=True)
        st.caption("TE 1–2: восстановление · 3: поддержание · 4: улучшение · 5: перегрузка")

# ── Инсайты ───────────────────────────────────────────────────
with tab5:
    # Получаем данные для AI (из других таблиц)
    df_sleep = queries.get_sleep(days)
    df_nutrition = queries.get_nutrition(days)
    df_workouts = queries.get_workouts(days)


    st.subheader("💡 Персональный анализ")
    
    # Умные rule-based инсайты
    smart = SmartInsights(df, df_workouts, df_sleep, df_nutrition)
    smart.render_insights()

    # # Добавляем AI-инсайты отдельным блоком
    # st.markdown("---")
    
    # # Вызываем AI-инсайты с правильными именами переменных
    # # Передаем df (это running) как df_running
    # render_ai_insights(
    #     df_workouts=df_workouts,
    #     df_running=df,  # вот здесь df - это наши беговые данные
    #     df_sleep=df_sleep,
    #     df_nutrition=df_nutrition
    # )

    # # Rule-based инсайты (существующие)
    # insights = []
    # pace_hr = df[["date","pace_sec_km","avg_hr","distance_km"]].dropna()
    # if len(pace_hr) >= 6:
    #     mid = len(pace_hr) // 2
    #     first, second = pace_hr.iloc[:mid], pace_hr.iloc[mid:]
    #     pace_ch = (second["pace_sec_km"].mean() - first["pace_sec_km"].mean()) / first["pace_sec_km"].mean() * 100
    #     hr_ch = second["avg_hr"].mean() - first["avg_hr"].mean()
    #     if pace_ch < -3 and hr_ch < 2:
    #         insights.append(("🎯 Темп растёт, пульс стабилен",
    #             f"Темп улучшился на {abs(pace_ch):.1f}%, пульс почти не изменился ({hr_ch:+.0f} bpm). Аэробная база растёт.", "#2f9e44"))
    #     elif pace_ch < -3 and hr_ch > 3:
    #         insights.append(("⚡ Быстрее, но с бо́льшей нагрузкой",
    #             f"Темп вырос на {abs(pace_ch):.1f}%, но пульс тоже +{hr_ch:.0f} bpm. Добавьте лёгкие зона-2 пробежки.", "#f59f00"))
    #     elif pace_ch > 3 and hr_ch > 3:
    #         insights.append(("📉 Темп и пульс растут — возможна усталость",
    #             f"Темп замедлился на {pace_ch:.1f}%, пульс +{hr_ch:.0f} bpm. Проверьте восстановление и сон.", "#e03131"))
    
    # if "avg_cadence" in df.columns and df["avg_cadence"].notna().any():
    #     avg_cad = df["avg_cadence"].mean()
    #     if avg_cad < 170:
    #         insights.append(("👟 Низкий каденс",
    #             f"Средний каденс {avg_cad:.0f} spm. Оптимум 175–185. Попробуйте метроном-тренировки.", "#f59f00"))
    #     elif avg_cad >= 180:
    #         insights.append(("✅ Отличный каденс", f"Средний каденс {avg_cad:.0f} spm — в норме.", "#2f9e44"))
    
    # if not weekly.empty:
    #     avg_km = weekly["km"].mean()
    #     last_km = weekly["km"].iloc[-1]
    #     if avg_km > 0:
    #         ch = (last_km - avg_km) / avg_km * 100
    #         if ch > 20:
    #             insights.append(("⚠️ Высокий прирост объёма",
    #                 f"Последняя неделя {last_km:.1f} км vs среднее {avg_km:.1f} км (+{ch:.0f}%). Риск перегрузки.", "#e03131"))

    # # Анализ VO2max (исправленный)
    # if 'vo2max' in df.columns and df['vo2max'].notna().any():
    #     vo2_values = df['vo2max'].dropna()
    #     if len(vo2_values) >= 3:
    #         # Берем последние 3 значения для тренда
    #         recent = vo2_values.tail(3)
    #         if len(recent) >= 2:
    #             # Сравниваем последнее с предыдущим
    #             current = recent.iloc[0]
    #             previous = recent.iloc[1]
    #             diff = current - previous
                
    #             if diff > 0.3:
    #                 insights.append(("📈 VO2max растёт!", 
    #                     f"VO2max увеличился с {previous:.1f} до {current:.1f} (+{diff:.1f}). Отличный прогресс!", "#2f9e44"))
    #             elif diff < -0.3:
    #                 insights.append(("📉 VO2max снизился", 
    #                     f"VO2max упал с {previous:.1f} до {current:.1f} ({diff:.1f}). Возможно, нужен отдых.", "#e03131"))
    #             else:
    #                 insights.append(("✅ VO2max стабилен", 
    #                     f"VO2max держится на уровне {current:.1f}. Хорошая форма!", "#1971c2"))
    
    # # Показываем rule-based инсайты
    # if insights:
    #     for title, text, color in insights:
    #         insight_card(title, text, color=color)
    # else:
    #     st.info("Накопите больше данных для rule-based инсайтов.")
    
    
