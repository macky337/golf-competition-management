"""Member-page browser journeys using only APP_TEST_MODE fictional data."""

from __future__ import annotations

from urllib.parse import urlparse

import pytest
from playwright.sync_api import expect, sync_playwright

from test_browser_login import ARTIFACT_DIR, FAKE_MEMBER_PASSWORD, streamlit_url


def _assert_no_streamlit_exception(page) -> None:
    assert page.locator('[data-testid="stException"]').count() == 0
    assert page.locator("text=Traceback").count() == 0


def _assert_member_design(page, width) -> None:
    expect(page.locator(".club-brand")).to_be_visible()
    expect(page.locator(".stApp")).to_have_css("background-color", "rgb(246, 245, 239)")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    for selector in (".club-brand", ".st-key-stats_selection", ".dashboard-hero", ".club-table-scroll", ".club-page-heading", ".club-latest", ".club-record"):
        for element in page.locator(selector).all():
            if not element.is_visible():
                continue
            box = element.bounding_box()
            assert box is not None and box["x"] >= 0 and box["x"] + box["width"] <= width + 1
    clipping = page.locator('button').evaluate_all(
        "buttons => buttons.filter(b => b.getClientRects().length && b.scrollWidth > b.clientWidth + 1).map(b => b.innerText)"
    )
    assert not clipping, clipping


@pytest.mark.parametrize("engine", ["chromium", "webkit"])
@pytest.mark.parametrize(
    ("name", "viewport"),
    [
        ("desktop", {"width": 1280, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
        ("small-mobile", {"width": 375, "height": 844}),
    ],
)
def test_member_pages_render_with_fictional_data(streamlit_url, name, viewport, engine):
    """Log in, visit every member page, and log out without external traffic."""
    external_requests: list[str] = []
    page_errors: list[str] = []
    console_errors: list[str] = []

    with sync_playwright() as playwright:
        browser = getattr(playwright, engine).launch()
        context = browser.new_context(
            viewport=viewport, has_touch=viewport["width"] < 640, is_mobile=viewport["width"] < 640
        )
        page = context.new_page()

        def record_request(request) -> None:
            host = urlparse(request.url).hostname
            if host not in {"127.0.0.1", "localhost", None}:
                external_requests.append(request.url)

        page.on("request", record_request)
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        page.on(
            "console",
            lambda message: console_errors.append(message.text) if message.type == "error" else None,
        )

        response = page.goto(streamlit_url, wait_until="domcontentloaded")
        assert response is not None and response.ok
        expect(page.get_by_text("会員ログイン", exact=True)).to_be_visible(timeout=20_000)
        page.get_by_label("パスワード", exact=True).fill(FAKE_MEMBER_PASSWORD)
        page.get_by_role("button", name="ログイン", exact=True).click()

        expect(page.get_by_role("button", name="個人成績を見る", exact=True)).to_be_visible(timeout=20_000)
        _assert_no_streamlit_exception(page)
        _assert_member_design(page, viewport["width"])
        page.screenshot(path=str(ARTIFACT_DIR / f"member-{engine}-{name}-dashboard.png"), full_page=True)

        page.get_by_role("button", name="個人成績を見る", exact=True).click()
        expect(page.get_by_role("heading", name="個人成績", exact=True)).to_be_visible(timeout=20_000)
        player_selector = page.get_by_role("combobox", name="成績を表示する会員", exact=True)
        expect(player_selector).to_have_value("")
        expect(page.get_by_text("テスト 太郎 さんのゴルフノート", exact=True)).to_have_count(0)
        _assert_member_design(page, viewport["width"])
        expect(page.get_by_role("button", name="成績を表示", exact=True)).to_have_css("background-color", "rgb(14, 107, 79)")
        page.screenshot(path=str(ARTIFACT_DIR / f"member-{engine}-{name}-stats-selection.png"), full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.get_by_role("button", name="成績を表示", exact=True).click()
        expect(page.get_by_text("成績を表示する会員を選択してください。", exact=True)).to_be_visible()
        _assert_no_streamlit_exception(page)
        player_selector.click()
        page.get_by_role("option", name="テスト 太郎", exact=True).click()
        expect(page.get_by_text("テスト 太郎 さんのゴルフノート", exact=True)).to_have_count(0)
        page.get_by_role("button", name="成績を表示", exact=True).click()
        expect(page.get_by_text("テスト 太郎 さんのゴルフノート", exact=True)).to_be_visible(timeout=20_000)
        _assert_no_streamlit_exception(page)
        _assert_member_design(page, viewport["width"])
        expect(page.get_by_role("heading", name="直近の成績", exact=True)).to_be_visible()
        expect(page.locator(".club-latest-values strong")).to_have_text(["80", "70", "2位"])
        cards = page.locator(".club-metrics .dashboard-status-card")
        expect(cards).to_have_count(4)
        boxes = [card.bounding_box() for card in cards.all()]
        assert page.locator(".club-latest").bounding_box()["y"] < boxes[0]["y"]
        assert boxes[0]["x"] < boxes[1]["x"]
        if viewport["width"] < 640:
            assert boxes[0]["y"] + boxes[0]["height"] + 8 <= boxes[2]["y"]
        else:
            assert abs(boxes[0]["y"] - boxes[3]["y"]) < 2
        page.screenshot(path=str(ARTIFACT_DIR / f"member-{engine}-{name}-stats.png"), full_page=True)
        page.locator(".club-metrics").scroll_into_view_if_needed()
        page.screenshot(path=str(ARTIFACT_DIR / f"member-{engine}-{name}-stats-summary.png"), full_page=True)
        page.get_by_role("tab", name="スコア推移", exact=True).click()
        expect(page.locator(".st-key-stats_score_chart")).to_be_visible()
        score_chart = page.locator(".st-key-stats_score_chart .js-plotly-plot")
        expect(page.get_by_text("The keyword arguments have been deprecated", exact=False)).to_have_count(0)
        expect(score_chart.locator(".scatterlayer .trace")).to_have_count(2)
        plot_area = score_chart.locator(".nsewdrag").first
        plot_area.scroll_into_view_if_needed()
        point = score_chart.locator(".scatterlayer .trace").first.locator(".point").last
        expect(point).to_be_visible()
        point_box = point.bounding_box()
        area_box = plot_area.bounding_box()
        assert point_box is not None and area_box is not None
        position = {
            "x": point_box["x"] + point_box["width"] / 2 - area_box["x"],
            "y": point_box["y"] + point_box["height"] / 2 - area_box["y"],
        }
        if viewport["width"] < 640:
            plot_area.tap(position=position)
        else:
            plot_area.hover(position=position)
        expect(score_chart.locator(".hoverlayer")).to_contain_text("モックレイクGC")
        assert float(score_chart.locator(".xtick text").first.evaluate("node => getComputedStyle(node).fontSize").removesuffix("px")) >= 12
        page.get_by_text("すべて", exact=True).click()
        expect(page.get_by_role("radio", name="すべて", exact=True)).to_be_checked()
        page.get_by_text("ハンディキャップの推移", exact=True).click()
        expect(page.locator(".st-key-stats_handicap_chart .js-plotly-plot")).to_be_visible()
        expect(page.locator(".st-key-stats_handicap_chart")).to_have_css("background-color", "rgb(255, 255, 255)")
        _assert_member_design(page, viewport["width"])
        page.screenshot(path=str(ARTIFACT_DIR / f"member-{engine}-{name}-stats-trends.png"), full_page=True)
        page.get_by_role("tab", name="成績履歴", exact=True).click()
        expect(page.locator(".club-record-list .club-record")).to_have_count(2)
        expect(page.locator(".club-record-list .club-record").first).to_contain_text("2026-06-14")
        expect(page.locator(".club-record-list .club-record").first).to_contain_text("モックレイクGC")
        page.get_by_text("成績表を開く", exact=True).click()
        expect(page.locator(".club-table")).to_be_visible()
        _assert_member_design(page, viewport["width"])
        page.screenshot(path=str(ARTIFACT_DIR / f"member-{engine}-{name}-stats-history.png"), full_page=True)
        page.get_by_role("button", name="会員を選び直す", exact=True).click()
        expect(page.get_by_role("heading", name="個人成績", exact=True)).to_be_visible()
        expect(player_selector).to_have_value("")
        page.get_by_role("button", name="成績を表示", exact=True).click()
        expect(page.get_by_text("成績を表示する会員を選択してください。", exact=True)).to_be_visible()
        player_selector.click()
        page.get_by_role("option", name="テスト 花子", exact=True).click()
        page.get_by_role("button", name="成績を表示", exact=True).click()
        expect(page.get_by_text("テスト 花子 さんのゴルフノート", exact=True)).to_be_visible(timeout=20_000)
        page.get_by_role("button", name="← メイン画面へ", exact=True).click()
        expect(page.get_by_role("button", name="個人成績を見る", exact=True)).to_be_visible(timeout=20_000)
        page.get_by_role("button", name="個人成績を見る", exact=True).click()
        expect(page.get_by_role("heading", name="個人成績", exact=True)).to_be_visible()
        expect(player_selector).to_have_value("")
        page.get_by_role("button", name="成績を表示", exact=True).click()
        expect(page.get_by_text("成績を表示する会員を選択してください。", exact=True)).to_be_visible()
        page.get_by_role("button", name="← メイン画面へ", exact=True).click()

        page.get_by_role("button", name="競技結果を見る", exact=True).click()
        expect(page.locator(".dashboard-section-label", has_text="完全順位表")).to_be_visible(timeout=20_000)
        expect(page.get_by_role("heading", name="第55回 競技結果", exact=True)).to_be_visible(timeout=20_000)
        expect(page.locator(".dashboard-hero p", has_text="モックレイクGC")).to_be_visible(timeout=20_000)
        _assert_no_streamlit_exception(page)
        _assert_member_design(page, viewport["width"])
        page.screenshot(path=str(ARTIFACT_DIR / f"member-{engine}-{name}-results.png"), full_page=True)
        page.get_by_role("button", name="← メイン画面へ", exact=True).click()
        expect(page.get_by_role("button", name="個人成績を見る", exact=True)).to_be_visible(timeout=20_000)

        page.get_by_role("button", name="ランキング", exact=True).click()
        expect(page.get_by_role("heading", name="88会ランキング", exact=True)).to_be_visible()
        expect(page.get_by_text("実力系ランキング", exact=True)).to_be_visible(timeout=20_000)
        expect(page.get_by_role("heading", name="ベスグロ回数", exact=True)).to_be_visible(timeout=20_000)
        expect(page.get_by_text("優勝記録がありません。", exact=True)).not_to_be_visible()
        expect(page.get_by_text("有効なグロススコアがありません。", exact=True)).not_to_be_visible()
        expect(
            page.get_by_text("各コンペの最少グロスを出した回数です。同スコアは全員を数えます。", exact=True)
        ).to_be_visible(timeout=20_000)
        _assert_no_streamlit_exception(page)
        _assert_member_design(page, viewport["width"])
        expect(page.locator(".st-key-ranking_filters")).to_have_css("background-color", "rgb(255, 255, 255)")
        expect(page.locator('[class*="st-key-ranking_card_"]').first).to_have_css("background-color", "rgb(255, 255, 255)")
        page.screenshot(path=str(ARTIFACT_DIR / f"member-{engine}-{name}-rankings.png"), full_page=True)
        page.locator('[class*="st-key-ranking_card_"]').first.scroll_into_view_if_needed()
        first_ranking = page.locator('[class*="st-key-ranking_card_"]').first
        expect(first_ranking.locator(".club-record")).to_contain_text("青空 次郎")
        first_ranking.get_by_text("表で見る（全件）", exact=True).click()
        expect(page.get_by_test_id("stDataFrame").first.locator("canvas").first).to_be_visible(timeout=20_000)
        page.screenshot(path=str(ARTIFACT_DIR / f"member-{engine}-{name}-rankings-cards.png"), full_page=True)
        period = page.locator(".st-key-ranking_filters").get_by_role("combobox")
        period.click()
        page.get_by_role("option", name="2026", exact=True).click()
        expect(page.get_by_text("対象期間：2026。フィルターを変更すると、すべてのランキング・賞・コース別成績へ反映されます。", exact=True)).to_be_visible()
        for tab_name, heading in (
            ("安定感", "トップ3率"),
            ("記録・賞", "ベストグロス"),
            ("コース", "コース別成績"),
            ("年度別", "年間優勝回数"),
        ):
            page.get_by_role("tab", name=tab_name, exact=True).click()
            expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
            _assert_no_streamlit_exception(page)
            _assert_member_design(page, viewport["width"])
        page.get_by_role("heading", name="年間優勝回数", exact=True).scroll_into_view_if_needed()
        page.screenshot(path=str(ARTIFACT_DIR / f"member-{engine}-{name}-rankings-yearly.png"), full_page=True)
        page.get_by_role("button", name="← メイン画面へ", exact=True).click()
        expect(page.get_by_role("button", name="個人成績を見る", exact=True)).to_be_visible(timeout=20_000)

        page.get_by_role("button", name="↗ ログアウト", exact=True).click()
        expect(page.get_by_text("会員ログイン", exact=True)).to_be_visible(timeout=20_000)
        _assert_no_streamlit_exception(page)
        page.screenshot(path=str(ARTIFACT_DIR / f"member-{engine}-{name}-logout.png"), full_page=True)

        context.close()
        browser.close()

    assert not external_requests, f"Unexpected external request(s): {external_requests}"
    assert not page_errors, f"JavaScript page error(s): {page_errors}"
    assert not console_errors, f"JavaScript console error(s): {console_errors}"
