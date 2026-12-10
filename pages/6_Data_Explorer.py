"""Data Explorer — original records, search, filters, sorting, pagination, downloads, statistics."""
import math

import pandas as pd
import streamlit as st

from utils import ui
from utils.analytics import search_records
from utils.config import EXPECTED_COLUMNS

ctx = ui.get_ctx()
ui.header("Data Explorer", "Browse, search and export the underlying records", ctx)
ui.require_data(ctx)
df = ctx.df

with ui.card(st):
    c1, c2, c3, c4 = st.columns([2, 1.4, 1.4, 1.4])
    query = c1.text_input("Search Order ID or customer name", placeholder="e.g. OD125 or Harish", key="dx_q")
    cats = c2.multiselect("Category", sorted(df["Category"].unique()), key="dx_cat", placeholder="All")
    cities = c3.multiselect("City", sorted(df["City"].unique()), key="dx_city", placeholder="All")
    regions = c4.multiselect("Region", sorted(df["Region"].unique()), key="dx_reg", placeholder="All")

view = df
if cats:
    view = view[view["Category"].isin(cats)]
if cities:
    view = view[view["City"].isin(cities)]
if regions:
    view = view[view["Region"].isin(regions)]
view = search_records(view, query)

if view.empty:
    st.markdown("<div class='empty'><h3>No records match your search</h3><p>Try a different Order ID or name, or clear the explorer filters.</p></div>",
                unsafe_allow_html=True)
    st.stop()

# original-style table: keep the 11 source columns (parsed date shown as an ISO date)
table = view[EXPECTED_COLUMNS].copy()
table["Order Date"] = table["Order Date"].dt.date

c1, c2, c3 = st.columns([1.4, 1.4, 2])
sort_col = c1.selectbox("Sort by", EXPECTED_COLUMNS, index=EXPECTED_COLUMNS.index("Order Date"), key="dx_sort")
descending = c2.toggle("Descending", value=False, key="dx_desc")
page_size = c3.select_slider("Rows per page", options=[10, 25, 50, 100, 250, 500], value=25, key="dx_ps")
table = table.sort_values(sort_col, ascending=not descending, kind="stable")

pages = max(1, math.ceil(len(table) / page_size))
pc1, pc2 = st.columns([1, 3])
page = pc1.number_input("Page", min_value=1, max_value=pages, value=1, step=1, key="dx_page")
pc2.markdown(f"<div style='padding-top:30px;color:#64748B'>Showing {min((page-1)*page_size+1, len(table)):,}–{min(page*page_size, len(table)):,} "
             f"of {len(table):,} records · page {page} of {pages}</div>", unsafe_allow_html=True)

start = (page - 1) * page_size
st.dataframe(table.iloc[start:start + page_size], hide_index=True, width="stretch",
             column_config={"Sales": st.column_config.NumberColumn(format="%d"),
                            "Discount": st.column_config.NumberColumn(format="%.2f"),
                            "Profit": st.column_config.NumberColumn(format="%.2f"),
                            "Order Date": st.column_config.DateColumn(format="DD MMM YYYY")})

out = table.copy()
out["Order Date"] = pd.to_datetime(out["Order Date"]).dt.strftime("%Y-%m-%d")
st.download_button(f"⬇ Download these {len(out):,} records (CSV)", out.to_csv(index=False).encode("utf-8"),
                   "supermart_explorer_records.csv", "text/csv")

st.write("")
c1, c2 = st.columns(2)
with ui.card(c1):
    ui.section("Numeric statistics", "For the records shown above")
    stats = view[["Sales", "Discount", "Profit", "Profit Margin"]].describe().T
    stats.index.name = "Column"
    st.dataframe(stats.round(3), width="stretch")
with ui.card(c2):
    ui.section("Dataset facts", "Measured from the loaded file")
    rep = ctx.result.report
    facts = pd.DataFrame({"Fact": ["Source file", "Records in file", "Records analysed", "Rejected records", "Unique Order IDs",
                                   "Unique customers", "Categories", "Sub-categories", "Cities", "Regions", "States", "Date range"],
                          "Value": [ctx.source_name, f"{rep['raw_records']:,}", f"{rep['clean_records']:,}", f"{rep['rejected_records']:,}",
                                    f"{rep['unique_order_ids']:,}", f"{rep['unique_customers']:,}", rep["n_categories"], rep["n_sub_categories"],
                                    rep["n_cities"], rep["n_regions"], ", ".join(rep["states"]),
                                    f"{rep['date_min']:%d %b %Y} → {rep['date_max']:%d %b %Y}"]})
    st.dataframe(facts.astype(str), hide_index=True, width="stretch")

with st.expander("Data cleaning log"):
    for step in ctx.result.steps:
        st.markdown(f"- {step}")
    ui.note("Customer names are shown only on this page and are not used in any dashboard chart.")
