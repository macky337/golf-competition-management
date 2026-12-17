"""会員画面の共通スタイルとブランド表示。"""

from pathlib import Path
import html
import inspect

import pandas as pd
import streamlit as st


MEMBER_CSS = (Path(__file__).parent / "assets" / "member.css").read_text(encoding="utf-8")


def render_member_title(title: str, description: str, compact: bool = False) -> None:
    """会員ページの見出しを同じ形式で表示する。"""
    class_name = "club-page-heading" if compact else "dashboard-hero"
    st.markdown(
        f'<div class="{class_name}"><h1>{html.escape(title)}</h1>'
        f'<p>{html.escape(description)}</p></div>',
        unsafe_allow_html=True,
    )


def render_member_chart(figure, key: str) -> None:
    """対応する公開APIを使って、コンテナ幅でPlotlyを表示する。"""
    if "width" in inspect.signature(st.plotly_chart).parameters:
        sizing = {"width": "stretch"}
    else:
        sizing = {"use_container_width": True}
    st.plotly_chart(
        figure,
        key=key,
        config={"displayModeBar": False, "responsive": True},
        **sizing,
    )


def record_cards_html(df: pd.DataFrame, limit: int = 5, numbered: bool = False) -> str:
    """並び順と表示値を保ったまま、表の各行を読みやすいカードにする。"""
    cards = []
    for position, row in enumerate(df.head(limit).itertuples(index=False, name=None), start=1):
        title = "－" if pd.isna(row[0]) else str(row[0])
        number = f'<span class="club-record-position">{position}</span>' if numbered else ""
        values = "".join(
            '<div><span>' + html.escape(str(column)) + '</span><strong>'
            + html.escape("－" if pd.isna(value) else str(value)) + '</strong></div>'
            for column, value in zip(df.columns[1:], row[1:])
        )
        cards.append(
            f'<article class="club-record" role="listitem">'
            f'<div class="club-record-title">{number}<strong>{html.escape(title)}</strong></div>'
            f'<div class="club-record-values">{values}</div></article>'
        )
    return '<div class="club-record-list" role="list">' + "".join(cards) + '</div>'


def render_member_shell(brand_mark_data_uri: str) -> None:
    """ログイン済みの会員画面で、同じ余白・配色・部品を使用する。"""
    st.markdown(f"<style>{MEMBER_CSS}</style>", unsafe_allow_html=True)
    st.markdown(
        f'<div class="club-brand">'
        f'<img src="{brand_mark_data_uri}" alt="">'
        '<span>88会<span class="club-brand-subtitle">ゴルフコンペ</span></span>'
        '</div>',
        unsafe_allow_html=True,
    )


def render_member_metrics(cards: list[tuple[str, str, str]]) -> None:
    """集計済みの数値をPCでは4列、スマートフォンでは2列で表示する。"""
    items = "".join(
        '<div class="dashboard-status-card">'
        f'<span class="metric-icon" aria-hidden="true">{html.escape(icon)}</span>'
        f'<span>{html.escape(label)}</span><strong>{html.escape(value)}</strong></div>'
        for icon, label, value in cards
    )
    st.markdown(f'<div class="club-metrics">{items}</div>', unsafe_allow_html=True)
