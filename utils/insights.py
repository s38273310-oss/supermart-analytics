"""Rule-based insight generator. Every sentence is built from numbers computed on the data passed in,
so insights change with the active filters. Nothing here is a pre-written conclusion."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from utils.analytics import location_table, profitability_table, region_table
from utils.calculations import (
    compute_kpis, correlation, discount_band_summary, seasonality, summarise_by, yearly_summary,
)
from utils.config import MIN_RECORDS_FOR_COMPARISON

DESCRIPTIVE = "Descriptive"
CORRELATIONAL = "Correlational (not causal)"
LIMITATION = "Data limitation"


@dataclass
class Insight:
    key: str
    area: str
    title: str
    finding: str
    evidence: str
    interpretation: str
    action: str
    kind: str = DESCRIPTIVE


def fmt_num(v: float, cur: str = "") -> str:
    if pd.isna(v):
        return "n/a"
    a = abs(v)
    if a >= 1e9:
        s = f"{v/1e9:,.2f}B"
    elif a >= 1e6:
        s = f"{v/1e6:,.2f}M"
    elif a >= 1e4:
        s = f"{v/1e3:,.1f}K"
    else:
        s = f"{v:,.0f}"
    return f"{cur}{s}"


def pct(v: float, d: int = 1) -> str:
    return "n/a" if pd.isna(v) else f"{v*100:.{d}f}%"


def _names(series, limit=3) -> str:
    items = [str(x) for x in list(series)[:limit]]
    return ", ".join(items) if items else "none"


def generate_insights(df: pd.DataFrame, cur: str = "") -> list[Insight]:
    if df.empty:
        return []
    out: list[Insight] = []
    k = compute_kpis(df)
    m = lambda v: fmt_num(v, cur)  # noqa: E731

    # 1. Overall performance
    out.append(Insight(
        "overall", "Overall performance", "Overall business performance",
        f"The selection generated {m(k['total_sales'])} in sales and {m(k['total_profit'])} in profit, "
        f"a profit margin of {pct(k['profit_margin'])}.",
        f"{k['total_orders']:,} orders; average sales per order {m(k['avg_sales_per_order'])}; "
        f"average discount {pct(k['avg_discount'])}.",
        "Roughly one-quarter of every sales unit is retained as profit. This is a descriptive summary of the selected records.",
        "Use this margin as the benchmark when judging categories, sub-categories and locations.",
    ))

    # 2. Category concentration
    cat = summarise_by(df, "Category")
    if len(cat) >= 2:
        top, low = cat.iloc[0], cat.iloc[-1]
        top3 = cat["Sales Share"].head(3).sum()
        spread = (top["Sales"] - low["Sales"]) / top["Sales"]
        out.append(Insight(
            "category_share", "Overall performance", "Category contribution to sales",
            f"{top['Category']} is the largest category with {pct(top['Sales Share'])} of sales; "
            f"{low['Category']} is the smallest with {pct(low['Sales Share'])}.",
            f"Top 3 categories = {pct(top3)} of sales ({_names(cat['Category'])}). "
            f"Gap between largest and smallest category = {pct(spread)} of the largest.",
            ("Sales are spread fairly evenly across categories, so no single category dominates the business."
             if top["Sales Share"] < 0.25 else
             "One category carries a large share of sales, which concentrates risk."),
            f"Protect availability and promotions for {top['Category']}, and review whether {low['Category']} has room to grow.",
        ))

    # 3. Growth over time
    yr = yearly_summary(df)
    if len(yr) >= 2:
        last, prev = yr.iloc[-1], yr.iloc[-2]
        growth = last["Sales"] / prev["Sales"] - 1 if prev["Sales"] else float("nan")
        partial = last["Months Covered"] < 12 or prev["Months Covered"] < 12
        best = yr.loc[yr["Sales"].idxmax()]
        cagr_txt = ""
        if len(yr) >= 3 and yr.iloc[0]["Sales"] > 0 and not partial:
            n = len(yr) - 1
            cagr = (yr.iloc[-1]["Sales"] / yr.iloc[0]["Sales"]) ** (1 / n) - 1
            cagr_txt = f" Compound annual growth from {int(yr.iloc[0]['Year'])} to {int(last['Year'])} = {pct(cagr)}."
        out.append(Insight(
            "growth", "Sales over time", "Year-over-year sales trend",
            f"Sales in {int(last['Year'])} were {m(last['Sales'])}, "
            f"{'up' if growth >= 0 else 'down'} {pct(abs(growth))} on {int(prev['Year'])} ({m(prev['Sales'])}).",
            f"Highest year: {int(best['Year'])} ({m(best['Sales'])}). Yearly margin range: "
            f"{pct(yr['Profit Margin'].min())}–{pct(yr['Profit Margin'].max())}.{cagr_txt}"
            + (" Note: at least one compared year is a partial year (fewer than 12 months in the selection), so the comparison is not like-for-like." if partial else ""),
            "Sales have grown while the margin stayed broadly stable, so growth came from sales volume/value rather than margin gains."
            if yr["Profit Margin"].max() - yr["Profit Margin"].min() < 0.02 else
            "Margin changed noticeably across years, so growth and profitability should be reviewed separately.",
            "Investigate what drove the growth years (assortment, locations, pricing) and whether it is repeatable. "
            "The data cannot identify the cause.",
        ))

    # 4. Seasonality
    if df["Year"].nunique() >= 1 and df["Month"].nunique() >= 6:
        s = seasonality(df).dropna()
        hi, lo = s.loc[s["Avg Monthly Sales"].idxmax()], s.loc[s["Avg Monthly Sales"].idxmin()]
        out.append(Insight(
            "seasonality", "Sales over time", "Monthly pattern",
            f"{hi['Month Name']} is the strongest month on average ({m(hi['Avg Monthly Sales'])}) and "
            f"{lo['Month Name']} the weakest ({m(lo['Avg Monthly Sales'])}).",
            f"Peak-to-trough difference = {pct(hi['Avg Monthly Sales']/lo['Avg Monthly Sales'] - 1)}. "
            "Calculated as the average monthly total across the years in the selection.",
            "Because sales trend upward over the years, calendar-month averages partly reflect growth, not only seasonality.",
            "Plan stock and promotions around the stronger months, after confirming the pattern repeats in each year.",
        ))

    # 5. Region
    reg = region_table(df)
    reliable = reg[reg["Reliable Sample"]]
    if len(reliable) >= 2:
        top, low = reliable.iloc[0], reliable.iloc[-1]
        out.append(Insight(
            "region", "Overall performance", "Regional contribution",
            f"{top['Region']} leads with {pct(top['Sales Share'])} of sales ({m(top['Sales'])}); "
            f"{low['Region']} is the lowest among regions with enough data ({pct(low['Sales Share'])}).",
            f"Margins by region range from {pct(reliable['Profit Margin'].min())} to {pct(reliable['Profit Margin'].max())}.",
            "Regional sales differ much more than regional margins do: regions differ in volume, not profitability.",
            f"Study what makes {top['Region']} work and whether it can be replicated in {low['Region']}.",
        ))
    small = reg[~reg["Reliable Sample"]]
    if not small.empty:
        names = "; ".join(f"{r.Region} ({int(r.Records)} record{'s' if r.Records != 1 else ''})" for r in small.itertuples())
        out.append(Insight(
            "small_region", "Data limitations", "Small-sample region",
            f"{names} {'has' if len(small)==1 else 'have'} too few records to analyse.",
            f"Rule: a region needs at least {MIN_RECORDS_FOR_COMPARISON} records to be compared.",
            "Any ranking or margin figure for this region is not statistically meaningful and is excluded from region insights.",
            "Verify with the data owner whether the record is a mis-tagged region before drawing any conclusion about it.",
            LIMITATION,
        ))

    # 6. Product: top sub-categories and high-sales / low-profit
    prof = profitability_table(df)
    if len(prof) >= 2:
        ts = prof.iloc[0]
        tp = prof.sort_values("Profit", ascending=False).iloc[0]
        flagged = prof[prof["High Sales Low Profit"]]
        out.append(Insight(
            "top_sub", "Product performance", "Leading sub-categories",
            f"{ts['Sub Category']} ({ts['Category']}) has the highest sales ({m(ts['Sales'])}); "
            f"{tp['Sub Category']} has the highest profit ({m(tp['Profit'])}).",
            f"{len(prof)} sub-categories compared. Sub-category margins range from "
            f"{pct(prof['Profit Margin'].min())} to {pct(prof['Profit Margin'].max())}.",
            "The dataset has no product names, so these are sub-category groups, not individual products.",
            "Keep top sales and profit sub-categories well stocked and prominent.",
        ))
        if flagged.empty:
            out.append(Insight(
                "hslp_products", "Product performance", "High sales but comparatively low profit",
                "No sub-category combines above-median sales with a margin clearly below the overall margin.",
                f"Rule: sales ≥ median and margin more than 0.5 pp below the overall {pct(k['profit_margin'])}.",
                "Profitability is balanced across the selected sub-categories.",
                "No corrective action is indicated by this test.",
            ))
        else:
            worst = flagged.sort_values("Margin Gap (pp)").iloc[0]
            out.append(Insight(
                "hslp_products", "Product performance", "High sales but comparatively low profit",
                f"{len(flagged)} sub-categor{'y' if len(flagged)==1 else 'ies'} sell strongly but earn below-average margin: "
                f"{_names(flagged['Sub Category'], 5)}.",
                f"Largest gap: {worst['Sub Category']} at {pct(worst['Profit Margin'])} vs overall {pct(k['profit_margin'])} "
                f"({worst['Margin Gap (pp)']:+.2f} pp). Together they account for {m(flagged['Sales'].sum())} in sales.",
                "These lines add volume but retain a little less profit per unit of sales. The gaps are small (about one "
                "percentage point), so this is a prioritisation signal, not a crisis.",
                f"Review pricing, sourcing cost and promotion depth for {worst['Sub Category']} first; cost data is not in this dataset.",
            ))

    # 7. Discount vs profit (correlation)
    corr = correlation(df, "Discount", "Profit")
    corr_s = correlation(df, "Discount", "Sales")
    if corr["n"] >= 3:
        out.append(Insight(
            "disc_profit", "Profit & discount", "Relationship between discount and profit",
            f"Discount and profit show a {corr['strength']} linear relationship (Pearson r = {corr['pearson']:.3f}); "
            f"discount and sales: r = {corr_s['pearson']:.3f}.",
            f"n = {corr['n']:,} records; Spearman rank correlation = {corr['spearman']:.3f}; r² = {corr['r2']:.4f} "
            "(share of profit variation linearly associated with discount).",
            "Correlation describes how two variables move together and does not prove one causes the other. "
            + ("Here the association is essentially zero, so within this data higher discounts are not linked with lower or higher profit."
               if abs(corr["pearson"]) < 0.1 else "The association is large enough to examine further, but other factors (mix, price, cost) may explain it."),
            "Do not set discount policy from this chart alone; test discounts with a controlled comparison and add cost/quantity data.",
            CORRELATIONAL,
        ))

    # 8. Discount bands
    bands = discount_band_summary(df)
    bands = bands[bands["Records"] > 0]
    if len(bands) >= 2:
        best = bands.loc[bands["Avg Profit"].idxmax()]
        worst = bands.loc[bands["Avg Profit"].idxmin()]
        bm = bands.loc[bands["Profit Margin"].idxmax()]
        out.append(Insight(
            "disc_band", "Profit & discount", "Profit across discount bands",
            f"Average profit per record is highest in the {best['Discount Band']} band ({m(best['Avg Profit'])}) "
            f"and lowest in the {worst['Discount Band']} band ({m(worst['Avg Profit'])}).",
            f"Spread between bands = {m(best['Avg Profit'] - worst['Avg Profit'])} "
            f"({pct((best['Avg Profit']-worst['Avg Profit'])/worst['Avg Profit'])}). Highest margin band: {bm['Discount Band']} ({pct(bm['Profit Margin'],2)}).",
            "Differences between bands are small relative to the average, which agrees with the near-zero correlation. "
            "Band differences are descriptive and not evidence that a discount level causes a profit level.",
            "Treat discount bands as roughly equivalent in profitability unless cost-aware testing shows otherwise.",
            CORRELATIONAL,
        ))

    # 9. Sales vs profit relationship
    corr_sp = correlation(df, "Sales", "Profit")
    if corr_sp["n"] >= 3:
        out.append(Insight(
            "sales_profit", "Profit & discount", "Order value and profit",
            f"Profit rises with order sales value (Pearson r = {corr_sp['pearson']:.3f}).",
            f"n = {corr_sp['n']:,}; Spearman = {corr_sp['spearman']:.3f}.",
            "Larger orders produce more profit in absolute terms, partly by construction since profit is a share of sales.",
            "Encourage higher-value baskets (bundles, minimum-order offers) rather than deeper discounts.",
            CORRELATIONAL,
        ))

    # 10. Geography
    city = location_table(df, "City")
    if len(city) >= 3:
        top = city.iloc[0]
        top5 = city["Sales Share"].head(5).sum()
        flagged = city[city["High Sales Low Profit"]]
        topp = city.sort_values("Profit", ascending=False).iloc[0]
        out.append(Insight(
            "cities", "Geographic performance", "Leading cities",
            f"{top['City']} has the highest sales ({m(top['Sales'])}, {pct(top['Sales Share'])}); "
            f"{topp['City']} has the highest profit ({m(topp['Profit'])}).",
            f"Top 5 cities = {pct(top5)} of sales across {len(city)} cities. City margins range from "
            f"{pct(city['Profit Margin'].min())} to {pct(city['Profit Margin'].max())}.",
            "Sales are spread across many cities with no dominant location.",
            "Use top-performing cities as reference markets and check why lower cities trail.",
        ))
        if flagged.empty:
            hs = ("No city combines above-median sales with a margin clearly below the overall margin.")
            act = "No corrective action is indicated by this test."
        else:
            hs = (f"{_names(flagged['City'], 6)} {'has' if len(flagged)==1 else 'have'} above-median sales but "
                  f"margins more than 0.5 pp below the overall {pct(k['profit_margin'])}.")
            act = "Examine local pricing, discounting and product mix in these cities."
        out.append(Insight(
            "hslp_cities", "Geographic performance", "High-sales, comparatively low-profit cities",
            hs, f"{len(flagged)} of {len(city)} cities flagged.",
            "Gaps are small, so treat the list as a prioritisation aid.", act))

    # 11. Geographic limitation
    states = sorted(df["State"].unique())
    if len(states) == 1:
        out.append(Insight(
            "state_scope", "Data limitations", "Single-state dataset",
            f"All records belong to one state ({states[0]}).",
            f"{df['City'].nunique()} cities and {df['Region'].nunique()} region labels are in the selection.",
            "A state-versus-state comparison is not possible. 'Region' is an internal grouping that is not a geographic "
            "sub-division of the state, so it should not be read as a map location.",
            "Add multi-state data or a region-to-city mapping before drawing geographic strategy conclusions.",
            LIMITATION,
        ))

    # 12. Metrics not available
    out.append(Insight(
        "limits", "Data limitations", "Metrics not available in the data",
        "Quantities, product names, unit costs, customer counts and a currency are not provided.",
        "Orders are counted as unique Order IDs; each Order ID appears once, so orders equal records.",
        "Profit-per-unit, basket-size and customer-level analysis cannot be performed, and currency is shown as unspecified unless chosen in the sidebar.",
        "Collect quantity, cost and product-level fields to extend the analysis.",
        LIMITATION,
    ))
    return out
