# utils/ai_insights.py
import json
import pandas as pd
import streamlit as st
import http.client
import socket
import time

class LocalLLMInsights:
    def __init__(self):
        self.host = "localhost"
        self.port = 11434
        self.model = "tinyllama"  # Используем TinyLlama для скорости
        self.is_available = self._check_ollama()
    
    def _check_ollama(self):
        """Проверяет, запущен ли Ollama"""
        try:
            conn = http.client.HTTPConnection(self.host, self.port, timeout=2)
            conn.request("GET", "/api/tags", headers={'Host': 'localhost'})
            response = conn.getresponse()
            status = response.status
            conn.close()
            return status == 200
        except Exception as e:
            print(f"Ollama check failed: {e}")
            return False
    
    def _get_prompt(self, data_summary):
        return f"""Analyze athlete data and give 3 JSON tips.

Data:
- Run: {data_summary['running_km']:.1f} km total
- Sleep: {data_summary['sleep_hours']:.1f} hours avg  
- Workouts: {data_summary['workouts_count']}
- Calories: {data_summary['calories']:.0f}

Answer ONLY JSON array. Example:
[
{{"title": "Sleep more", "insight": "You need 8 hours sleep", "priority": "high"}}
]"""

    def get_insights(self, df_workouts, df_running, df_sleep, df_nutrition):
        if not self.is_available:
            return None
        
        try:
            # Подготовка данных
            running_km = df_running["distance_km"].sum() if not df_running.empty else 0
            sleep_hours = df_sleep["total_hours"].mean() if not df_sleep.empty and 'total_hours' in df_sleep.columns else 0
            workouts_count = len(df_workouts)
            calories = df_nutrition["calories"].mean() if not df_nutrition.empty and 'calories' in df_nutrition.columns else 0
            
            # VO2max тренд
            vo2_trend = "стабилен"
            if not df_running.empty and 'vo2max' in df_running.columns:
                vo2_values = df_running['vo2max'].dropna()
                if len(vo2_values) >= 2:
                    if vo2_values.iloc[-1] > vo2_values.iloc[-2]:
                        vo2_trend = "растет"
                    elif vo2_values.iloc[-1] < vo2_values.iloc[-2]:
                        vo2_trend = "падает"
            
            # Более простой и понятный prompt для TinyLlama
            prompt = f"""Athlete data: Run {running_km:.0f}km total. Sleep {sleep_hours:.0f}h avg. VO2max {vo2_trend}. 
    Give 2 short tips. Answer format: 
    1. [Title]: [Advice]
    2. [Title]: [Advice]"""
            
            payload = json.dumps({
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "num_predict": 150
                }
            })
            
            conn = http.client.HTTPConnection(self.host, self.port, timeout=60)
            headers = {'Content-Type': 'application/json'}
            
            print("⏳ Отправка запроса к Ollama...")
            conn.request("POST", "/api/generate", body=payload, headers=headers)
            
            response = conn.getresponse()
            
            if response.status != 200:
                conn.close()
                return None
            
            data = response.read().decode('utf-8')
            conn.close()
            
            result = json.loads(data)
            response_text = result.get('response', '')
            print(f"🤖 Ответ модели: {response_text[:300]}")
            
            # Парсим ответ в читаемый формат
            insights = []
            
            # Ищем строки с номерами или маркерами
            lines = response_text.strip().split('\n')
            for line in lines:
                # Ищем паттерны типа "1. Title: text" или "- Title: text"
                import re
                match = re.match(r'^[\d\-•*]\s*([^:]+):\s*(.+)$', line.strip())
                if match:
                    title = match.group(1).strip()
                    advice = match.group(2).strip()
                    if len(title) > 3 and len(advice) > 5:
                        insights.append({
                            "title": title[:50],
                            "insight": advice[:200],
                            "priority": "medium"
                        })
            
            # Если не нашли структурированный ответ, берем первые 2 предложения
            if len(insights) == 0 and len(response_text) > 10:
                sentences = response_text.split('.')
                if len(sentences) >= 2:
                    insights.append({
                        "title": "Совет 1",
                        "insight": sentences[0].strip()[:150],
                        "priority": "medium"
                    })
                    if len(sentences) >= 3:
                        insights.append({
                            "title": "Совет 2", 
                            "insight": sentences[1].strip()[:150],
                            "priority": "medium"
                        })
            
            return insights if insights else None
                
        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return None


def render_ai_insights(df_workouts, df_running, df_sleep, df_nutrition):
    """Рендерит AI-инсайты"""
    
    st.subheader("🤖 AI-анализ")
    
    ai = LocalLLMInsights()
    
    if not ai.is_available:
        st.warning("⚠️ Ollama не запущен")
        return
    
    st.success(f"✅ Модель: {ai.model}")
    
    with st.spinner("Генерация инсайтов... (до 30 секунд)"):
        insights = ai.get_insights(df_workouts, df_running, df_sleep, df_nutrition)
    
    if insights and len(insights) > 0:
        for ins in insights:
            color = "#e03131" if ins.get('priority') == 'high' else "#f59f00" if ins.get('priority') == 'medium' else "#2f9e44"
            st.markdown(f"""
            <div style="background: {color}10; padding: 1rem; border-radius: 0.5rem; margin-bottom: 1rem; border-left: 4px solid {color};">
                <h4 style="margin: 0 0 0.5rem 0;">💡 {ins.get('title', 'Совет')}</h4>
                <p style="margin: 0;">{ins.get('insight', '')}</p>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("📊 Статистические инсайты:")
        
        if not df_sleep.empty:
            avg_sleep = df_sleep['total_hours'].mean()
            if avg_sleep < 7:
                st.warning(f"😴 Мало сна: {avg_sleep:.1f} ч (норма 7-9 ч)")
            elif avg_sleep > 9:
                st.info(f"💤 Много сна: {avg_sleep:.1f} ч")
        
        if not df_running.empty and 'vo2max' in df_running.columns:
            vo2 = df_running['vo2max'].dropna()
            if len(vo2) >= 2 and vo2.iloc[-1] > vo2.iloc[-2]:
                st.success(f"📈 VO2max растёт: +{vo2.iloc[-1] - vo2.iloc[-2]:.1f}")
