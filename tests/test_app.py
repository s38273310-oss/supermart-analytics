"""End-to-end smoke tests: every page is executed by Streamlit's AppTest and must raise no exception."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest as _AppTest

ROOT = Path(__file__).resolve().parent.parent


class AppTest:
    """Resolve script paths from the project root, whatever the working directory."""

    @staticmethod
    def from_file(path, **kw):
        return _AppTest.from_file(str(ROOT / path), **kw)

PAGES = [
    "pages/1_Executive_Overview.py", "pages/2_Sales_Analysis.py", "pages/3_Product_Analysis.py",
    "pages/4_Profit_Discount.py", "pages/5_Geographic_Analysis.py", "pages/6_Data_Explorer.py",
    "pages/7_Business_Insights.py",
]
TIMEOUT = 120


@pytest.mark.parametrize("page", PAGES)
def test_page_runs_without_error(page):
    at = AppTest.from_file(page, default_timeout=TIMEOUT).run()
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def test_main_app_runs_with_navigation():
    at = AppTest.from_file("app.py", default_timeout=TIMEOUT).run()
    assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("page", PAGES)
def test_filters_do_not_break_pages(page):
    at = AppTest.from_file(page, default_timeout=TIMEOUT).run()
    at.multiselect(key="f_cat").set_value(["Snacks"])
    at.multiselect(key="f_region").set_value(["West"])
    at.run()
    assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("page", PAGES)
def test_empty_state_when_filters_match_nothing(page):
    at = AppTest.from_file(page, default_timeout=TIMEOUT).run()
    at.multiselect(key="f_cat").set_value(["Snacks"])
    at.multiselect(key="f_region").set_value(["North"])   # North has one Oil & Masala record only
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    html = " ".join(m.value for m in at.markdown)
    assert "No records match the current filters" in html


def test_reset_button_restores_everything():
    at = AppTest.from_file("pages/1_Executive_Overview.py", default_timeout=TIMEOUT).run()
    at.multiselect(key="f_cat").set_value(["Snacks"]).run()
    assert at.multiselect(key="f_cat").value == ["Snacks"]
    [b for b in at.button if "Reset" in b.label][0].click().run()
    assert at.multiselect(key="f_cat").value == []
    assert not at.exception


def test_kpis_update_with_filters():
    at = AppTest.from_file("pages/1_Executive_Overview.py", default_timeout=TIMEOUT).run()
    before = " ".join(m.value for m in at.markdown)
    at.multiselect(key="f_cat").set_value(["Snacks"]).run()
    after = " ".join(m.value for m in at.markdown)
    assert "14.96M" in before and "14.96M" not in after
    assert "Category: Snacks" in after


def test_currency_is_configurable():
    at = AppTest.from_file("pages/1_Executive_Overview.py", default_timeout=TIMEOUT).run()
    assert "₹14.96M" not in " ".join(m.value for m in at.markdown)
    at.selectbox(key="currency").set_value("₹ (INR)").run()
    assert "₹14.96M" in " ".join(m.value for m in at.markdown)
