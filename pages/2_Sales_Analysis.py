"""Sales Analysis — Objective 1 detail: sales over time, regions, contribution, year-over-year."""
import streamlit as st

from utils import ui
from utils import visualizations as viz
from utils.calculations import (
    month_by_year_matrix, monthly_trend, quarterly_summary, seasonality, summarise_by, yearly_summary,
)

ctx = ui.get_ctx()
ui.header("Sales Analysis", "How do sales change over time, and where do they come from?", ctx)
ui.require_data(ctx)
df, cur = ctx.df, ctx.cur

tab_time, tab_yoy, tab_mix = st.tabs(["Trend over time", "Year-over-year", "Category & region mix"])

with tab_time:
    trend = monthly_trend(df)
    c1, c2 = st.columns(2)
    with ui.card(c1):
        ui.section("Monthly sales trend")
        ui.chart(viz.line_trend(trend, "Month Start", ["Sales"], cur), "sa_sales")
    with ui.card(c2):
        ui.section("Monthly profit trend")
        ui.chart(viz.line_trend(trend, "Month Start", ["Profit"], cur, colors=[viz.C.PURPLE]), "sa_profit")
    c3, c4 = st.columns(2)
    with ui.card(c3):
        ui.section("Quarterly sales and profit")
        q = quarterly_summary(df)
        ui.chart(viz.grouped_bar(q, "Year-Quarter", ["Sales", "Profit"], cur), "sa_q")
    with ui.card(c4):
        ui.section("Average monthly sales by calendar month", "Averaged over the years in the selection")
        s = seasonality(df).dropna()
        ui.chart(viz.bar(s, "Month Name", "Avg Monthly Sales", cur, horizontal=False), "sa_season")

with tab_yoy:
    yr = yearly_summary(df)
    if len(yr) < 2:
        ui.note("Year-over-year comparison needs at least two calendar years in the selection. Widen the date range.", warn=True)
    c1, c2 = st.columns(2)
    with ui.card(c1):
        ui.section("Yearly sales and profit")
        ui.chart(viz.grouped_bar(yr, "Year", ["Sales", "Profit"], cur).update_xaxes(type="category"), "sa_year")
    with ui.card(c2):
        ui.section("Monthly sales by year", "Each line is one year")
        ui.chart(viz.year_overlay(month_by_year_matrix(df, "Sales"), cur), "sa_overlay")
    with ui.card(st):
        ui.section("Yearly performance table")
        show = yr[["Year", "Months Covered", "Sales", "Profit", "Profit Margin", "Orders", "Sales Growth", "Profit Growth"]]
        st.dataframe(ui.fmt_table(show, money=["Sales", "Profit"], pct_cols=["Profit Margin", "Sales Growth", "Profit Growth"],
                                  ints=["Orders"]), hide_index=True, width="stretch")
        if (yr["Months Covered"] < 12).any():
            ui.note("Some years contain fewer than 12 months under the current filters, so their growth figures are not like-for-like.", warn=True)

with tab_mix:
    cat = summarise_by(df, "Category")
    reg = summarise_by(df, "Region")
    c1, c2 = st.columns(2)
    with ui.card(c1):
        ui.section("Category contribution (treemap)")
        ui.chart(viz.treemap(df.groupby(["Category", "Sub Category"], as_index=False)["Sales"].sum(),
                             ["Category", "Sub Category"], "Sales", cur), "sa_tree")
    with ui.card(c2):
        ui.section("Sales by region")
        ui.chart(viz.bar(reg, "Region", "Sales", cur, hover_extra={"Records": True}), "sa_reg")
        if (reg["Records"] < 30).any():
            ui.note("Regions with fewer than 30 records are shown for completeness but are not statistically meaningful.", warn=True)
    with ui.card(st):
        ui.section("Category summary")
        st.dataframe(ui.fmt_table(cat[["Category", "Sales", "Sales Share", "Profit", "Profit Margin", "Orders", "Avg Discount"]],
                                  money=["Sales", "Profit"], pct_cols=["Sales Share", "Profit Margin", "Avg Discount"], ints=["Orders"]),
                     hide_index=True, width="stretch")
