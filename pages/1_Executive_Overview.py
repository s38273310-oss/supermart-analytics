"""Executive Overview — Objective 1 summary: how is the overall business performing?"""
import streamlit as st

from utils import ui
from utils import visualizations as viz
from utils.calculations import compute_kpis, monthly_trend, summarise_by
from utils.insights import generate_insights

ctx = ui.get_ctx()
ui.header("Executive Overview", "How is the overall grocery business performing?", ctx)
ui.require_data(ctx)
df, cur = ctx.df, ctx.cur

kpis = compute_kpis(df)
ui.kpi_row(kpis, cur)
st.write("")

cat = summarise_by(df, "Category")
reg = summarise_by(df, "Region")
reg_reliable = reg[reg["Records"] >= 30]
trend = monthly_trend(df)

c1, c2 = st.columns([1, 1])
with ui.card(c1):
    ui.section("Sales by category", "Which categories contribute the largest share of sales?")
    ui.chart(viz.bar(cat, "Category", "Sales", cur, hover_extra={"Sales Share": ":.1%"}), "ov_cat")
with ui.card(c2):
    ui.section("Sales trend over time", "Monthly sales and profit")
    ui.chart(viz.line_trend(trend, "Month Start", ["Sales", "Profit"], cur), "ov_trend")

c3, c4 = st.columns([1, 1])
with ui.card(c3):
    ui.section("Sales by region", "Share of total sales")
    ui.chart(viz.donut(reg, "Region", "Sales", cur=cur), "ov_region")
    if (reg["Records"] < 30).any():
        small = reg[reg["Records"] < 30]
        ui.note("Note: " + "; ".join(f"{r.Region} has only {int(r.Records)} record(s)" for r in small.itertuples())
                + " and is not meaningful for comparison.", warn=True)
with ui.card(c4):
    ui.section("Category contribution to total sales")
    ui.chart(viz.pct_bar(cat.assign(**{"Sales Share": cat["Sales Share"]}), "Category", "Sales Share"), "ov_share")

ui.section("Headline insights", "Generated from the current selection — see the Business Insights page for all of them")
for ins in [i for i in generate_insights(df, cur) if i.key in ("overall", "category_share", "growth")]:
    st.markdown(ui.insight_card(ins), unsafe_allow_html=True)
