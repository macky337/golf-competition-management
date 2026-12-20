"""Local widget checks for chart range and complete-table access."""

import ast
import json
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest


APP_DIR = Path(__file__).resolve().parents[1] / "app"


@pytest.mark.parametrize("missing_net", [False, True])
def test_personal_chart_range_keeps_whole_history_average(missing_net):
    source = (APP_DIR / "app.py").read_text(encoding="utf-8-sig")
    names = {"personal_stats_page", "_navigate", "_dashboard_text", "_valid_dashboard_scores"}
    functions = [ast.get_source_segment(source, node) for node in ast.parse(source).body
                 if isinstance(node, ast.FunctionDef) and node.name in names]
    script = f"import sys\nsys.path.insert(0, {str(APP_DIR)!r})\n"
    script += "import html\nfrom typing import Any\nimport pandas as pd\nimport streamlit as st\n"
    script += "from member_design import record_cards_html, render_member_chart, render_member_metrics, render_member_title\n"
    script += "from member_charts import build_score_chart, build_handicap_chart\n"
    script += "\n\n".join(functions)
    script += '\n\ndef fetch_scores():\n    return st.session_state["scores"]\n'
    script += '\ndef render_html_table(*args, **kwargs):\n    pass\n'
    script += "\npersonal_stats_page()\n"
    scores = pd.DataFrame([{
        "競技ID": index + 1, "日付": f"2026-{index + 1:02}-01" if index < 12 else "2027-01-01",
        "コース": "架空コース", "プレイヤー名": "架空会員",
        "アウトスコア": 40, "インスコア": 40 + index, "合計スコア": 80 + index,
        "ネットスコア": None if missing_net else 70 + index, "ハンディキャップ": 10, "順位": 1,
    } for index in range(13)])
    app = AppTest.from_string(script)
    app.session_state["scores"] = scores
    app.session_state["selected_player_for_stats"] = "架空会員"
    app.run()
    assert not app.exception
    figure = json.loads(app.get("plotly_chart")[0].proto.spec)
    assert len(figure["data"][0]["x"]) == 10
    assert figure["data"][0]["customdata"][0][2] == "第4回"
    if missing_net:
        assert not figure["layout"].get("shapes")
        assert "nan" not in "".join(element.value for element in app.markdown)
    else:
        assert figure["layout"]["shapes"][0]["y0"] == 76
    app.radio(key="personal_chart_range").set_value("すべて").run()
    assert not app.exception
    figure = json.loads(app.get("plotly_chart")[0].proto.spec)
    assert len(figure["data"][0]["x"]) == 13
    assert figure["data"][0]["customdata"][0][2] == "第1回"
    if missing_net:
        assert not figure["layout"].get("shapes")
    else:
        assert figure["layout"]["shapes"][0]["y0"] == 76


def test_ranking_preview_preserves_complete_table_and_precision():
    script = f"import sys\nsys.path.insert(0, {str(APP_DIR)!r})\n"
    script += "import pandas as pd\nfrom rankings import _show_table\n"
    script += '_show_table(pd.DataFrame({"プレイヤー名": [f"架空会員{i}" for i in range(7)], "平均": [71.234] * 7}), "記録なし", {"平均": 2})\n'
    app = AppTest.from_string(script).run()
    assert not app.exception
    markup = "".join(element.value for element in app.markdown)
    assert "架空会員4" in markup and "架空会員5" not in markup
    table = app.dataframe[0].value
    assert table["プレイヤー名"].tolist() == [f"架空会員{i}" for i in range(7)]
    assert table["平均"].tolist() == ["71.23"] * 7
    assert table.index.tolist() == list(range(1, 8))
