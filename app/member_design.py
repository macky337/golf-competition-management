"""会員画面の共通スタイルとブランド表示。"""

from pathlib import Path
import html

import streamlit as st


MEMBER_CSS = (Path(__file__).parent / "assets" / "member.css").read_text(encoding="utf-8")


def render_member_title(title: str, description: str) -> None:
    """会員ページの見出しを同じ形式で表示する。"""
    st.markdown(
        f'<div class="dashboard-hero"><h1>{html.escape(title)}</h1>'
        f'<p>{html.escape(description)}</p></div>',
        unsafe_allow_html=True,
    )


def style_member_chart(ax) -> None:
    """成績グラフの軸・罫線を会員画面の配色にそろえる。"""
    ax.set_facecolor("#ffffff")
    ax.figure.set_facecolor("#ffffff")
    ax.tick_params(colors="#586d63")
    ax.yaxis.label.set_color("#16332b")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color("#dce3da")
    ax.spines["left"].set_color("#dce3da")
    ax.grid(axis="y", color="#dce3da", alpha=.7)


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
