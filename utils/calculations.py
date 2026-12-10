"""Core, pure metric calculations (no Streamlit, no plotting). Everything is derived from the dataframe passed in."""
from __future__ import annotations

import numpy as np
import pandas as pd

from utils.config import DISCOUNT_BIN_LABELS


def safe_div(num: float, den: float) -> float:
    return float(num) / float(den) if den not in (0, None) and not pd.isna(den) and den != 0 else float("nan")


def compute_kpis(df: pd.DataFrame) -> dict:
    """Headline KPIs. Orders = unique Order IDs. Margin = total profit / total sales."""
    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Profit"].sum())
    orders = int(df["Order ID"].nunique())
    return {
        "total_sales": total_sales,
        "total_profit": total_profit,
        "profit_margin": safe_div(total_profit, total_sales),
        "total_orders": orders,
        "avg_sales_per_order": safe_div(total_sales, orders),
        "avg_profit_per_order": safe_div(total_profit, orders),
        "avg_discount": float(df["Discount"].mean()) if len(df) else float("nan"),
        "records": int(len(df)),
    }


def summarise_by(df: pd.DataFrame, by: str | list[str], sort_by: str = "Sales",
                 ascending: bool = False) -> pd.DataFrame:
    """Sales / profit / margin / discount summary for any grouping."""
    by_list = [by] if isinstance(by, str) else list(by)
    g = df.groupby(by_list, observed=True, sort=False)
    out = g.agg(
        Sales=("Sales", "sum"),
        Profit=("Profit", "sum"),
        Orders=("Order ID", "nunique"),
        Records=("Order ID", "size"),
        **{"Avg Discount": ("Discount", "mean")},
    ).reset_index()
    out["Profit Margin"] = np.where(out["Sales"] > 0, out["Profit"] / out["Sales"], np.nan)
    tot_s, tot_p = out["Sales"].sum(), out["Profit"].sum()
    out["Sales Share"] = out["Sales"] / tot_s if tot_s else np.nan
    out["Profit Share"] = out["Profit"] / tot_p if tot_p else np.nan
    out["Avg Sales per Order"] = np.where(out["Orders"] > 0, out["Sales"] / out["Orders"], np.nan)
    return out.sort_values(sort_by, ascending=ascending, kind="stable").reset_index(drop=True)


def monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    """One row per calendar month present in the data (gaps are not interpolated)."""
    m = summarise_by(df, "Month Start", sort_by="Month Start", ascending=True)
    return m[["Month Start", "Sales", "Profit", "Orders", "Profit Margin"]]


def yearly_summary(df: pd.DataFrame) -> pd.DataFrame:
    y = summarise_by(df, "Year", sort_by="Year", ascending=True)
    months = df.groupby("Year")["Month"].nunique().rename("Months Covered").reset_index()
    y = y.merge(months, on="Year", how="left")
    y["Sales Growth"] = y["Sales"].pct_change()
    y["Profit Growth"] = y["Profit"].pct_change()
    return y


def quarterly_summary(df: pd.DataFrame) -> pd.DataFrame:
    return summarise_by(df, "Year-Quarter", sort_by="Year-Quarter", ascending=True)


def month_by_year_matrix(df: pd.DataFrame, metric: str = "Sales") -> pd.DataFrame:
    """Rows = month number 1..12, columns = year; used for the month-by-month year comparison."""
    pivot = df.pivot_table(index="Month", columns="Year", values=metric, aggfunc="sum")
    return pivot.reindex(range(1, 13))


def yoy_available(df: pd.DataFrame) -> bool:
    return df["Year"].nunique() >= 2


def seasonality(df: pd.DataFrame) -> pd.DataFrame:
    """Average monthly sales per calendar month, averaged across the years present."""
    per_month = df.groupby(["Year", "Month"])["Sales"].sum().reset_index()
    out = per_month.groupby("Month")["Sales"].mean().reindex(range(1, 13)).rename("Avg Monthly Sales").reset_index()
    out["Month Name"] = pd.to_datetime(out["Month"], format="%m").dt.strftime("%b")
    return out


def discount_band_summary(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("Discount Band", observed=False)
    out = g.agg(Records=("Order ID", "size"), Sales=("Sales", "sum"), Profit=("Profit", "sum"),
                **{"Avg Sales": ("Sales", "mean"), "Avg Profit": ("Profit", "mean")}).reset_index()
    out["Profit Margin"] = np.where(out["Sales"] > 0, out["Profit"] / out["Sales"], np.nan)
    out["Discount Band"] = pd.Categorical(out["Discount Band"], categories=DISCOUNT_BIN_LABELS, ordered=True)
    return out.sort_values("Discount Band").reset_index(drop=True)


def strength_label(r: float) -> str:
    if pd.isna(r):
        return "undefined"
    a = abs(r)
    if a < 0.1:
        return "negligible"
    if a < 0.3:
        return "weak"
    if a < 0.5:
        return "moderate"
    if a < 0.7:
        return "moderately strong"
    return "strong"


def correlation(df: pd.DataFrame, a: str, b: str) -> dict:
    """Pearson (primary) and Spearman (robustness) correlation between two numeric columns."""
    sub = df[[a, b]].dropna()
    n = len(sub)
    if n < 3 or sub[a].nunique() < 2 or sub[b].nunique() < 2:
        return {"pearson": float("nan"), "spearman": float("nan"), "r2": float("nan"),
                "n": n, "strength": "undefined", "direction": "none"}
    r = float(sub[a].corr(sub[b], method="pearson"))
    # Spearman = Pearson correlation of the ranks (computed directly so scipy is not required).
    rho = float(sub[a].rank().corr(sub[b].rank(), method="pearson"))
    return {"pearson": r, "spearman": rho, "r2": r * r, "n": n, "strength": strength_label(r),
            "direction": "positive" if r > 0 else "negative" if r < 0 else "none"}
