"""Charts and record cards use supplied data without DB access or re-ranking."""

import json
from pathlib import Path
import sys

import pandas as pd
import pytest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from member_charts import build_handicap_chart, build_score_chart
from member_design import record_cards_html


@pytest.fixture
def rounds():
    return pd.DataFrame({
        "競技ID": [54, 55, 56],
        "日付": ["2026-04-12", "2026-06-14", "2026-06-14"],
        "コース": ["架空Aコース", "架空Bコース", "架空Cコース"],
        "_gross": [82, 80, 81],
        "ネットスコア": [72, 70, None],
        "ハンディキャップ": [10, 10, None],
    })


def test_score_chart_preserves_rounds_missing_values_and_mean(rounds):
    original = rounds.copy(deep=True)
    figure = build_score_chart(rounds, 71)
    assert list(figure.data[0].x) == [0, 1, 2]
    assert list(figure.data[0].y) == [82, 80, 81]
    assert list(figure.data[1].y) == [72, 70, None]
    assert list(figure.layout.xaxis.ticktext) == ["第54回", "第55回", "第56回"]
    assert figure.layout.shapes[0].y0 == figure.layout.shapes[0].y1 == 71
    assert figure.data[0].customdata[2] == ["2026-06-14", "架空Cコース", "第56回"]
    pd.testing.assert_frame_equal(rounds, original)


@pytest.mark.parametrize("count", [0, 1, 3])
def test_charts_accept_empty_and_single_rounds(rounds, count):
    rows = rounds.head(count)
    score = build_score_chart(rows, float("nan"))
    handicap = build_handicap_chart(rows)
    assert len(score.data[0].x) == count
    assert len(handicap.data[0].x) == count
    assert not score.layout.shapes
    assert json.loads(score.to_json())["layout"]["xaxis"]["fixedrange"] is True
    assert list(handicap.data[0].y) == [10, 10, None][:count]


def test_chart_tooltips_escape_text_and_mark_missing_data(rounds):
    rounds.loc[0, "コース"] = '<img src="bad">'
    rounds.loc[1, "コース"] = None
    rounds.loc[1, "日付"] = None
    figure = build_score_chart(rounds, 71)
    assert figure.data[0].customdata[0][1] == '&lt;img src=&quot;bad&quot;&gt;'
    assert figure.data[0].customdata[1][:2] == ["日付未登録", "コース未登録"]


def test_record_cards_keep_display_order_ties_and_formatted_values():
    frame = pd.DataFrame({"プレイヤー名": ["架空B", "架空A"], "回数": [2, 2], "平均": ["71.50", "72.00"]})
    original = frame.copy(deep=True)
    markup = record_cards_html(frame, numbered=True)
    assert markup.index("架空B") < markup.index("架空A")
    assert markup.count("<strong>2</strong>") == 2
    assert "71.50" in markup and "72.00" in markup
    pd.testing.assert_frame_equal(frame, original)


def test_record_cards_escape_text_show_missing_and_limit_preview():
    frame = pd.DataFrame({"会員": ['<script>bad</script>', "架空B", "架空C"], "記録": [None, 0, 1]})
    markup = record_cards_html(frame, limit=2)
    assert "&lt;script&gt;bad&lt;/script&gt;" in markup
    assert "<script>" not in markup
    assert "－" in markup and "0.0" in markup
    assert "架空C" not in markup
    assert 'club-record-position' not in markup


def test_record_cards_accept_empty_data():
    assert 'role="listitem"' not in record_cards_html(pd.DataFrame())
