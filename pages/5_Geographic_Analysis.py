"""Geographic Analysis — Objective 4: which locations contribute most?"""
import streamlit as st

from utils import ui
from utils import visualizations as viz
from utils.analytics import location_table, region_table, top_n
from utils.calculations import compute_kpis, summarise_by
from utils.config import MIN_RECORDS_FOR_COMPARISON

ctx = ui.get_ctx()
ui.header("Geographic Analysis", "Which locations are contributing most to the business?", ctx)
ui.require_data(ctx)
df, cur = ctx.df, ctx.cur

states = summarise_by(df, "State")
overall_margin = compute_kpis(df)["profit_margin"]

# ---- State
with ui.card(st):
    ui.section("Sales by state", "Which states generate the highest sales?")
    if len(states) == 1:
        s = states.iloc[0]
        k1, k2, k3 = st.columns(3)
        with k1:
            ui.kpi_card(f"{s['State']} · Sales", ui.fmt_num(s["Sales"], cur), "100% of selected sales")
        with k2:
            ui.kpi_card("Profit", ui.fmt_num(s["Profit"], cur), f"Margin {s['Profit Margin']:.2%}", True)
        with k3:
            ui.kpi_card("Cities in selection", f"{df['City'].nunique()}", "all within this state")
        st.write("")
        ui.note("Every record in the dataset belongs to a single state, so a state-by-state comparison is not possible "
                "and none is drawn. Geographic comparison is therefore done at city and region level.")
    else:
        ui.chart(viz.bar(states, "State", "Sales", cur), "geo_state")

# ---- Cities
city = location_table(df, "City")
c1, c2 = st.columns(2)
with ui.card(c1):
    ui.section("Top 10 cities by sales")
    ui.chart(viz.bar(top_n(city, "Sales", 10), "City", "Sales", cur), "geo_city_sales")
with ui.card(c2):
    ui.section("Top 10 cities by profit")
    ui.chart(viz.bar(top_n(city, "Profit", 10), "City", "Profit", cur), "geo_city_profit")

c3, c4 = st.columns([3, 2])
with ui.card(c3):
    ui.section("City-wise sales vs profit", "Red = above-median sales with a margin clearly below the overall margin")
    ui.chart(viz.bubble_scatter(city, "Sales", "Profit", "City", "Sales", cur, flag="High Sales Low Profit", height=460,
                                x_ref=float(city["Sales"].median())), "geo_sc")
with ui.card(c4):
    ui.section("High sales, comparatively low profit")
    flagged = city[city["High Sales Low Profit"]]
    if flagged.empty:
        ui.note("No city is flagged in the current selection.")
    else:
        st.dataframe(ui.fmt_table(flagged[["City", "Sales", "Profit Margin", "Margin Gap (pp)"]], money=["Sales"],
                                  pct_cols=["Profit Margin"], pct_pts=["Margin Gap (pp)"]), hide_index=True, width="stretch")
    ui.note(f"Rule: sales ≥ median city sales and margin more than 0.5 pp below the overall {overall_margin:.2%}. "
            "Gaps are small, so treat as a prioritisation aid.")

# ---- Regions
reg = region_table(df)
c5, c6 = st.columns(2)
with ui.card(c5):
    ui.section("Sales by region")
    ui.chart(viz.bar(reg, "Region", "Sales", cur), "geo_reg_sales")
with ui.card(c6):
    ui.section("Profit by region")
    ui.chart(viz.bar(reg.sort_values("Profit", ascending=False), "Region", "Profit", cur), "geo_reg_profit")
small = reg[~reg["Reliable Sample"]]
if not small.empty:
    ui.note("Limitation: " + "; ".join(f"{r.Region} contains only {int(r.Records)} record{'s' if r.Records != 1 else ''}" for r in small.itertuples())
            + f". A region needs at least {MIN_RECORDS_FOR_COMPARISON} records to be compared, so its sales, profit and margin say nothing reliable "
            "about that region and it should not be ranked against the others.", warn=True)
st.write("")

# ---- Map
with ui.card(st):
    ui.section("Map of city performance", "Bubble size = sales; colour = profit margin")
    fig = viz.city_map(city, cur)
    if fig is None:
        ui.note("No mappable cities in the current selection.")
    else:
        ui.chart(fig, "geo_map")
        ui.note("The CSV contains city names only, not coordinates. Bubbles are placed at approximate city-centre coordinates "
                "from a reference list in utils/config.py, so positions are indicative. The 'Region' column is not mapped because it is not "
                "a geographic boundary in the data.")

with ui.card(st):
    ui.section("City table")
    st.dataframe(ui.fmt_table(city[["City", "Sales", "Sales Share", "Profit", "Profit Margin", "Orders", "Avg Discount", "Margin Gap (pp)", "High Sales Low Profit"]],
                              money=["Sales", "Profit"], pct_cols=["Sales Share", "Profit Margin", "Avg Discount"], pct_pts=["Margin Gap (pp)"], ints=["Orders"]),
                 hide_index=True, width="stretch")
