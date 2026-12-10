"""Product Analysis — Objective 2: which categories / sub-categories drive sales and profit?"""
import streamlit as st

from utils import ui
from utils import visualizations as viz
from utils.analytics import profitability_table, top_n
from utils.calculations import compute_kpis, summarise_by
from utils.config import DEFAULT_MARGIN_TOLERANCE_PP

ctx = ui.get_ctx()
ui.header("Product Analysis", "Which products and categories are driving sales and profit?", ctx)
ui.require_data(ctx)
df, cur = ctx.df, ctx.cur

ui.note("The dataset has no individual product names. 'Products' on this page means sub-categories "
        "(e.g. Masalas, Soft Drinks), not single items.")
st.write("")

# ---- interactive chart filtering: click a category bar to focus the sub-category views
cat = summarise_by(df, "Category")
cat_fig = viz.bar(cat, "Category", "Sales", cur, title="Sales by category (click a bar to focus)")
focus = []
c1, c2 = st.columns(2)
with ui.card(c1):
    event = st.plotly_chart(cat_fig, width="stretch", key="pa_cat_sales", on_select="rerun",
                            selection_mode="points", config={"displaylogo": False})
    try:
        focus = [p["y"] for p in event.selection.points] if event and event.selection else []
    except Exception:  # noqa: BLE001
        focus = []
with ui.card(c2):
    ui.chart(viz.bar(cat.sort_values("Profit", ascending=False), "Category", "Profit", cur,
                     title="Profit by category"), "pa_cat_profit")

view = df[df["Category"].isin(focus)] if focus else df
if focus:
    st.markdown("".join(f"<span class='chip'>Focus: {c}</span>" for c in focus), unsafe_allow_html=True)
    st.caption("Click the same bar again, or an empty area of the chart, to clear the focus.")

sub = summarise_by(view, "Sub Category")
c3, c4 = st.columns(2)
with ui.card(c3):
    ui.section("Top 10 sub-categories by sales")
    ui.chart(viz.bar(top_n(sub, "Sales", 10), "Sub Category", "Sales", cur), "pa_sub_sales")
with ui.card(c4):
    ui.section("Top 10 sub-categories by profit")
    ui.chart(viz.bar(top_n(sub, "Profit", 10).assign(), "Sub Category", "Profit", cur), "pa_sub_profit")

# ---- profitability analysis
st.write("")
ui.section("Profitability analysis — high sales, comparatively low profit",
           "Highlighted rows have above-median sales and a margin below the overall margin by more than the tolerance.")
tol = st.slider("Margin tolerance (percentage points below the overall margin)", 0.0, 3.0,
                float(DEFAULT_MARGIN_TOLERANCE_PP), 0.1,
                help="Margin gaps between sub-categories are small, so a minimum gap avoids flagging trivial differences.")
prof = profitability_table(view, tol)
overall_margin = compute_kpis(view)["profit_margin"]

c5, c6 = st.columns([3, 2])
with ui.card(c5):
    ui.chart(viz.bubble_scatter(prof, "Sales", "Profit Margin", "Sub Category", "Sales", cur, flag="High Sales Low Profit",
                                title="Sales vs profit margin by sub-category", x_ref=float(prof["Sales"].median()),
                                y_ref=float(overall_margin), y_pct=True, height=440), "pa_quad")
with ui.card(c6):
    flagged = prof[prof["High Sales Low Profit"]]
    st.markdown("**Flagged sub-categories**")
    if flagged.empty:
        ui.note("None at this tolerance. No high-sales sub-category trails the overall margin by that much.")
    else:
        st.dataframe(ui.fmt_table(flagged[["Sub Category", "Sales", "Profit Margin", "Margin Gap (pp)"]],
                                  money=["Sales"], pct_cols=["Profit Margin"], pct_pts=["Margin Gap (pp)"]),
                     hide_index=True, width="stretch")
    ui.note(f"Overall margin for this selection: {overall_margin:.2%}. Median sub-category sales: {cur}{prof['Sales'].median():,.0f}.")

with ui.card(st):
    ui.section("Profitability table", "Category · sub-category · sales · profit · margin · average discount")
    table = prof[["Category", "Sub Category", "Sales", "Profit", "Profit Margin", "Avg Discount", "Margin Gap (pp)", "High Sales Low Profit"]]
    styled = ui.fmt_table(table, money=["Sales", "Profit"], pct_cols=["Profit Margin", "Avg Discount"], pct_pts=["Margin Gap (pp)"])
    styled = styled.apply(lambda r: ["background-color:#FEE2E2" if r["High Sales Low Profit"] else "" for _ in r], axis=1)
    st.dataframe(styled, hide_index=True, width="stretch")
    st.download_button("⬇ Download profitability table (CSV)", prof.to_csv(index=False).encode("utf-8"),
                       "supermart_profitability_table.csv", "text/csv")
