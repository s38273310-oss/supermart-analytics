"""Supermart Grocery Sales Dashboard — SapphireIQ internship project.

Run:  streamlit run app.py
Navigation is declared explicitly with st.navigation so the sidebar filters are drawn once
and shared by every page.
"""
import streamlit as st

st.set_page_config(page_title="Supermart Grocery Sales Dashboard", page_icon="◆", layout="wide",
                   initial_sidebar_state="expanded")

PAGES = [
    st.Page("pages/1_Executive_Overview.py", title="Executive Overview", icon="📊", default=True),
    st.Page("pages/2_Sales_Analysis.py", title="Sales Analysis", icon="📈"),
    st.Page("pages/3_Product_Analysis.py", title="Product Analysis", icon="🛒"),
    st.Page("pages/4_Profit_Discount.py", title="Profit & Discount", icon="💸"),
    st.Page("pages/5_Geographic_Analysis.py", title="Geographic Analysis", icon="🗺️"),
    st.Page("pages/6_Data_Explorer.py", title="Data Explorer", icon="🔎"),
    st.Page("pages/7_Business_Insights.py", title="Business Insights", icon="💡"),
]

nav = st.navigation(PAGES)
nav.run()   # each page calls ui.get_ctx(), which draws the shared sidebar filters
