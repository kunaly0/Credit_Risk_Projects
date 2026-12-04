"""Check the demo page runs, scores a loan and shows a stop rule (D-069).

Streamlit's own test tool runs the page without a browser, so this runs in
GitHub CI too.
"""

from streamlit.testing.v1 import AppTest

from src.model.prepare import REPO_ROOT

PAGE = str(REPO_ROOT / "app" / "streamlit_app.py")


def test_page_runs_and_scores_the_typical_loan() -> None:
    page = AppTest.from_file(PAGE, default_timeout=60).run()
    assert not page.exception
    assert not page.error
    assert "618" in " ".join(str(item.proto) for item in page.get("html"))


def test_page_shows_the_credit_score_stop_rule() -> None:
    page = AppTest.from_file(PAGE, default_timeout=60).run()
    page.number_input(key="credit_score").set_value(900).run()
    assert not page.exception
    assert "Stop rule: credit score 900 is outside 300-850" in page.error[0].value


def test_page_reports_a_filled_dti() -> None:
    page = AppTest.from_file(PAGE, default_timeout=60).run()
    page.checkbox(key="blank_dti").check().run()
    assert not page.exception
    assert "filled with 35" in page.warning[0].value


def test_page_works_out_the_spread_from_the_rate() -> None:
    page = AppTest.from_file(PAGE, default_timeout=60).run()
    page.segmented_control(key="spread_mode").set_value("Work it out from the rate")
    page.run()
    assert not page.exception
    assert any("market rate" in item.value for item in page.markdown)
