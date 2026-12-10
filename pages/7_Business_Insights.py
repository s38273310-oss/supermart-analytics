"""Business Insights — findings, evidence, interpretation and actions generated from the current selection."""
import streamlit as st

from utils import ui
from utils.insights import CORRELATIONAL, DESCRIPTIVE, LIMITATION, generate_insights

ctx = ui.get_ctx()
ui.header("Business Insights", "Findings, evidence, interpretation and recommended actions", ctx)
ui.require_data(ctx)

insights = generate_insights(ctx.df, ctx.cur)
ui.note("Every insight below is calculated from the records currently selected in the sidebar. "
        "'Descriptive' = what the data shows. 'Correlational' = how variables move together, which does not prove cause. "
        "'Data limitation' = what the data cannot tell us.")
st.write("")

kinds = st.multiselect("Show insight types", [DESCRIPTIVE, CORRELATIONAL, LIMITATION], default=[DESCRIPTIVE, CORRELATIONAL, LIMITATION])
AREA_ORDER = ["Overall performance", "Sales over time", "Product performance", "Profit & discount",
              "Geographic performance", "Data limitations"]
present = {i.area for i in insights}
areas = [a for a in AREA_ORDER if a in present] + sorted(present - set(AREA_ORDER))

shown = 0
for area in areas:
    items = [i for i in insights if i.area == area and i.kind in kinds]
    if not items:
        continue
    ui.section(area)
    for ins in items:
        st.markdown(ui.insight_card(ins), unsafe_allow_html=True)
        shown += 1
if shown == 0:
    st.markdown("<div class='empty'><h3>No insights to show</h3><p>Select at least one insight type above.</p></div>", unsafe_allow_html=True)

text = "\n\n".join(f"## {i.title} [{i.kind}]\n- Finding: {i.finding}\n- Evidence: {i.evidence}\n- Interpretation: {i.interpretation}\n- Recommended action: {i.action}"
                   for i in insights)
st.download_button("⬇ Download these insights (Markdown)", f"# Business insights ({len(ctx.df):,} records)\n\n{text}\n".encode("utf-8"),
                   "supermart_business_insights.md", "text/markdown")
