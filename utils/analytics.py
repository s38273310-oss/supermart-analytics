"""Higher-level analytics built on calculations.py: rankings, flags and export tables."""
from __future__ import annotations

import numpy as np
import pandas as pd

from utils.calculations import compute_kpis, summarise_by
from utils.config import DEFAULT_MARGIN_TOLERANCE_PP, MIN_RECORDS_FOR_COMPARISON


def top_n(summary: pd.DataFrame, metric: str, n: int = 10) -> pd.DataFrame:
    return summary.sort_values(metric, ascending=False, kind="stable").head(n).reset_index(drop=True)


def bottom_n(summary: pd.DataFrame, metric: str, n: int = 5) -> pd.DataFrame:
    return summary.sort_values(metric, ascending=True, kind="stable").head(n).reset_index(drop=True)


def flag_high_sales_low_profit(summary: pd.DataFrame, portfolio_margin: float,
                               tolerance_pp: float = DEFAULT_MARGIN_TOLERANCE_PP) -> pd.DataFrame:
    """Flag groups that sell a lot but earn comparatively little.

    Rule (documented in README): a group is flagged when
      * its Sales are at or above the median Sales of the compared groups  ("high sales"), AND
      * its Profit Margin is below the overall margin of the whole selection by more than
        ``tolerance_pp`` percentage points ("comparatively low profit"). The tolerance stops trivial gaps
        (e.g. 0.01 pp) from being flagged.
    Extra columns: margin gap in percentage points and sales-rank vs profit-rank gap.
    """
    out = summary.copy()
    if out.empty:
        out["High Sales"] = out["Low Margin"] = out["High Sales Low Profit"] = pd.Series(dtype=bool)
        return out
    median_sales = out["Sales"].median()
    out["High Sales"] = out["Sales"] >= median_sales
    out["Low Margin"] = out["Profit Margin"] < (portfolio_margin - tolerance_pp / 100)
    out["High Sales Low Profit"] = out["High Sales"] & out["Low Margin"]
    out["Margin Gap (pp)"] = (out["Profit Margin"] - portfolio_margin) * 100
    out["Sales Rank"] = out["Sales"].rank(ascending=False, method="min").astype(int)
    out["Profit Rank"] = out["Profit"].rank(ascending=False, method="min").astype(int)
    out["Rank Gap"] = out["Profit Rank"] - out["Sales Rank"]  # positive = profit rank worse than sales rank
    return out


def profitability_table(df: pd.DataFrame, tolerance_pp: float = DEFAULT_MARGIN_TOLERANCE_PP) -> pd.DataFrame:
    """Category x Sub-category profitability table with the high-sales/low-profit flag."""
    s = summarise_by(df, ["Category", "Sub Category"])
    kpi = compute_kpis(df)
    s = flag_high_sales_low_profit(s, kpi["profit_margin"], tolerance_pp)
    return s


def location_table(df: pd.DataFrame, by: str = "City",
                   tolerance_pp: float = DEFAULT_MARGIN_TOLERANCE_PP) -> pd.DataFrame:
    s = summarise_by(df, by)
    kpi = compute_kpis(df)
    s = flag_high_sales_low_profit(s, kpi["profit_margin"], tolerance_pp)
    s["Reliable Sample"] = s["Records"] >= MIN_RECORDS_FOR_COMPARISON
    return s


def region_table(df: pd.DataFrame) -> pd.DataFrame:
    s = summarise_by(df, "Region")
    s["Reliable Sample"] = s["Records"] >= MIN_RECORDS_FOR_COMPARISON
    return s


def build_summary_export(df: pd.DataFrame) -> pd.DataFrame:
    """One long-format analytical summary (overall + each dimension) for CSV download."""
    kpi = compute_kpis(df)
    rows = [{
        "Section": "Overall", "Name": "All filtered records", "Sales": kpi["total_sales"],
        "Profit": kpi["total_profit"], "Profit Margin": kpi["profit_margin"], "Orders": kpi["total_orders"],
        "Avg Discount": kpi["avg_discount"], "Sales Share": 1.0,
    }]
    frames = [pd.DataFrame(rows)]
    for section, col in [("Category", "Category"), ("Sub Category", "Sub Category"), ("Region", "Region"),
                         ("City", "City"), ("Year", "Year"), ("Discount Band", "Discount Band")]:
        if len(df) == 0:
            continue
        s = summarise_by(df, col)
        s = s.rename(columns={col: "Name"})
        s["Name"] = s["Name"].astype(str)
        s.insert(0, "Section", section)
        frames.append(s[["Section", "Name", "Sales", "Profit", "Profit Margin", "Orders", "Avg Discount", "Sales Share"]])
    return pd.concat(frames, ignore_index=True)


def search_records(df: pd.DataFrame, query: str) -> pd.DataFrame:
    """Case-insensitive substring search across Order ID and Customer Name."""
    q = (query or "").strip()
    if not q:
        return df
    mask = (df["Order ID"].str.contains(q, case=False, regex=False, na=False)
            | df["Customer Name"].str.contains(q, case=False, regex=False, na=False))
    return df[mask]


def apply_filters(df: pd.DataFrame, date_range=None, categories=None, sub_categories=None,
                  regions=None, cities=None) -> pd.DataFrame:
    """Pure filter function (used by the sidebar and by the tests). Empty/None list = no restriction."""
    out = df
    if date_range and len(date_range) == 2 and date_range[0] is not None and date_range[1] is not None:
        start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
        out = out[(out["Order Date"] >= start) & (out["Order Date"] <= end)]
    if categories:
        out = out[out["Category"].isin(categories)]
    if sub_categories:
        out = out[out["Sub Category"].isin(sub_categories)]
    if regions:
        out = out[out["Region"].isin(regions)]
    if cities:
        out = out[out["City"].isin(cities)]
    return out
