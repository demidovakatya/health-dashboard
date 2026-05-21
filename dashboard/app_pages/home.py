# dashboard/app_pages/home.py
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

import streamlit as st
import pandas as pd
import plotly.express as px
from db import queries
from utils.smart_insights import SmartInsights

def render(days: int = 30):
    st.header("📊 Сводная таблица здоровья")
    st.caption(f"Данные за последние {days} дней")
    
    @st.cache_data(ttl=300)
    def load_all_data(days):
        daily_stats = queries.get_daily_stats(days)
        hrv_data = queries.get_hrv(days)
        sleep = queries.get_sleep(days)
        nutrition = queries.get_nutrition(days)
        workouts = queries.get_workouts(days)
        running = queries.get_running_workouts(days)
        return daily_stats, hrv_data, sleep, nutrition, workouts, running
    
    daily_stats, hrv_data, sleep, nutrition, workouts, running = load_all_data(days)
    
    # Создаем сводную таблицу по дням
    def create_daily_table():
        # Начинаем с дат
        dates = pd.date_range(end=pd.Timestamp.now(), periods=days, freq='D')
        df = pd.DataFrame({'date': [d.date() for d in dates]})
        
        # Добавляем сон
        if not sleep.empty:
            sleep_cols = ['date', 'total_hours', 'deep_hours', 'sleep_score']
            sleep_cols_exist = [col for col in sleep_cols if col in sleep.columns]
            if sleep_cols_exist:
                df = df.merge(sleep[sleep_cols_exist], on='date', how='left')
        
        # Добавляем питание (КБЖУ)
        if not nutrition.empty:
            nutrition_cols = ['date', 'calories', 'protein_g', 'carbs_g', 'fat_g']
            nutrition_cols_exist = [col for col in nutrition_cols if col in nutrition.columns]
            if nutrition_cols_exist:
                df = df.merge(nutrition[nutrition_cols_exist], on='date', how='left')
        
        # Добавляем бег
        if not running.empty:
            running_daily = running.groupby('date').agg({
                'distance_km': 'sum',
                'duration_min': 'sum'
            }).reset_index()
            running_daily.rename(columns={'distance_km': 'running_km', 'duration_min': 'running_min'}, inplace=True)
            df = df.merge(running_daily, on='date', how='left')
        
        # Добавляем другие тренировки
        if not workouts.empty:
            strength = workouts[workouts['activity_type'] != 'running'].copy()
            if not strength.empty:
                strength_daily = strength.groupby('date').agg({
                    'duration_min': 'sum'
                }).reset_index()
                strength_daily.rename(columns={'duration_min': 'strength_min'}, inplace=True)
                df = df.merge(strength_daily, on='date', how='left')
        
        # Добавляем шаги и активные калории из daily_stats
        if not daily_stats.empty:
            stats_cols = ['date', 'steps', 'active_calories', 'avg_stress', 'rest_hr', 'avg_spo2', 'distance_km']
            stats_cols_exist = [col for col in stats_cols if col in daily_stats.columns]
            if stats_cols_exist:
                df = df.merge(daily_stats[stats_cols_exist], on='date', how='left')
        
        # Заполняем пропуски
        df = df.fillna(0)
        
        # Форматируем числа (только если колонки существуют)
        if 'running_km' in df.columns:
            df['running_km'] = df['running_km'].round(1)
        if 'total_hours' in df.columns:
            df['total_hours'] = df['total_hours'].round(1)
        if 'calories' in df.columns:
            df['calories'] = df['calories'].astype(int)
        if 'steps' in df.columns:
            df['steps'] = df['steps'].astype(int)
        if 'active_calories' in df.columns:
            df['active_calories'] = df['active_calories'].astype(int)
        
        return df
    
    daily_table = create_daily_table()
    
    # Отображение таблицы
    st.subheader("📋 По дням")
    
    # Выбираем только существующие колонки для отображения
    display_columns = ['date']
    column_config = {}
    
    if 'total_hours' in daily_table.columns:
        display_columns.append('total_hours')
        column_config['total_hours'] = st.column_config.NumberColumn("Сон, ч", format="%.1f")
    
    if 'sleep_score' in daily_table.columns:
        display_columns.append('sleep_score')
        column_config['sleep_score'] = st.column_config.NumberColumn("Score сна", format="%.0f")
    
    if 'calories' in daily_table.columns:
        display_columns.append('calories')
        column_config['calories'] = st.column_config.NumberColumn("Калории", format="%.0f")
    
    if 'running_km' in daily_table.columns:
        display_columns.append('running_km')
        column_config['running_km'] = st.column_config.NumberColumn("Бег, км", format="%.1f")
    
    if 'strength_min' in daily_table.columns:
        display_columns.append('strength_min')
        column_config['strength_min'] = st.column_config.NumberColumn("Зал, мин", format="%.0f")
    
    if 'steps' in daily_table.columns:
        display_columns.append('steps')
        column_config['steps'] = st.column_config.NumberColumn("Шаги", format="%.0f")
    
    if 'active_calories' in daily_table.columns:
        display_columns.append('active_calories')
        column_config['active_calories'] = st.column_config.NumberColumn("Активные ккал", format="%.0f")
    
    if 'avg_stress' in daily_table.columns:
        display_columns.append('avg_stress')
        column_config['avg_stress'] = st.column_config.NumberColumn("Стресс", format="%.0f")
    
    if 'distance_km' in daily_table.columns:
        display_columns.append('distance_km')
        column_config['distance_km'] = st.column_config.NumberColumn("Дистанция (daily)", format="%.1f")
    
    st.dataframe(
        daily_table[display_columns],
        column_config=column_config,
        use_container_width=True,
        hide_index=True
    )
    
    # HRV блок (если есть данные)
    if not hrv_data.empty and len(hrv_data) > 0:
        st.subheader("❤️ Вариабельность сердечного ритма (HRV)")
        col1, col2, col3 = st.columns(3)
        
        last_hrv = hrv_data.iloc[0]
        with col1:
            status = last_hrv.get('status', '—')
            if status and status != '—':
                status_display = "✅ Сбалансирован" if status == 'BALANCED' else "⚠️ Несбалансирован"
                st.metric("HRV статус", status_display)
            else:
                st.metric("HRV статус", "—")
        
        with col2:
            if last_hrv.get('last_night_avg') and pd.notna(last_hrv['last_night_avg']):
                st.metric("HRV прошлой ночью", f"{last_hrv['last_night_avg']:.0f} мс")
            else:
                st.metric("HRV прошлой ночью", "—")
        
        with col3:
            if last_hrv.get('weekly_avg') and pd.notna(last_hrv['weekly_avg']):
                st.metric("HRV за неделю", f"{last_hrv['weekly_avg']:.0f} мс")
            else:
                st.metric("HRV за неделю", "—")
        
        # График HRV
        if 'last_night_avg' in hrv_data.columns and hrv_data['last_night_avg'].notna().any():
            fig_hrv = px.line(hrv_data, x='date', y='last_night_avg', title='HRV динамика (прошлая ночь)')
            st.plotly_chart(fig_hrv, use_container_width=True)
    else:
        st.info("💡 Нет данных HRV. Синхронизируйте Garmin: `python sync.py --source garmin --days 30`")
    
    # Графики трендов
    st.subheader("📈 Тренды")
    col1, col2 = st.columns(2)
    
    with col1:
        if 'running_km' in daily_table.columns and daily_table['running_km'].sum() > 0:
            fig_km = px.line(daily_table, x='date', y='running_km', title='Ежедневный километраж')
            st.plotly_chart(fig_km, use_container_width=True)
        else:
            st.info("Нет данных о беге")
    
    with col2:
        if 'total_hours' in daily_table.columns and daily_table['total_hours'].mean() > 0:
            fig_sleep = px.line(daily_table, x='date', y='total_hours', title='Сон')
            fig_sleep.add_hline(y=8, line_dash="dot", line_color="green", annotation_text="Цель 8ч")
            st.plotly_chart(fig_sleep, use_container_width=True)
        else:
            st.info("Нет данных о сне")
    
    # Умные инсайты
    st.markdown("---")
    st.subheader("💡 Умные инсайты")
    
    # Quick insights из daily_stats
    if not daily_stats.empty:
        if 'steps' in daily_stats.columns and daily_stats['steps'].mean() > 0:
            avg_steps = daily_stats['steps'].mean()
            if avg_steps < 7000:
                st.warning(f"🚶 **Мало шагов!** В среднем {avg_steps:.0f} шагов/день. Цель: 10 000")
            elif avg_steps > 10000:
                st.success(f"🏃 **Отличная активность!** {avg_steps:.0f} шагов/день")
            else:
                st.info(f"📊 Средняя активность: {avg_steps:.0f} шагов/день")
        
        if 'avg_stress' in daily_stats.columns and daily_stats['avg_stress'].mean() > 0:
            avg_stress = daily_stats['avg_stress'].mean()
            if avg_stress > 40:
                st.warning(f"😰 **Повышенный стресс** ({avg_stress:.0f}). Попробуйте медитацию или дыхательные практики.")
            elif avg_stress < 25:
                st.success(f"😌 **Низкий уровень стресса** ({avg_stress:.0f}). Отличное состояние!")
    
    # Smart insights из тренировок
    if not running.empty or not workouts.empty:
        smart = SmartInsights(running, workouts, sleep, nutrition)
        smart.render_insights()
    else:
        st.info("Добавьте беговые тренировки для получения персональных инсайтов.")
