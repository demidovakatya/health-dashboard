# dashboard/app.py
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st

st.set_page_config(
    page_title="Health Dashboard",
    page_icon="❤️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; }
    [data-testid="stMetricValue"] { font-size: 1.6rem; }
    [data-testid="stMetricDelta"] { font-size: 0.85rem; }
</style>
""", unsafe_allow_html=True)

# Кастомная навигация (без автоматических страниц)
with st.sidebar:
    st.title("🏠 Меню")
    
    page = st.radio(
        "Разделы:",
        ["📊 Главная", "🏃 Тренировки", "🏅 Бег", "🥗 Питание", "😴 Сон"],
        format_func=lambda x: x
    )
    
    st.markdown("---")
    days = st.slider("Период (дней)", 7, 365, 30, 7)
    st.session_state["days"] = days
    
    if st.button("🔄 Обновить данные", use_container_width=True):
        with st.spinner("Синхронизация..."):
            import subprocess
            result = subprocess.run(
                [sys.executable, "sync.py", "--days", str(days)],
                capture_output=True, text=True,
                cwd=os.path.join(os.path.dirname(__file__), ".."),
            )
        if result.returncode == 0:
            st.success("Готово!")
        else:
            st.error(result.stderr[-400:])
        st.rerun()
    
    st.caption("Garmin · FatSecret")

# Навигация по страницам
if page == "📊 Главная":
    from app_pages.home import render
    render(days=days)
elif page == "🏃 Тренировки":
    # Временно используем exec для страниц с цифрами
    exec(open(os.path.join(os.path.dirname(__file__), "app_pages/1_workouts.py")).read())
elif page == "🏅 Бег":
    exec(open(os.path.join(os.path.dirname(__file__), "app_pages/2_running.py")).read())
elif page == "🥗 Питание":
    exec(open(os.path.join(os.path.dirname(__file__), "app_pages/3_nutrition.py")).read())
elif page == "😴 Сон":
    exec(open(os.path.join(os.path.dirname(__file__), "app_pages/4_sleep.py")).read())

from app_pages.home import render
render(days=days)
