"""Reusable cleaning and feature-engineering functions.

Design rules
- The raw dataframe is never modified; every function returns a new object.
- No record is silently dropped. Rows that cannot be used are moved to a
  ``rejected`` frame and counted, so ``raw = clean + rejected`` always reconciles.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from utils.config import (
    DISCOUNT_BIN_EDGES, DISCOUNT_BIN_LABELS, EXPECTED_COLUMNS, NUMERIC_COLUMNS,
)

TEXT_COLUMNS = ["Order ID", "Customer Name", "Category", "Sub Category", "City", "Region", "State"]


class DataValidationError(ValueError):
    """Raised when the supplied file cannot be used at all (e.g. missing columns)."""


@dataclass
class CleaningResult:
    data: pd.DataFrame                      # analytical dataset
    rejected: pd.DataFrame                  # rows excluded (empty in the supplied file)
    report: dict = field(default_factory=dict)
    steps: list = field(default_factory=list)  # human-readable cleaning log


def validate_columns(df: pd.DataFrame) -> None:
    missing = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    if missing:
        raise DataValidationError(
            "The file is missing required column(s): " + ", ".join(missing)
            + ". Expected: " + ", ".join(EXPECTED_COLUMNS)
        )


def parse_order_dates(series: pd.Series) -> pd.Series:
    """Parse mixed-separator dates ('11-08-2017', '1/3/2017') as month-first (MM-DD-YYYY)."""
    normalised = series.astype("string").str.strip().str.replace("/", "-", regex=False)
    return pd.to_datetime(normalised, format="%m-%d-%Y", errors="coerce")


def date_order_evidence(series: pd.Series) -> dict:
    """Count how many dates can only be month-first / day-first (evidence for the parsing rule)."""
    parts = (series.astype("string").str.strip().str.replace("/", "-", regex=False)
             .str.extract(r"^(\d{1,2})-(\d{1,2})-(\d{4})$").astype("float"))
    return {
        "first_part_gt_12": int((parts[0] > 12).sum()),   # would prove day-first
        "second_part_gt_12": int((parts[1] > 12).sum()),  # proves month-first
        "unparseable_pattern": int(parts.isna().any(axis=1).sum()),
        "separators": sorted(set("".join(ch for ch in str(v) if not ch.isdigit())
                                    for v in series.dropna().unique())),
    }


def add_discount_band(discount: pd.Series) -> pd.Series:
    return pd.cut(discount, bins=DISCOUNT_BIN_EDGES, labels=DISCOUNT_BIN_LABELS,
                  include_lowest=True, right=True)


def add_date_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    d = out["Order Date"]
    out["Year"] = d.dt.year.astype("int64")
    out["Quarter"] = "Q" + d.dt.quarter.astype(str)
    out["Year-Quarter"] = d.dt.year.astype(str) + "-Q" + d.dt.quarter.astype(str)
    out["Month"] = d.dt.month.astype("int64")
    out["Month Name"] = d.dt.strftime("%b")
    out["Month Start"] = d.dt.to_period("M").dt.to_timestamp()
    return out


def clean_dataset(raw: pd.DataFrame) -> CleaningResult:
    """Return the analytical dataset plus a full audit trail. ``raw`` is left untouched."""
    validate_columns(raw)
    n_raw = len(raw)
    steps: list[str] = []
    df = raw[EXPECTED_COLUMNS].copy()

    # 1. Trim whitespace in text columns.
    changed = 0
    for col in TEXT_COLUMNS:
        s = df[col].astype("string")
        stripped = s.str.strip()
        changed += int((s != stripped).fillna(False).sum())
        df[col] = stripped
    steps.append(f"Trimmed leading/trailing whitespace in text columns ({changed} cell(s) changed).")

    # 2. Numeric conversion.
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    steps.append("Converted Sales, Discount and Profit to numeric (invalid text becomes missing).")

    # 3. Dates.
    evidence = date_order_evidence(raw["Order Date"])
    df["Order Date"] = parse_order_dates(raw["Order Date"])
    steps.append(
        "Parsed Order Date as month-first (MM-DD-YYYY) after normalising '/' and '-' separators. "
        f"Evidence: {evidence['second_part_gt_12']:,} dates have a second part > 12 (only valid "
        f"month-first) and {evidence['first_part_gt_12']:,} have a first part > 12 (would indicate day-first)."
    )

    # 4. Reject unusable rows (not delete silently).
    required = ["Order ID", "Category", "Sub Category", "City", "Region", "Order Date", "Sales", "Discount", "Profit"]
    bad_mask = df[required].isna().any(axis=1) | (df["Sales"] < 0)
    rejected = raw.loc[bad_mask].copy()
    df = df.loc[~bad_mask].copy()
    steps.append(f"Quarantined {int(bad_mask.sum())} row(s) with missing/invalid required values "
                 "(kept in the 'rejected' table, never discarded silently).")

    # 5. Exact-duplicate handling: flag, do not drop.
    dup_rows = int(df.duplicated(keep=False).sum())
    dup_ids = int(df["Order ID"].duplicated(keep=False).sum())
    steps.append(f"Duplicate check: {dup_rows} fully duplicated row(s), {dup_ids} repeated Order ID(s); "
                 "nothing removed.")

    # 6. Derived fields.
    df = add_date_features(df)
    df["Discount Band"] = add_discount_band(df["Discount"])
    df["Profit Margin"] = np.where(df["Sales"] > 0, df["Profit"] / df["Sales"], np.nan)
    steps.append("Added Year, Quarter, Year-Quarter, Month, Month Name, Month Start, Discount Band and row-level Profit Margin.")

    df = df.sort_values(["Order Date", "Order ID"], kind="stable").reset_index(drop=True)
    for col in ["Category", "Sub Category", "City", "Region", "State"]:
        df[col] = df[col].astype(str)

    report = build_quality_report(raw, df, rejected, evidence)
    return CleaningResult(data=df, rejected=rejected, report=report, steps=steps)


def build_quality_report(raw: pd.DataFrame, clean: pd.DataFrame,
                         rejected: pd.DataFrame, evidence: dict | None = None) -> dict:
    """Compute the data-quality facts (all values are measured, none are hard-coded)."""
    evidence = evidence or date_order_evidence(raw["Order Date"])
    region_counts = clean["Region"].value_counts()
    sales, disc, profit = clean["Sales"], clean["Discount"], clean["Profit"]
    return {
        "raw_records": int(len(raw)),
        "clean_records": int(len(clean)),
        "rejected_records": int(len(rejected)),
        "reconciles": int(len(raw)) == int(len(clean)) + int(len(rejected)),
        "columns": list(raw.columns),
        "missing_by_column": {c: int(raw[c].isna().sum()) for c in raw.columns},
        "duplicate_rows": int(raw.duplicated().sum()),
        "duplicate_order_ids": int(raw["Order ID"].duplicated().sum()),
        "unique_order_ids": int(raw["Order ID"].nunique()),
        "unique_customers": int(raw["Customer Name"].nunique()),
        "n_categories": int(clean["Category"].nunique()),
        "n_sub_categories": int(clean["Sub Category"].nunique()),
        "n_cities": int(clean["City"].nunique()),
        "n_regions": int(clean["Region"].nunique()),
        "states": sorted(clean["State"].unique().tolist()),
        "region_counts": region_counts.to_dict(),
        "small_regions": region_counts[region_counts < 30].to_dict(),
        "date_min": clean["Order Date"].min(),
        "date_max": clean["Order Date"].max(),
        "date_evidence": evidence,
        "sales_range": (float(sales.min()), float(sales.max())),
        "discount_range": (float(disc.min()), float(disc.max())),
        "profit_range": (float(profit.min()), float(profit.max())),
        "negative_profit_rows": int((profit < 0).sum()),
        "zero_sales_rows": int((sales <= 0).sum()),
        "discount_outside_0_1": int(((disc < 0) | (disc > 1)).sum()),
        "margin_range": (float(clean["Profit Margin"].min()), float(clean["Profit Margin"].max())),
        "sub_categories_in_multiple_categories": int(
            (clean.groupby("Sub Category")["Category"].nunique() > 1).sum()),
    }
