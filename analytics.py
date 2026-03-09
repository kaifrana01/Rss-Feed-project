import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta

from database import get_connection

COLORS = [
    "#6366f1", "#06b6d4", "#f59e0b", "#10b981",
    "#ef4444", "#8b5cf6", "#ec4899", "#14b8a6",
]

_DARK = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Space Mono, monospace", color="#64748b", size=11),
    margin=dict(l=48, r=16, t=16, b=48),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="#1e2d45", borderwidth=1,
                font=dict(color="#94a3b8")),
    xaxis=dict(gridcolor="#1e2d45", linecolor="#1e2d45", tickfont=dict(color="#64748b")),
    yaxis=dict(gridcolor="#1e2d45", linecolor="#1e2d45", tickfont=dict(color="#64748b")),
)

_LIGHT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Space Mono, monospace", color="#475569", size=11),
    margin=dict(l=48, r=16, t=16, b=48),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="#e2e8f0", borderwidth=1,
                font=dict(color="#475569")),
    xaxis=dict(gridcolor="#e2e8f0", linecolor="#cbd5e1", tickfont=dict(color="#475569")),
    yaxis=dict(gridcolor="#e2e8f0", linecolor="#cbd5e1", tickfont=dict(color="#475569")),
)

_CFG = dict(displayModeBar=False, responsive=True)


def _layout(theme: str) -> dict:
    return _DARK if theme == "dark" else _LIGHT


def _to_html(fig) -> str:
    return fig.to_html(full_html=False, include_plotlyjs=False, config=_CFG)


def _empty(h: int = 250, theme: str = "dark") -> str:
    color = "#64748b" if theme == "dark" else "#94a3b8"
    fig = go.Figure()
    fig.add_annotation(
        text="No data yet — click Fetch Now",
        xref="paper", yref="paper", x=0.5, y=0.5,
        showarrow=False, font=dict(color=color, size=13),
    )
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=0, r=0, t=0, b=0), height=h)
    return _to_html(fig)


def load_dataframe() -> pd.DataFrame:
    conn = get_connection()
    df   = pd.read_sql_query("SELECT * FROM articles ORDER BY published_at DESC", conn)
    conn.close()

    if df.empty:
        return df

    df["published_at"] = pd.to_datetime(df["published_at"], errors="coerce", utc=True)
    df["published_at"] = df["published_at"].dt.tz_localize(None)
    df["date"]  = df["published_at"].dt.date
    df["week"]  = df["published_at"].dt.to_period("W").apply(
        lambda r: str(r.start_time.date()) if pd.notna(r) else None
    )
    df["month"] = df["published_at"].dt.to_period("M").apply(
        lambda r: str(r) if pd.notna(r) else None
    )
    df["year"]  = df["published_at"].dt.year
    df["hour"]  = df["published_at"].dt.hour
    df["created_at"]   = pd.to_datetime(df["created_at"], errors="coerce", utc=True)
    df["created_at"]   = df["created_at"].dt.tz_localize(None)
    df["fetched_date"] = df["created_at"].dt.date
    return df


def get_summary(df: pd.DataFrame) -> dict:
    if df.empty:
        return dict(total_posts=0, total_keywords=0, total_platforms=0,
                    latest_fetch="No data yet", today_count=0, this_week_count=0)
    today      = datetime.utcnow().date()
    week_start = today - timedelta(days=today.weekday())
    return dict(
        total_posts=int(len(df)),
        total_keywords=int(df["keyword"].nunique()),
        total_platforms=int(df["platform"].nunique()),
        latest_fetch=str(df["published_at"].max())[:16],
        today_count=int((df["fetched_date"] == today).sum()),
        this_week_count=int((df["fetched_date"] >= week_start).sum()),
    )


def get_numpy_stats(df: pd.DataFrame) -> dict:
    blank = dict(mean_daily="—", std_daily="—", max_daily="—",
                 min_daily="—", median_daily="—", percentile_75="—", percentile_90="—")
    if df.empty:
        return blank
    daily = df.groupby("date").size().values.astype(float)
    return dict(
        mean_daily=round(float(np.mean(daily)), 2),
        std_daily=round(float(np.std(daily)), 2),
        max_daily=int(np.max(daily)),
        min_daily=int(np.min(daily)),
        median_daily=round(float(np.median(daily)), 2),
        percentile_75=round(float(np.percentile(daily, 75)), 2),
        percentile_90=round(float(np.percentile(daily, 90)), 2),
    )


def chart_daily(df: pd.DataFrame, theme: str = "dark") -> str:
    if df.empty:
        return _empty(290, theme)
    cutoff = datetime.utcnow().date() - timedelta(days=30)
    series = df[df["date"] >= cutoff].groupby("date").size()
    idx    = pd.date_range(cutoff, datetime.utcnow().date(), freq="D").date
    series = series.reindex(idx, fill_value=0)
    fig    = go.Figure()
    fig.add_trace(go.Scatter(
        x=list(series.index), y=list(series.values),
        mode="lines+markers", fill="tozeroy",
        line=dict(color="#6366f1", width=2),
        fillcolor="rgba(99,102,241,0.15)",
        marker=dict(size=4, color="#6366f1"),
        name="Daily",
    ))
    fig.update_layout(**_layout(theme), height=290, showlegend=False)
    return _to_html(fig)


def chart_weekly(df: pd.DataFrame, theme: str = "dark") -> str:
    if df.empty:
        return _empty(290, theme)
    series = df.groupby("week").size().tail(12)
    fig    = go.Figure()
    fig.add_trace(go.Scatter(
        x=list(series.index), y=list(series.values),
        mode="lines+markers", fill="tozeroy",
        line=dict(color="#06b6d4", width=2),
        fillcolor="rgba(6,182,212,0.15)",
        marker=dict(size=4, color="#06b6d4"),
        name="Weekly",
    ))
    fig.update_layout(**_layout(theme), height=290, showlegend=False)
    return _to_html(fig)


def chart_monthly(df: pd.DataFrame, theme: str = "dark") -> str:
    if df.empty:
        return _empty(290, theme)
    sub    = df.dropna(subset=["month"])
    series = sub.groupby("month").size().tail(12)
    fig    = go.Figure()
    fig.add_trace(go.Scatter(
        x=list(series.index), y=list(series.values),
        mode="lines+markers",
        fill="tozeroy",
        line=dict(color="#f59e0b", width=2),
        fillcolor="rgba(245,158,11,0.15)",
        marker=dict(size=5, color="#f59e0b"),
        name="Monthly",
    ))
    fig.update_layout(**_layout(theme), height=290, showlegend=False)
    return _to_html(fig)


def chart_yearly(df: pd.DataFrame, theme: str = "dark") -> str:
    if df.empty:
        return _empty(290, theme)
    series = df.groupby("year").size().sort_index()
    years  = [str(int(y)) for y in series.index]
    counts = list(series.values)

    fig = go.Figure()
    if len(series) == 1:
        fig.add_trace(go.Bar(
            x=years, y=counts,
            marker_color=COLORS,
            text=counts,
            textposition="outside",
            name="Yearly",
        ))
    else:
        fig.add_trace(go.Scatter(
            x=years, y=counts,
            mode="lines+markers+text",
            line=dict(color="#10b981", width=2),
            marker=dict(size=8, color="#10b981"),
            fill="tozeroy",
            fillcolor="rgba(16,185,129,0.15)",
            text=counts,
            textposition="top center",
            name="Yearly",
        ))

    layout = {**_layout(theme),
              "height": 290,
              "showlegend": False,
              "xaxis": {**_layout(theme)["xaxis"],
                        "type": "category",
                        "tickmode": "array",
                        "tickvals": years,
                        "ticktext": years}}
    fig.update_layout(**layout)
    return _to_html(fig)


def chart_kw_trend(df: pd.DataFrame, theme: str = "dark") -> str:
    if df.empty:
        return _empty(255, theme)
    sub = df.dropna(subset=["date"]).copy()
    if sub.empty:
        return _empty(255, theme)
    cutoff = datetime.utcnow().date() - timedelta(days=30)
    recent = sub[sub["date"] >= cutoff]
    sub    = recent if not recent.empty else sub
    pivot  = sub.groupby(["date", "keyword"]).size().unstack(fill_value=0)
    if pivot.empty:
        return _empty(255, theme)
    fig = go.Figure()
    for i, kw in enumerate(pivot.columns):
        fig.add_trace(go.Scatter(
            x=list(pivot.index),
            y=list(pivot[kw].values),
            mode="lines+markers",
            name=kw,
            line=dict(color=COLORS[i % len(COLORS)], width=2),
            marker=dict(size=3, color=COLORS[i % len(COLORS)]),
        ))
    fig.update_layout(**_layout(theme), height=255)
    return _to_html(fig)


def chart_hourly(df: pd.DataFrame, theme: str = "dark") -> str:
    if df.empty:
        return _empty(255, theme)
    counts = df.groupby("hour").size().reindex(range(24), fill_value=0)
    fig    = go.Figure()
    fig.add_trace(go.Bar(
        x=[f"{h:02d}:00" for h in range(24)],
        y=list(counts.values),
        marker_color="rgba(99,102,241,0.75)",
        name="Articles",
    ))
    fig.update_layout(**_layout(theme), height=255, showlegend=False)
    return _to_html(fig)


def chart_platform_pie(df: pd.DataFrame, theme: str = "dark") -> str:
    if df.empty:
        return _empty(255, theme)
    counts = df["platform"].value_counts()
    border = "#0f172a" if theme == "dark" else "#ffffff"
    fig    = go.Figure()
    fig.add_trace(go.Pie(
        labels=counts.index.tolist(),
        values=counts.values.tolist(),
        hole=0.60,
        marker=dict(colors=COLORS[:len(counts)],
                    line=dict(color=border, width=2)),
    ))
    base = _layout(theme)
    fig.update_layout(**{**base, "margin": dict(l=8, r=8, t=8, b=8), "height": 255})
    return _to_html(fig)


def chart_kw_bar(df: pd.DataFrame, theme: str = "dark") -> str:
    if df.empty:
        return _empty(255, theme)
    counts = df["keyword"].value_counts()
    fig    = go.Figure()
    fig.add_trace(go.Bar(
        x=counts.values.tolist(),
        y=counts.index.tolist(),
        orientation="h",
        marker_color=COLORS[:len(counts)],
        name="Articles",
    ))
    fig.update_layout(**_layout(theme), height=255, showlegend=False)
    return _to_html(fig)


def chart_heatmap(df: pd.DataFrame, theme: str = "dark") -> str:
    if df.empty:
        return _empty(275, theme)
    pivot   = df.pivot_table(index="keyword", columns="platform",
                             values="id", aggfunc="count", fill_value=0)
    zero    = "#0d1424" if theme == "dark" else "#f1f5f9"
    txt_col = "#e2e8f0" if theme == "dark" else "#1e293b"
    fig     = go.Figure()
    fig.add_trace(go.Heatmap(
        z=pivot.values.tolist(),
        x=pivot.columns.tolist(),
        y=pivot.index.tolist(),
        colorscale=[[0, zero], [1, "#6366f1"]],
        showscale=True,
        text=pivot.values.tolist(),
        texttemplate="%{text}",
        textfont=dict(color=txt_col, size=11),
    ))
    base   = _layout(theme)
    layout = {**base,
              "margin": dict(l=130, r=16, t=16, b=80),
              "height": 275,
              "xaxis": {**base["xaxis"], "side": "bottom", "tickangle": -30}}
    fig.update_layout(**layout)
    return _to_html(fig)


def get_recent_articles(df: pd.DataFrame, n: int = 100,
                        platform: str = "", keyword: str = "", q: str = "") -> list:
    if df.empty:
        return []
    sub = df[["title", "source_name", "platform", "keyword", "published_at", "url"]].copy()
    if platform:
        sub = sub[sub["platform"] == platform]
    if keyword:
        sub = sub[sub["keyword"] == keyword]
    if q:
        sub = sub[sub["title"].str.lower().str.contains(q.lower(), na=False)]
    sub = sub.head(n)
    sub["published_at"] = sub["published_at"].astype(str).str[:16]
    return sub.fillna("").to_dict(orient="records")


def get_keyword_stats(df: pd.DataFrame) -> list:
    if df.empty:
        return []
    counts = df["keyword"].value_counts()
    total  = counts.sum()
    return [
        dict(keyword=kw, count=int(cnt),
             pct=round(cnt / total * 100, 1),
             color=COLORS[i % len(COLORS)])
        for i, (kw, cnt) in enumerate(counts.items())
    ]


def get_all_analytics(theme: str = "dark", period: str = "daily",
                      platform: str = "", keyword: str = "", q: str = "") -> dict:
    df = load_dataframe()

    trend = {
        "daily":   chart_daily(df, theme),
        "weekly":  chart_weekly(df, theme),
        "monthly": chart_monthly(df, theme),
        "yearly":  chart_yearly(df, theme),
    }.get(period, chart_daily(df, theme))

    return dict(
        summary=get_summary(df),
        numpy_stats=get_numpy_stats(df),
        chart_trend=trend,
        chart_kw_trend=chart_kw_trend(df, theme),
        chart_hourly=chart_hourly(df, theme),
        chart_platform=chart_platform_pie(df, theme),
        chart_kw_bar=chart_kw_bar(df, theme),
        chart_heatmap=chart_heatmap(df, theme),
        recent_articles=get_recent_articles(df, 100, platform, keyword, q),
        keyword_stats=get_keyword_stats(df),
    )