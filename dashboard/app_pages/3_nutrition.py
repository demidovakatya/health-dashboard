# dashboard/pages/3_nutrition.py

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

import streamlit as st
st.set_page_config(page_title="Питание", page_icon="🥗", layout="wide")

with st.sidebar:
    days = st.slider("Период (дней)", 7, 365, 30, 7, key="nutrition_days")

import pandas as pd
from db import queries
from dashboard.components.charts import *
from dashboard.components.metrics import kpi_row, no_data_warning, data_table


st.header("🥗 Питание")
st.caption(f"Данные за последние {days} дней (FatSecret)")

df = queries.get_nutrition(days)
if df.empty:
    no_data_warning("питания")
    st.markdown("Убедитесь, что FatSecret API настроен в `.env` и данные синхронизированы.")

# ─── KPI ──────────────────────────────────────────────────
avg_cal = df["calories"].mean() if "calories" in df else 0
avg_prot = df["protein_g"].mean() if "protein_g" in df else 0
avg_carb = df["carbs_g"].mean() if "carbs_g" in df else 0
avg_fat = df["fat_g"].mean() if "fat_g" in df else 0

kpi_row([
    {"label": "Калории (avg)", "value": f"{avg_cal:.0f} ккал"},
    {"label": "Белки (avg)", "value": f"{avg_prot:.0f} г",
     "help": "4 ккал/г"},
    {"label": "Углеводы (avg)", "value": f"{avg_carb:.0f} г",
     "help": "4 ккал/г"},
    {"label": "Жиры (avg)", "value": f"{avg_fat:.0f} г",
     "help": "9 ккал/г"},
])

st.markdown("---")

# ─── Калории и макро ──────────────────────────────────────
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Калории по дням")
    fig = line_chart(df, "date", "calories", height=260, colors=["#FF922B"])
    # Условная цель (можно вынести в настройки)
    target = 2000
    fig.add_hline(y=target, line_dash="dot", line_color="gray",
                  annotation_text=f"цель {target}")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("Макронутриенты (avg)")
    fig_pie = macro_pie(avg_cal, avg_prot, avg_carb, avg_fat)
    st.plotly_chart(fig_pie, use_container_width=True)

# ─── БЖУ по дням ──────────────────────────────────────────
st.subheader("Белки / Жиры / Углеводы по дням (г)")
fig2 = stacked_bar(
    df, "date",
    ["protein_g", "fat_g", "carbs_g"],
    labels={"protein_g": "Белки", "fat_g": "Жиры", "carbs_g": "Углеводы"},
    colors=["#74C0FC", "#FF922B", "#94D82D"],
    height=280,
)
st.plotly_chart(fig2, use_container_width=True)

# ─── Детальный лог дня ────────────────────────────────────
st.markdown("---")
st.subheader("Лог питания за день")
selected_date = st.date_input("Выберите день", value=date.today(), key="nutrition_date")
meals_df = queries.get_meals_by_date(selected_date.isoformat())

if not meals_df.empty:
    for meal_name in meals_df["meal_name"].unique():
        meal_group = meals_df[meals_df["meal_name"] == meal_name]
        total_cal = meal_group["calories"].sum()
        with st.expander(f"🍽️ {meal_name} — {total_cal:.0f} ккал"):
            data_table(meal_group[["food_name", "calories", "protein_g", "carbs_g", "fat_g", "serving_description"]],
                       col_rename={
                           "food_name": "Продукт", "calories": "Ккал",
                           "protein_g": "Белки, г", "carbs_g": "Углеводы, г",
                           "fat_g": "Жиры, г", "serving_description": "Порция",
                       })
else:
    st.info(f"Нет данных о питании за {selected_date}")

# ─── Натрий и клетчатка ───────────────────────────────────
if "sodium_mg" in df.columns and df["sodium_mg"].notna().any():
    st.markdown("---")
    col3, col4 = st.columns(2)
    with col3:
        fig3 = bar_chart(df, "date", "sodium_mg", title="Натрий (мг)", color="#ADB5BD", height=240)
        fig3.add_hline(y=2300, line_dash="dot", line_color="orange",
                       annotation_text="норма 2300 мг")
        st.plotly_chart(fig3, use_container_width=True)
    with col4:
        if "fiber_g" in df.columns and df["fiber_g"].notna().any():
            fig4 = bar_chart(df, "date", "fiber_g", title="Клетчатка (г)", color="#51CF66", height=240)
            fig4.add_hline(y=25, line_dash="dot", line_color="gray",
                           annotation_text="норма 25г")
            st.plotly_chart(fig4, use_container_width=True)
