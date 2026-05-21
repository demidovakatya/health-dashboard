"""
dashboard/components/metrics.py — карточки метрик для Streamlit.
"""
import streamlit as st
import pandas as pd


def kpi_row(metrics: list[dict]):
    """
    Отображает ряд KPI карточек.
    metrics = [{"label": "Шаги", "value": "8 432", "delta": "+12%", "help": "..."}]
    """
    cols = st.columns(len(metrics))
    for col, m in zip(cols, metrics):
        with col:
            st.metric(
                label=m.get("label", ""),
                value=m.get("value", "—"),
                delta=m.get("delta"),
                help=m.get("help"),
            )


def insight_card(title: str, text: str, emoji: str = "💡", color: str = "#1e3a5f"):
    st.markdown(
        f"""
        <div style="
            background:{color}22;
            border-left: 4px solid {color};
            border-radius: 8px;
            padding: 12px 16px;
            margin: 8px 0;
        ">
            <b>{emoji} {title}</b><br>
            <span style="font-size:0.92em">{text}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def data_table(df: pd.DataFrame, col_rename: dict = None, max_rows: int = 50):
    """Красивая таблица с переименованием колонок."""
    view = df.head(max_rows).copy()
    if col_rename:
        view = view.rename(columns=col_rename)
    st.dataframe(view, use_container_width=True, hide_index=True)


def no_data_warning(source: str = ""):
    st.warning(
        f"Нет данных{' для ' + source if source else ''}. "
        "Запустите `python sync.py` для загрузки.",
        icon="⚠️",
    )
