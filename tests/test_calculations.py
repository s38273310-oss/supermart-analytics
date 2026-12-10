"""Reconcile dashboard calculations against independent pandas / numpy computations on the raw CSV."""
import numpy as np
import pandas as pd
import pytest

from utils.analytics import (
    apply_filters, build_summary_export, flag_high_sales_low_profit, location_table, profitability_table, search_records,
)
from utils.calculations import (
    compute_kpis, correlation, discount_band_summary, monthly_trend, summarise_by, yearly_summary,
)
from utils.config import resolve_data_path
from utils.data_loader import load_dataset
from utils.insights import generate_insights


@pytest.fixture(scope="module")
def df():
    return load_dataset()[1].data


@pytest.fixture(scope="module")
def indep():
    """Independent copy read straight from the CSV."""
    r = pd.read_csv(resolve_data_path(), encoding="utf-8-sig")
    r["d"] = pd.to_datetime(r["Order Date"].str.replace("/", "-"), format="%m-%d-%Y")
    return r


def test_kpis_match_independent(df, indep):
    k = compute_kpis(df)
    assert k["total_sales"] == pytest.approx(indep["Sales"].sum())
    assert k["total_profit"] == pytest.approx(indep["Profit"].sum())
    assert k["profit_margin"] == pytest.approx(indep["Profit"].sum() / indep["Sales"].sum())
    assert k["total_orders"] == indep["Order ID"].nunique() == 9994
    assert k["avg_sales_per_order"] == pytest.approx(indep["Sales"].sum() / 9994)
    assert k["avg_discount"] == pytest.approx(indep["Discount"].mean())


def test_known_totals(df):
    k = compute_kpis(df)
    assert k["total_sales"] == 14956982
    assert k["total_profit"] == pytest.approx(3747121.20)


@pytest.mark.parametrize("col", ["Category", "Sub Category", "City", "Region"])
def test_group_summaries_sum_to_total(df, indep, col):
    s = summarise_by(df, col)
    assert s["Sales"].sum() == pytest.approx(indep["Sales"].sum())
    assert s["Profit"].sum() == pytest.approx(indep["Profit"].sum())
    assert s["Sales Share"].sum() == pytest.approx(1.0)
    expected = indep.groupby(col)["Sales"].sum()
    for _, row in s.iterrows():
        assert row["Sales"] == pytest.approx(expected[row[col]])


def test_margin_is_ratio_of_sums(df):
    s = summarise_by(df, "Category")
    assert np.allclose(s["Profit Margin"], s["Profit"] / s["Sales"])


def test_monthly_and_yearly_totals(df, indep):
    m = monthly_trend(df)
    assert len(m) == 48
    assert m["Sales"].sum() == pytest.approx(indep["Sales"].sum())
    y = yearly_summary(df).set_index("Year")
    exp = indep.groupby(indep["d"].dt.year)["Sales"].sum()
    for yr, v in exp.items():
        assert y.loc[yr, "Sales"] == pytest.approx(v)
    assert y.loc[2016, "Sales Growth"] == pytest.approx(exp[2016] / exp[2015] - 1)


def test_correlation_matches_numpy(df, indep):
    c = correlation(df, "Discount", "Profit")
    assert c["pearson"] == pytest.approx(np.corrcoef(indep["Discount"], indep["Profit"])[0, 1])
    assert c["strength"] == "negligible"
    sp = correlation(df, "Sales", "Profit")
    assert sp["pearson"] == pytest.approx(np.corrcoef(indep["Sales"], indep["Profit"])[0, 1])
    assert 0.5 < sp["pearson"] < 0.7


def test_correlation_handles_degenerate_input():
    tiny = pd.DataFrame({"a": [1, 1, 1], "b": [1, 2, 3]})
    assert np.isnan(correlation(tiny, "a", "b")["pearson"])


def test_discount_bands_cover_all_records(df):
    b = discount_band_summary(df)
    assert b["Records"].sum() == len(df)
    assert b["Sales"].sum() == pytest.approx(df["Sales"].sum())


def test_high_sales_low_profit_rule(df):
    t = profitability_table(df)
    overall = compute_kpis(df)["profit_margin"]
    flagged = t[t["High Sales Low Profit"]]
    assert not flagged.empty
    assert (flagged["Sales"] >= t["Sales"].median()).all()
    assert (flagged["Profit Margin"] < overall - 0.005).all()
    assert set(flagged["Sub Category"]) == {"Masalas", "Spices"}


def test_zero_tolerance_flags_more(df):
    assert profitability_table(df, 0.0)["High Sales Low Profit"].sum() > profitability_table(df, 0.5)["High Sales Low Profit"].sum()


def test_flag_handles_empty():
    out = flag_high_sales_low_profit(pd.DataFrame(columns=["Sales", "Profit", "Profit Margin"]), 0.25)
    assert out.empty


def test_filters(df, indep):
    f = apply_filters(df, categories=["Snacks"], regions=["West"])
    exp = indep[(indep["Category"] == "Snacks") & (indep["Region"] == "West")]
    assert len(f) == len(exp)
    assert compute_kpis(f)["total_sales"] == pytest.approx(exp["Sales"].sum())

    f2 = apply_filters(df, date_range=("2017-01-01", "2017-12-31"))
    exp2 = indep[indep["d"].dt.year == 2017]
    assert len(f2) == len(exp2) and f2["Sales"].sum() == pytest.approx(exp2["Sales"].sum())

    assert len(apply_filters(df)) == len(df)
    assert apply_filters(df, categories=["Snacks"], cities=["Chennai"], regions=["North"]).empty


def test_search(df):
    assert len(search_records(df, "OD1")) >= 1
    assert search_records(df, "OD1")["Order ID"].str.contains("OD1").all()
    assert len(search_records(df, "")) == len(df)
    assert search_records(df, "zzzzzz").empty


def test_summary_export(df):
    s = build_summary_export(df)
    assert {"Overall", "Category", "Sub Category", "Region", "City", "Year", "Discount Band"} <= set(s["Section"])
    assert s.loc[s["Section"] == "Overall", "Sales"].iloc[0] == pytest.approx(df["Sales"].sum())
    assert s.loc[s["Section"] == "Category", "Sales"].sum() == pytest.approx(df["Sales"].sum())


def test_insights_are_data_driven(df):
    full = generate_insights(df)
    assert len(full) >= 10
    assert all(i.finding and i.evidence and i.interpretation and i.action for i in full)
    snacks = generate_insights(apply_filters(df, categories=["Snacks"]))
    assert snacks[0].finding != full[0].finding            # changes with filters
    assert any("North" in i.finding for i in full if i.key == "small_region")
    assert generate_insights(df.iloc[0:0]) == []


def test_location_table_flags_small_sample(df):
    t = location_table(df, "Region")
    assert not t.loc[t["Region"] == "North", "Reliable Sample"].iloc[0]


def test_spearman_matches_rank_pearson_without_scipy(df):
    c = correlation(df, "Sales", "Profit")
    expected = float(np.corrcoef(df["Sales"].rank(), df["Profit"].rank())[0, 1])
    assert c["spearman"] == pytest.approx(expected)
