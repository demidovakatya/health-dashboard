"""
dashboard/components/charts.py — переиспользуемые Plotly графики.
"""
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np

PALETTE = px.colors.qualitative.Set2
BG = "rgba(0,0,0,0)"
GRID = "rgba(128,128,128,0.15)"


def _base_layout(fig, title="", height=350):
    fig.update_layout(
        title=title,
        height=height,
        paper_bgcolor=BG,
        plot_bgcolor=BG,
        font=dict(size=13),
        margin=dict(l=10, r=10, t=40 if title else 10, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=True, gridcolor=GRID, zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=False)
    return fig


def line_chart(df: pd.DataFrame, x: str, y: str | list, title="", height=300,
               labels: dict = None, colors=None) -> go.Figure:
    ys = [y] if isinstance(y, str) else y
    colors = colors or PALETTE
    fig = go.Figure()
    for i, col in enumerate(ys):
        if col not in df.columns:
            continue
        name = (labels or {}).get(col, col)
        fig.add_trace(go.Scatter(
            x=df[x], y=df[col], name=name,
            mode="lines+markers",
            line=dict(color=colors[i % len(colors)], width=2),
            marker=dict(size=5),
        ))
    return _base_layout(fig, title, height)


def bar_chart(df: pd.DataFrame, x: str, y: str, title="", height=300,
              color=None, orientation="v") -> go.Figure:
    fig = go.Figure(go.Bar(
        x=df[x] if orientation == "v" else df[y],
        y=df[y] if orientation == "v" else df[x],
        marker_color=color or PALETTE[0],
        orientation=orientation,
    ))
    return _base_layout(fig, title, height)


def stacked_bar(df: pd.DataFrame, x: str, ys: list, title="", height=300,
                labels: dict = None, colors=None) -> go.Figure:
    colors = colors or PALETTE
    fig = go.Figure()
    for i, col in enumerate(ys):
        if col not in df.columns:
            continue
        fig.add_trace(go.Bar(
            x=df[x], y=df[col],
            name=(labels or {}).get(col, col),
            marker_color=colors[i % len(colors)],
        ))
    fig.update_layout(barmode="stack")
    return _base_layout(fig, title, height)


def sleep_stages_chart(df: pd.DataFrame, height=320) -> go.Figure:
    colors = {"deep_hours": "#3B5BDB", "rem_hours": "#7950F2",
              "light_hours": "#74C0FC", "awake_min": "#FFD43B"}
    labels = {"deep_hours": "Глубокий", "rem_hours": "REM",
              "light_hours": "Лёгкий", "awake_min": "Бодрствование"}
    fig = go.Figure()
    for col, color in colors.items():
        if col not in df.columns:
            continue
        fig.add_trace(go.Bar(
            x=df["date"], y=df[col],
            name=labels[col],
            marker_color=color,
        ))
    fig.update_layout(barmode="stack")
    return _base_layout(fig, "Фазы сна", height)


def donut_chart(labels: list, values: list, title="", height=280) -> go.Figure:
    fig = go.Figure(go.Pie(
        labels=labels, values=values,
        hole=0.55,
        marker_colors=PALETTE,
        textinfo="label+percent",
    ))
    return _base_layout(fig, title, height)


def heatmap_calendar(df: pd.DataFrame, date_col: str, value_col: str,
                     title="", height=200) -> go.Figure:
    """Тепловая карта: дни × недели (Calendar-style)."""
    df = df.copy()
    df["date"] = pd.to_datetime(df[date_col])
    df["dow"] = df["date"].dt.dayofweek
    df["week"] = df["date"].dt.isocalendar().week.astype(int)
    pivot = df.pivot_table(index="dow", columns="week", values=value_col, aggfunc="mean")

    fig = go.Figure(go.Heatmap(
        z=pivot.values,
        x=pivot.columns.tolist(),
        y=["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"],
        colorscale="RdYlGn",
        showscale=True,
    ))
    return _base_layout(fig, title, height)


def scatter_with_trend(df: pd.DataFrame, x: str, y: str,
                       title="", height=320, color_col: str = None) -> go.Figure:
    df_clean = df[[x, y]].dropna()
    fig = px.scatter(
        df_clean, x=x, y=y,
        color=df[color_col] if color_col and color_col in df else None,
        trendline="ols",
        color_continuous_scale=px.colors.sequential.Viridis,
    )
    fig.update_traces(marker=dict(size=7, opacity=0.7))
    return _base_layout(fig, title, height)


def macro_pie(calories: float, protein_g: float, carbs_g: float, fat_g: float) -> go.Figure:
    prot_cal = protein_g * 4
    carb_cal = carbs_g * 4
    fat_cal = fat_g * 9
    total = prot_cal + carb_cal + fat_cal or 1
    return donut_chart(
        ["Белки", "Углеводы", "Жиры"],
        [prot_cal / total * 100, carb_cal / total * 100, fat_cal / total * 100],
        title="Макронутриенты (% калорий)",
    )


def hr_zone_bar(avg_hr: float, max_hr: float = 190) -> go.Figure:
    """Простая визуализация зон пульса."""
    zones = [
        ("Зона 1 (восстановление)", 0, 0.60),
        ("Зона 2 (жиросжигание)", 0.60, 0.70),
        ("Зона 3 (аэробная)", 0.70, 0.80),
        ("Зона 4 (анаэробная)", 0.80, 0.90),
        ("Зона 5 (макс.)", 0.90, 1.0),
    ]
    colors = ["#51CF66", "#94D82D", "#FFD43B", "#FF922B", "#F03E3E"]
    fig = go.Figure()
    for (name, lo, hi), color in zip(zones, colors):
        fig.add_trace(go.Bar(
            x=[name], y=[(hi - lo) * max_hr],
            base=[lo * max_hr],
            marker_color=color,
            name=name, showlegend=False,
        ))
    if avg_hr:
        fig.add_hline(y=avg_hr, line_dash="dash", line_color="white",
                      annotation_text=f"avg {avg_hr:.0f} bpm")
    return _base_layout(fig, "Зоны пульса", 280)
