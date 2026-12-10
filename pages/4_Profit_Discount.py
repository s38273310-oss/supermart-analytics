"""Profit & Discount Analysis — Objective 3."""
import streamlit as st

from utils import ui
from utils import visualizations as viz
from utils.calculations import compute_kpis, correlation, discount_band_summary, summarise_by

ctx = ui.get_ctx()
ui.header("Profit & Discount Analysis", "How are discounts and profit related to business performance?", ctx)
ui.require_data(ctx)
df, cur = ctx.df, ctx.cur
kpi = compute_kpis(df)

cat = summarise_by(df, "Category", sort_by="Profit")
reg = summarise_by(df, "Region", sort_by="Profit")

c1, c2 = st.columns(2)
with ui.card(c1):
    ui.section("Profit by category", "Which categories generate the highest profit?")
    ui.chart(viz.bar(cat, "Category", "Profit", cur), "pd_cat_profit")
with ui.card(c2):
    ui.section("Profit by region", "Which regions generate the highest profit?")
    ui.chart(viz.bar(reg, "Region", "Profit", cur), "pd_reg_profit")
    if (reg["Records"] < 30).any():
        ui.note("Regions with fewer than 30 records are not statistically meaningful.", warn=True)

with ui.card(st):
    ui.section("Profit margin by category", "Profit ÷ Sales. Bars start at zero, so small differences stay small.")
    ui.chart(viz.pct_bar(cat.sort_values("Profit Margin", ascending=False), "Category", "Profit Margin", ref=kpi["profit_margin"], height=340), "pd_margin")

st.write("")
ui.section("Discount analysis", "Is there a relationship between discount and profit?")

corr_p = correlation(df, "Discount", "Profit")
corr_s = correlation(df, "Discount", "Sales")
k1, k2, k3, k4 = st.columns(4)
with k1:
    ui.kpi_card("Pearson r · Discount vs Profit", "n/a" if corr_p["n"] < 3 else f"{corr_p['pearson']:+.3f}", corr_p["strength"] + " linear relationship")
with k2:
    ui.kpi_card("Pearson r · Discount vs Sales", "n/a" if corr_s["n"] < 3 else f"{corr_s['pearson']:+.3f}", corr_s["strength"] + " linear relationship", True)
with k3:
    ui.kpi_card("Spearman ρ · Discount vs Profit", "n/a" if corr_p["n"] < 3 else f"{corr_p['spearman']:+.3f}", "rank-based check")
with k4:
    ui.kpi_card("Records used", f"{corr_p['n']:,}", "after removing blanks", True)
st.write("")

c3, c4 = st.columns(2)
with ui.card(c3):
    ui.section("Discount vs profit")
    ui.chart(viz.scatter(df, "Discount", "Profit", cur, x_is_pct=True), "pd_sc_profit")
with ui.card(c4):
    ui.section("Discount vs sales")
    ui.chart(viz.scatter(df, "Discount", "Sales", cur, x_is_pct=True), "pd_sc_sales")

c5, c6 = st.columns(2)
with ui.card(c5):
    ui.section("Discount distribution")
    ui.chart(viz.histogram(df, "Discount"), "pd_hist")
with ui.card(c6):
    ui.section("Average profit by discount band", "Bands: 10–15% is shown as ≤15%; upper edges are inclusive")
    bands = discount_band_summary(df)
    ui.chart(viz.band_chart(bands[bands["Records"] > 0], "Avg Profit", cur), "pd_band_avg")

with ui.card(st):
    ui.section("Discount-band comparison")
    b = bands[["Discount Band", "Records", "Sales", "Profit", "Profit Margin", "Avg Sales", "Avg Profit"]].copy()
    b["Discount Band"] = b["Discount Band"].astype(str)
    st.dataframe(ui.fmt_table(b, money=["Sales", "Profit", "Avg Sales", "Avg Profit"], pct_cols=["Profit Margin"], ints=["Records"]),
                 hide_index=True, width="stretch")
    nz = bands[bands["Records"] > 0]
    if len(nz) >= 2:
        ui.chart(viz.band_chart(nz, "Profit Margin", cur, pct_fmt=True, height=300, title="Profit margin by discount band"), "pd_band_margin")

with ui.card(st):
    ui.section("How to read this")
    r = corr_p["pearson"]
    if corr_p["n"] < 3:
        ui.note("Not enough records to compute a correlation.", warn=True)
    elif abs(r) < 0.1:
        ui.note(f"Pearson r = {r:+.3f} (r² = {corr_p['r2']:.4f}) is essentially zero: across these records, higher-discount orders do not "
                "show systematically higher or lower profit. The discount bands tell the same story.")
    else:
        ui.note(f"Pearson r = {r:+.3f} indicates a {corr_p['strength']} {corr_p['direction']} linear association in this selection.")
    st.markdown(
        "- **Correlation is not causation.** Pearson r measures only straight-line co-movement between two columns.\n"
        "- **Limits:** profit also depends on price, product mix and unit cost, none of which are in the data; the dataset has no quantities or costs.\n"
        "- **Narrow range:** discounts only span 10%–35%, so nothing can be said about deeper or zero discounts.\n"
        "- **Descriptive only:** the dashboard does not claim that changing discounts would change profit.")
