"""個人成績の表示用グラフ。データ取得や集計ルールには依存しない。"""

import html
import math

import pandas as pd
import plotly.graph_objects as go


def _chart_base(rows: pd.DataFrame, y_label: str) -> go.Figure:
    count = len(rows)
    step = max(1, math.ceil(count / 5))
    ticks = sorted(set(range(0, count, step)) | ({count - 1} if count else set()))
    labels = [f"第{int(value)}回" for value in rows["競技ID"]]
    figure = go.Figure()
    figure.update_layout(
        height=320,
        margin=dict(l=44, r=12, t=30, b=45),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=dict(size=14, color="#16332b", family="sans-serif"),
        legend=dict(orientation="h", x=0, y=1.15, font=dict(size=13)),
        hoverlabel=dict(font_size=14, bgcolor="#ffffff"),
        hovermode="closest",
        # False allows a second synthetic mouse event to clear touch tooltips in newer Plotly.
        # Keep the gesture handler active; fixedrange below prevents the axes from moving.
        dragmode="pan",
        xaxis=dict(
            title=None,
            tickmode="array",
            tickvals=ticks,
            ticktext=[labels[index] for index in ticks],
            tickfont=dict(size=12),
            range=[-.5, max(.5, count - .5)],
            fixedrange=True,
            showgrid=False,
            zeroline=False,
        ),
        yaxis=dict(
            title=dict(text=y_label, font=dict(size=13)),
            tickfont=dict(size=12),
            gridcolor="#e4eae1",
            zeroline=False,
            fixedrange=True,
        ),
    )
    return figure


def _add_series(figure: go.Figure, rows: pd.DataFrame, column: str, label: str, color: str) -> None:
    values = pd.to_numeric(rows[column], errors="coerce")
    details = [
        [
            html.escape(str(date)[:10]) if pd.notna(date) else "日付未登録",
            html.escape(str(course)) if pd.notna(course) else "コース未登録",
            f"第{int(round_id)}回",
        ]
        for date, course, round_id in rows[["日付", "コース", "競技ID"]].itertuples(index=False, name=None)
    ]
    figure.add_trace(go.Scatter(
        x=list(range(len(rows))),
        y=[float(value) if pd.notna(value) else None for value in values],
        mode="lines+markers",
        name=label,
        line=dict(color=color, width=2.5),
        marker=dict(size=10, color=color),
        connectgaps=False,
        customdata=details,
        hovertemplate=(
            "%{customdata[2]} · %{customdata[0]}<br>%{customdata[1]}<br>"
            + label + " %{y}<extra></extra>"
        ),
    ))


def build_score_chart(rows: pd.DataFrame, mean_net: float) -> go.Figure:
    """渡されたラウンド順でグロスとネットを表示する。平均線は呼び出し元の値を使用する。"""
    figure = _chart_base(rows, "スコア")
    _add_series(figure, rows, "_gross", "グロス", "#a77c22")
    _add_series(figure, rows, "ネットスコア", "ネット", "#0e6b4f")
    if pd.notna(mean_net):
        figure.add_hline(y=float(mean_net), line_dash="dot", line_color="#799787")
    return figure


def build_handicap_chart(rows: pd.DataFrame) -> go.Figure:
    """手入力されたハンディキャップの記録を表示する。"""
    figure = _chart_base(rows, "HC")
    _add_series(figure, rows, "ハンディキャップ", "ハンディキャップ", "#0e6b4f")
    figure.update_layout(showlegend=False, height=280)
    return figure
