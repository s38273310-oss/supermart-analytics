"""Streamlit UI helpers: theme CSS, cached data loading, global sidebar filters, cards and empty/error states."""
from __future__ import annotations

import html
import io
from dataclasses import dataclass, field

import pandas as pd
import streamlit as st

from utils import config as C
from utils.analytics import apply_filters, build_summary_export
from utils.data_cleaning import CleaningResult, DataValidationError
from utils.data_loader import load_dataset
from utils.insights import fmt_num

CTX_KEY = "_supermart_ctx"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea {{ font-family: 'Inter', -apple-system, 'Segoe UI', sans-serif; }}
.block-container {{ padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1400px; }}
h1, h2, h3 {{ color: {C.INK}; letter-spacing: -0.01em; }}
[data-testid="stSidebar"] {{ background: #FFFFFF; border-right: 1px solid {C.GRID}; }}
[class*="st-key-card_"] {{ background: #FFFFFF !important; border-radius: 16px !important; border: 1px solid {C.GRID} !important;
    box-shadow: 0 1px 2px rgba(15,23,42,0.04); padding: 6px 8px; }}
.hero {{ background: linear-gradient(120deg, {C.SAPPHIRE} 0%, {C.PURPLE} 100%); color: #fff; border-radius: 20px;
    padding: 22px 28px; margin-bottom: 14px; }}
.hero h1 {{ color: #fff; margin: 0; font-size: 1.75rem; font-weight: 800; }}
.hero p {{ color: rgba(255,255,255,.88); margin: 6px 0 0 0; font-size: .98rem; }}
.hero .badge {{ display:inline-block; font-size:.72rem; letter-spacing:.08em; text-transform:uppercase; opacity:.85; margin-bottom:6px; font-weight:600; }}
.kpi {{ background:#fff; border:1px solid {C.GRID}; border-radius:16px; padding:16px 18px; height:100%;
    box-shadow:0 1px 2px rgba(15,23,42,.04); border-top: 4px solid {C.SAPPHIRE}; }}
.kpi.purple {{ border-top-color: {C.PURPLE}; }}
.kpi .label {{ font-size:.74rem; text-transform:uppercase; letter-spacing:.06em; color:{C.MUTED}; font-weight:600; }}
.kpi .value {{ font-size:1.65rem; font-weight:800; color:{C.INK}; margin-top:4px; line-height:1.15; }}
.kpi .sub {{ font-size:.78rem; color:{C.MUTED}; margin-top:4px; }}
.chip {{ display:inline-block; background:#EEF2FF; color:{C.SAPPHIRE_DARK}; border:1px solid #DBE4FF; border-radius:999px;
    padding:3px 12px; font-size:.78rem; margin:0 6px 6px 0; font-weight:500; }}
.chip.muted {{ background:#F1F5F9; color:{C.MUTED}; border-color:{C.GRID}; }}
.section-title {{ font-size:1.12rem; font-weight:700; color:{C.INK}; margin:.2rem 0 .1rem 0; }}
.section-sub {{ font-size:.86rem; color:{C.MUTED}; margin-bottom:.6rem; }}
.insight {{ background:#fff; border:1px solid {C.GRID}; border-left:5px solid {C.SAPPHIRE}; border-radius:14px; padding:16px 20px; margin-bottom:14px; }}
.insight.corr {{ border-left-color:{C.PURPLE}; }}
.insight.limit {{ border-left-color:{C.AMBER}; }}
.insight h4 {{ margin:0 0 8px 0; font-size:1.02rem; color:{C.INK}; }}
.insight .tag {{ float:right; font-size:.7rem; font-weight:600; padding:2px 10px; border-radius:999px; background:#EEF2FF; color:{C.SAPPHIRE_DARK}; }}
.insight.corr .tag {{ background:#F3E8FF; color:{C.PURPLE}; }}
.insight.limit .tag {{ background:#FEF3C7; color:#92400E; }}
.insight .row {{ font-size:.9rem; margin:4px 0; color:#1E293B; }}
.insight .row b {{ color:{C.SAPPHIRE_DARK}; }}
.note {{ background:#F8FAFF; border:1px solid #DBE4FF; border-radius:12px; padding:10px 14px; font-size:.86rem; color:#334155; }}
.warn {{ background:#FFFBEB; border:1px solid #FDE68A; border-radius:12px; padding:10px 14px; font-size:.86rem; color:#92400E; }}
.empty {{ text-align:center; padding:48px 20px; border:2px dashed {C.GRID}; border-radius:18px; background:#fff; }}
.empty h3 {{ margin-bottom:6px; }}
div.stButton > button, div.stDownloadButton > button {{ border-radius:10px; font-weight:600; }}
@media (max-width: 640px) {{ .hero h1 {{ font-size:1.3rem; }} .kpi .value {{ font-size:1.3rem; }} }}
</style>
"""


@dataclass
class Ctx:
    raw: pd.DataFrame
    result: CleaningResult
    full: pd.DataFrame                      # cleaned, unfiltered
    df: pd.DataFrame                        # cleaned + filtered
    cur: str = ""
    cur_label: str = C.DEFAULT_CURRENCY_LABEL
    active: list = field(default_factory=list)
    source_name: str = ""


# ---------------------------------------------------------------- data loading
@st.cache_data(show_spinner=False)
def _load_path(path_str: str, mtime: float):
    return load_dataset(path_str)


@st.cache_data(show_spinner=False)
def _load_bytes(data: bytes):
    return load_dataset(io.BytesIO(data))


def _get_dataset(upload) -> tuple[pd.DataFrame, CleaningResult, str]:
    if upload is not None:
        raw, res = _load_bytes(upload.getvalue())
        return raw, res, upload.name
    path = C.resolve_data_path()
    raw, res = _load_path(str(path), path.stat().st_mtime if path.exists() else 0.0)
    return raw, res, path.name


# ---------------------------------------------------------------- sidebar filters
def _reset_filters(dmin, dmax):
    st.session_state["f_date"] = (dmin, dmax)
    for k in ("f_cat", "f_sub", "f_region", "f_city"):
        st.session_state[k] = []


def _sanitise(key: str, options: list):
    cur = st.session_state.get(key, [])
    st.session_state[key] = [v for v in cur if v in options]


def bootstrap() -> Ctx:
    """Load data, draw the global sidebar (filters, currency, downloads) and store the context."""
    st.markdown(CSS, unsafe_allow_html=True)
    st.session_state["_card_n"] = 0
    with st.sidebar:
        st.markdown(f"<div style='font-weight:800;font-size:1.15rem;color:{C.SAPPHIRE_DARK}'>◆ SapphireIQ</div>"
                    f"<div style='color:{C.MUTED};font-size:.8rem;margin-bottom:8px'>Supermart Grocery Sales Dashboard</div>",
                    unsafe_allow_html=True)
        with st.expander("Data source"):
            upload = st.file_uploader("Use a different CSV (same columns)", type=["csv"], key="upload")
            st.caption("Leave empty to use the bundled dataset in `data/`.")

    try:
        with st.spinner("Loading and validating dataset…"):
            raw, result, source = _get_dataset(upload)
    except (DataValidationError, FileNotFoundError, ValueError) as exc:
        st.error(f"Could not load the dataset: {exc}")
        if upload is not None:
            st.info("Falling back to the bundled dataset.")
            try:
                raw, result, source = _get_dataset(None)
            except Exception as exc2:  # noqa: BLE001
                st.error(f"Bundled dataset also failed: {exc2}")
                st.stop()
        else:
            st.stop()
    except Exception as exc:  # noqa: BLE001
        st.error(f"Unexpected error while loading data: {exc}")
        st.stop()

    full = result.data
    dmin, dmax = full["Order Date"].min().date(), full["Order Date"].max().date()
    st.session_state.setdefault("f_date", (dmin, dmax))
    for k in ("f_cat", "f_sub", "f_region", "f_city"):
        st.session_state.setdefault(k, [])
    # Keep state valid if the dataset changed.
    d = st.session_state["f_date"]
    if not (isinstance(d, tuple) and len(d) == 2 and dmin <= d[0] <= dmax and dmin <= d[1] <= dmax):
        if not (isinstance(d, tuple) and len(d) == 1):
            st.session_state["f_date"] = (dmin, dmax)

    cats = sorted(full["Category"].unique())
    _sanitise("f_cat", cats)
    sub_pool = full if not st.session_state["f_cat"] else full[full["Category"].isin(st.session_state["f_cat"])]
    subs = sorted(sub_pool["Sub Category"].unique())
    _sanitise("f_sub", subs)
    regions = sorted(full["Region"].unique())
    _sanitise("f_region", regions)
    city_pool = full if not st.session_state["f_region"] else full[full["Region"].isin(st.session_state["f_region"])]
    cities = sorted(city_pool["City"].unique())
    _sanitise("f_city", cities)

    with st.sidebar:
        st.markdown("**Filters**")
        st.date_input("Order date range", min_value=dmin, max_value=dmax, key="f_date")
        st.multiselect("Category", cats, key="f_cat", placeholder="All categories")
        st.multiselect("Sub-category", subs, key="f_sub", placeholder="All sub-categories")
        st.multiselect("Region", regions, key="f_region", placeholder="All regions")
        st.multiselect("City", cities, key="f_city", placeholder="All cities")
        st.button("↺ Reset filters", on_click=_reset_filters, args=(dmin, dmax), use_container_width=True)
        cur_label = st.selectbox("Currency symbol", list(C.CURRENCY_OPTIONS), key="currency",
                                 index=list(C.CURRENCY_OPTIONS).index(C.DEFAULT_CURRENCY_LABEL),
                                 help="The dataset does not state a currency, so none is assumed. Choose one only if you know it.")

    date_sel = st.session_state["f_date"]
    date_range = date_sel if isinstance(date_sel, tuple) and len(date_sel) == 2 else (dmin, dmax)
    partial_date = not (isinstance(date_sel, tuple) and len(date_sel) == 2)
    df = apply_filters(full, date_range, st.session_state["f_cat"], st.session_state["f_sub"],
                       st.session_state["f_region"], st.session_state["f_city"])

    active = []
    if partial_date:
        active.append("Date: pick an end date to apply the range")
    elif date_range != (dmin, dmax):
        active.append(f"Date: {date_range[0]:%d %b %Y} → {date_range[1]:%d %b %Y}")
    for label, key in (("Category", "f_cat"), ("Sub-category", "f_sub"), ("Region", "f_region"), ("City", "f_city")):
        vals = st.session_state[key]
        if vals:
            shown = ", ".join(vals[:3]) + (f" +{len(vals)-3} more" if len(vals) > 3 else "")
            active.append(f"{label}: {shown}")

    with st.sidebar:
        st.markdown("**Export**")
        export_cols = [c for c in C.EXPECTED_COLUMNS]
        out = df[export_cols].copy()
        out["Order Date"] = out["Order Date"].dt.strftime("%Y-%m-%d")
        st.download_button("⬇ Filtered data (CSV)", out.to_csv(index=False).encode("utf-8"),
                           file_name="supermart_filtered_data.csv", mime="text/csv", use_container_width=True,
                           disabled=df.empty)
        summary = build_summary_export(df) if not df.empty else pd.DataFrame()
        st.download_button("⬇ Analytical summary (CSV)", summary.to_csv(index=False).encode("utf-8"),
                           file_name="supermart_analytical_summary.csv", mime="text/csv", use_container_width=True,
                           disabled=df.empty)
        st.caption(f"{len(df):,} of {len(full):,} records selected")

    ctx = Ctx(raw=raw, result=result, full=full, df=df, cur=C.CURRENCY_OPTIONS[cur_label],
              cur_label=cur_label, active=active, source_name=source)
    return ctx


def get_ctx() -> Ctx:
    """Called once at the top of every page: draws the shared sidebar and returns the filtered data.

    Filter widgets use fixed keys, so their state is shared by all pages. Data loading is cached,
    so rebuilding the context on every rerun is cheap and can never be stale.
    """
    try:
        st.set_page_config(page_title="Supermart Grocery Sales Dashboard", page_icon="◆", layout="wide")
    except Exception:  # noqa: BLE001  (already set by app.py)
        pass
    return bootstrap()


# ---------------------------------------------------------------- components
def header(title: str, subtitle: str, ctx: Ctx):
    st.markdown(f"<div class='hero'><div class='badge'>SapphireIQ · Supermart Grocery Sales</div>"
                f"<h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p></div>", unsafe_allow_html=True)
    chips = "".join(f"<span class='chip'>{html.escape(a)}</span>" for a in ctx.active)
    if not ctx.active:
        chips = "<span class='chip muted'>No filters applied · all records</span>"
    cur = f"<span class='chip muted'>Currency: {html.escape(ctx.cur) if ctx.cur else 'not specified'}</span>"
    st.markdown(f"<div>{chips}{cur}<span class='chip muted'>{len(ctx.df):,} records</span></div>", unsafe_allow_html=True)


def require_data(ctx: Ctx):
    """Meaningful empty state: stop the page when the filters match nothing."""
    if ctx.df.empty:
        st.markdown("<div class='empty'><h3>No records match the current filters</h3>"
                    "<p>Widen the date range or clear one or more filters in the sidebar, or press <b>Reset filters</b>.</p></div>",
                    unsafe_allow_html=True)
        st.stop()


def kpi_card(label: str, value: str, sub: str = "", purple: bool = False):
    st.markdown(f"<div class='kpi {'purple' if purple else ''}'><div class='label'>{html.escape(label)}</div>"
                f"<div class='value'>{html.escape(value)}</div><div class='sub'>{html.escape(sub)}</div></div>",
                unsafe_allow_html=True)


def kpi_row(kpis: dict, cur: str):
    cols = st.columns(6)
    items = [
        ("Total Sales", fmt_num(kpis["total_sales"], cur), f"{kpis['records']:,} records", False),
        ("Total Profit", fmt_num(kpis["total_profit"], cur), f"{fmt_num(kpis['avg_profit_per_order'], cur)} per order", True),
        ("Profit Margin", f"{kpis['profit_margin']*100:.2f}%", "Profit ÷ Sales", False),
        ("Total Orders", f"{kpis['total_orders']:,}", "Unique Order IDs", True),
        ("Avg Sales / Order", fmt_num(kpis["avg_sales_per_order"], cur), "Sales ÷ orders", False),
        ("Avg Discount", f"{kpis['avg_discount']*100:.1f}%", "Mean of records", True),
    ]
    for col, (a, b, c, p) in zip(cols, items):
        with col:
            kpi_card(a, b, c, p)


def card(parent=None):
    """White bordered card container (keyed so the theme CSS can target it)."""
    n = st.session_state.get("_card_n", 0)
    st.session_state["_card_n"] = n + 1
    return (parent or st).container(border=True, key=f"card_{n}")


def section(title: str, sub: str = ""):
    st.markdown(f"<div class='section-title'>{html.escape(title)}</div>"
                + (f"<div class='section-sub'>{html.escape(sub)}</div>" if sub else ""), unsafe_allow_html=True)


def note(text: str, warn: bool = False):
    st.markdown(f"<div class='{'warn' if warn else 'note'}'>{html.escape(text)}</div>", unsafe_allow_html=True)


def chart(fig, key: str | None = None):
    st.plotly_chart(fig, width="stretch", key=key, config={"displaylogo": False})


def insight_card(ins) -> str:
    cls = "corr" if ins.kind.startswith("Correl") else "limit" if ins.kind.startswith("Data") else ""
    e = html.escape
    return (f"<div class='insight {cls}'><span class='tag'>{e(ins.kind)}</span><h4>{e(ins.title)}</h4>"
            f"<div class='row'><b>Finding:</b> {e(ins.finding)}</div>"
            f"<div class='row'><b>Evidence:</b> {e(ins.evidence)}</div>"
            f"<div class='row'><b>Interpretation:</b> {e(ins.interpretation)}</div>"
            f"<div class='row'><b>Recommended action:</b> {e(ins.action)}</div></div>")


def fmt_table(df: pd.DataFrame, money=(), pct_cols=(), pct_pts=(), ints=()) -> "pd.io.formats.style.Styler":
    fmt = {c: "{:,.0f}" for c in money}
    fmt.update({c: "{:.2%}" for c in pct_cols})
    fmt.update({c: "{:+.2f}" for c in pct_pts})
    fmt.update({c: "{:,.0f}" for c in ints})
    return df.style.format(fmt, na_rep="–")
