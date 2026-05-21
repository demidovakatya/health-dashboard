# utils/smart_insights.py
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import streamlit as st

class SmartInsights:
    def __init__(self, df_running, df_workouts, df_sleep, df_nutrition):
        self.df_running = df_running.copy() if df_running is not None else pd.DataFrame()
        self.df_workouts = df_workouts.copy() if df_workouts is not None else pd.DataFrame()
        self.df_sleep = df_sleep.copy() if df_sleep is not None else pd.DataFrame()
        self.df_nutrition = df_nutrition.copy() if df_nutrition is not None else pd.DataFrame()
        
        # Приводим все даты к единому формату
        for df in [self.df_running, self.df_workouts, self.df_sleep, self.df_nutrition]:
            if not df.empty and 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date']).dt.date
        
    def prepare_daily_table(self, days=30):
        """Создает таблицу для анализа"""
        # Создаем датафрейм с датами
        end_date = pd.Timestamp.now().date()
        start_date = end_date - timedelta(days=days)
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        daily = pd.DataFrame({'date': [d.date() for d in dates]})
        
        # Добавляем беговые данные
        if not self.df_running.empty:
            running_daily = self.df_running.groupby('date').agg({
                'distance_km': 'sum',
                'duration_min': 'sum',
                'avg_hr': 'mean',
                'vo2max': 'last'
            }).reset_index()
            daily = daily.merge(running_daily, on='date', how='left')
            daily['distance_km'] = daily['distance_km'].fillna(0)
            # if 'vo2max' in daily.columns:
                # daily['vo2max'] = daily['vo2max'].fillna()
        
        # Добавляем другие тренировки
        if not self.df_workouts.empty:
            workouts_daily = self.df_workouts[self.df_workouts['activity_type'] != 'running'].groupby('date').size().reset_index(name='workouts_count')
            daily = daily.merge(workouts_daily, on='date', how='left')
            daily['workouts_count'] = daily['workouts_count'].fillna(0)
        
        # Добавляем сон
        if not self.df_sleep.empty:
            sleep_daily = self.df_sleep[['date', 'total_hours', 'deep_hours', 'sleep_score']].copy()
            daily = daily.merge(sleep_daily, on='date', how='left')
        
        # Добавляем питание
        if not self.df_nutrition.empty:
            nutrition_daily = self.df_nutrition[['date', 'calories', 'protein_g', 'carbs_g', 'fat_g']].copy()
            daily = daily.merge(nutrition_daily, on='date', how='left')
        
        return daily
    
    def get_advanced_insights(self):
        """Продвинутые rule-based инсайты"""
        insights = []
        
        # Проверяем, есть ли данные
        if self.df_running.empty:
            return [{
                'title': '📊 Недостаточно данных',
                'insight': 'Добавьте беговые тренировки для анализа',
                'priority': 'low',
                'action': 'Синхронизируйте данные из Garmin'
            }]
        
        daily = self.prepare_daily_table()
        
        # 1. Анализ VO2max (исправленный)
        if 'vo2max' in self.df_running.columns and not self.df_running['vo2max'].dropna().empty:
            vo2_sorted = self.df_running[['date', 'vo2max']].dropna().sort_values('date')
            if len(vo2_sorted) >= 3:
                # Берем первую и последнюю неделю
                first_vo2 = vo2_sorted.head(2)['vo2max'].mean()
                last_vo2 = vo2_sorted.tail(2)['vo2max'].mean()
                change = last_vo2 - first_vo2
                
                if change > 0.5:
                    insights.append({
                        'title': '🎯 Отличный прогресс VO2max!',
                        'insight': f'За последние дни VO2max вырос на {change:.1f} пунктов ({first_vo2:.1f} → {last_vo2:.1f}). Ваша аэробная форма улучшается!',
                        'priority': 'high',
                        'action': 'Продолжайте в том же духе, добавьте 1 интервальную тренировку в неделю'
                    })
                elif change < -0.5:
                    insights.append({
                        'title': '⚠️ Снижение VO2max',
                        'insight': f'VO2max упал на {abs(change):.1f}. Это может быть связано с перетренированностью или недостатком сна.',
                        'priority': 'high',
                        'action': 'Сделайте неделю с низкой интенсивностью, проверьте качество сна'
                    })
                else:
                    insights.append({
                        'title': '✅ VO2max стабилен',
                        'insight': f'VO2max держится на уровне {last_vo2:.1f}. Хорошая форма!',
                        'priority': 'medium',
                        'action': 'Для прогресса попробуйте темповые забеги раз в неделю'
                    })
        
        # 2. Анализ восстановления (сон + нагрузка)
        if not daily.empty and 'total_hours' in daily.columns and 'distance_km' in daily.columns:
            # Находим дни с бегом > 8 км
            high_load = daily[daily['distance_km'] > 8]
            if not high_load.empty and len(high_load) >= 2:
                # Средний сон в эти дни
                avg_sleep = high_load['total_hours'].mean()
                if avg_sleep < 7:
                    insights.append({
                        'title': '😴 Восстановление после тренировок',
                        'insight': f'В дни с бегом >8км вы спите всего {avg_sleep:.1f}ч. Это замедляет восстановление.',
                        'priority': 'high',
                        'action': 'Планируйте ранний отбой (на 1-2 часа раньше) после тяжелых тренировок'
                    })
        
        # 3. Анализ темпа
        if 'pace_sec_km' in self.df_running.columns and len(self.df_running) >= 5:
            pace_sorted = self.df_running[['date', 'pace_sec_km']].dropna().sort_values('date')
            if len(pace_sorted) >= 4:
                first_pace = pace_sorted.head(2)['pace_sec_km'].mean()
                last_pace = pace_sorted.tail(2)['pace_sec_km'].mean()
                pace_change = first_pace - last_pace  # положительное = улучшение
                
                if pace_change > 5:
                    mins = int(pace_change // 60)
                    secs = int(pace_change % 60)
                    insights.append({
                        'title': '⚡ Прогресс в темпе!',
                        'insight': f'Темп улучшился на {mins}:{secs:02d}/км за последние тренировки.',
                        'priority': 'high',
                        'action': 'Отличная работа! Попробуйте удержать новый темп'
                    })
                elif pace_change < -5:
                    mins = int(abs(pace_change) // 60)
                    secs = int(abs(pace_change) % 60)
                    insights.append({
                        'title': '🐢 Темп замедлился',
                        'insight': f'Темп ухудшился на {mins}:{secs:02d}/км. Возможна усталость.',
                        'priority': 'medium',
                        'action': 'Сделайте 2-3 дня легких пробежек для восстановления'
                    })
        
        # 4. Анализ каденса
        if 'avg_cadence' in self.df_running.columns and not self.df_running['avg_cadence'].dropna().empty:
            avg_cadence = self.df_running['avg_cadence'].mean()
            if 0 < avg_cadence < 165:
                insights.append({
                    'title': '👟 Низкий каденс',
                    'insight': f'Ваш каденс {avg_cadence:.0f} шагов/мин (оптимум 175-185). Низкий каденс увеличивает нагрузку на суставы.',
                    'priority': 'medium',
                    'action': 'Используйте метроном 180 bpm, делайте упражнения на частоту шагов'
                })
            elif avg_cadence >= 180:
                insights.append({
                    'title': '✅ Отличный каденс!',
                    'insight': f'Каденс {avg_cadence:.0f} шагов/мин - в оптимальном диапазоне. Это снижает риск травм.',
                    'priority': 'low',
                    'action': 'Продолжайте поддерживать такую частоту шагов'
                })
        
        # 5. Анализ недельного объема
        if len(self.df_running) >= 7:
            # Добавляем неделю
            self.df_running['week'] = pd.to_datetime(self.df_running['date']).dt.isocalendar().week
            weekly_km = self.df_running.groupby('week')['distance_km'].sum()
            
            if len(weekly_km) >= 2:
                last_week = weekly_km.iloc[-1]
                prev_week = weekly_km.iloc[-2]
                
                if prev_week > 0:
                    change_pct = (last_week - prev_week) / prev_week * 100
                    
                    if change_pct > 30:
                        insights.append({
                            'title': '⚠️ Резкий рост нагрузки',
                            'insight': f'Недельный объем вырос на {change_pct:.0f}% ({prev_week:.0f} → {last_week:.0f} км).',
                            'priority': 'high',
                            'action': 'Рекомендуется разгрузочная неделя с объемом 50-70% от текущего'
                        })
                    elif change_pct < -30:
                        insights.append({
                            'title': '📉 Снижение нагрузки',
                            'insight': f'Недельный объем снизился на {abs(change_pct):.0f}% - это нормально для восстановления.',
                            'priority': 'low',
                            'action': 'Если чувствуете силы, можно увеличить объем на 10-15% на следующей неделе'
                        })
        
        # Если инсайтов мало, добавляем общий
        if len(insights) < 2:
            total_km = self.df_running['distance_km'].sum()
            insights.append({
                'title': '📊 Общая статистика',
                'insight': f'Всего за период: {total_km:.1f} км бега. {len(self.df_running)} тренировок.',
                'priority': 'low',
                'action': 'Продолжайте тренироваться регулярно для лучших результатов'
            })
        
        return insights
    
    def render_insights(self):
        """Отображает инсайты в Streamlit"""
        insights = self.get_advanced_insights()
        
        if not insights:
            st.info("📊 Недостаточно данных для анализа. Продолжайте тренировки!")
            return
        
        # Сортируем по приоритету
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        insights.sort(key=lambda x: priority_order.get(x['priority'], 2))
        
        for ins in insights:
            color_map = {'high': '#e03131', 'medium': '#f59f00', 'low': '#2f9e44'}
            color = color_map.get(ins['priority'], '#1971c2')
            
            st.markdown(f"""
            <div style="background: {color}10; padding: 1.2rem; border-radius: 0.5rem; margin-bottom: 1rem; border-left: 4px solid {color};">
                <h4 style="margin: 0 0 0.5rem 0;">{ins['title']}</h4>
                <p style="margin: 0 0 0.5rem 0; font-size: 1rem;">{ins['insight']}</p>
                <p style="margin: 0; color: {color}; font-size: 0.9rem;">
                    💡 {ins.get('action', ins['insight'])}
                </p>
            </div>
            """, unsafe_allow_html=True)
