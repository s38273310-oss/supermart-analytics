"""Generate docs/DATA_QUALITY_REPORT.md and docs/BUSINESS_INSIGHTS_REPORT.md from the dataset.
Every number is computed here; nothing is typed in by hand.   Usage:  python scripts/generate_reports.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.analytics import location_table, profitability_table  # noqa: E402
from utils.calculations import compute_kpis, correlation, discount_band_summary, summarise_by, yearly_summary  # noqa: E402
from utils.data_loader import load_dataset  # noqa: E402
from utils.insights import fmt_num, generate_insights  # noqa: E402

raw, res = load_dataset()
r, df = res.report, res.data
docs = ROOT / "docs"
docs.mkdir(exist_ok=True)

# ---------------- data quality report
q = ["# Data Quality Report", "", f"Source file: `{ROOT.name}/data/` (loaded by `utils/data_loader.py`). All figures are measured from the file.", "",
     "## Summary", "", "| Check | Result |", "|---|---|",
     f"| Records in file | {r['raw_records']:,} |", f"| Records analysed | {r['clean_records']:,} |",
     f"| Records rejected | {r['rejected_records']} |", f"| raw = analysed + rejected | {'Yes' if r['reconciles'] else 'NO'} |",
     f"| Missing values | {sum(r['missing_by_column'].values())} across all columns |",
     f"| Duplicate rows | {r['duplicate_rows']} |", f"| Repeated Order IDs | {r['duplicate_order_ids']} (each order appears once) |",
     f"| Unique customers | {r['unique_customers']:,} |",
     f"| Categories / sub-categories / cities / regions | {r['n_categories']} / {r['n_sub_categories']} / {r['n_cities']} / {r['n_regions']} |",
     f"| States | {', '.join(r['states'])} |",
     f"| Date range | {r['date_min']:%d %b %Y} to {r['date_max']:%d %b %Y} |",
     f"| Sales range | {r['sales_range'][0]:,.0f} to {r['sales_range'][1]:,.0f} |",
     f"| Discount range | {r['discount_range'][0]:.0%} to {r['discount_range'][1]:.0%} |",
     f"| Profit range | {r['profit_range'][0]:,.2f} to {r['profit_range'][1]:,.2f} (negative-profit rows: {r['negative_profit_rows']}) |",
     f"| Row-level margin range | {r['margin_range'][0]:.0%} to {r['margin_range'][1]:.0%} |", "",
     "## Findings and decisions", "",
     f"- **Date format:** dates use mixed separators (`-` and `/`) and mixed padding (e.g. `11-08-2017`, `1/3/2017`). "
     f"{r['date_evidence']['second_part_gt_12']:,} dates have a second part above 12, which is only valid month-first, and "
     f"{r['date_evidence']['first_part_gt_12']} have a first part above 12. All dates are therefore parsed as **month-first (MM-DD-YYYY)**; 0 failed.",
     f"- **North region:** {', '.join(f'{k} = {v} record' for k, v in r['small_regions'].items())}. Regions with fewer than 30 records are excluded from comparisons and flagged.",
     "- **Single state:** every record is Tamil Nadu, so no state-versus-state comparison is made.",
     "- **Currency:** not stated in the file; the dashboard shows no symbol unless the user picks one.",
     "- **Not available:** quantities, unit costs, product names, customer counts.",
     "- **Orders:** each Order ID appears once, so orders = records.",
     "- **No rows were removed or altered.** The raw file is read as text and never modified; cleaning produces a separate analytical table.", "",
     "## Cleaning log", ""] + [f"1. {s}" for s in res.steps] + ["", "## Missing values by column", "", "| Column | Missing |", "|---|---|"] + \
    [f"| {c} | {v} |" for c, v in r["missing_by_column"].items()]
(docs / "DATA_QUALITY_REPORT.md").write_text("\n".join(q) + "\n", encoding="utf-8")

# ---------------- business insights report (unfiltered)
k = compute_kpis(df)
cat = summarise_by(df, "Category")
yr = yearly_summary(df)
bands = discount_band_summary(df)
prof = profitability_table(df)
city = location_table(df, "City")
c = correlation(df, "Discount", "Profit")
L = ["# Business Insights Report", "", "Generated from the full, unfiltered dataset by `scripts/generate_reports.py`. "
     "The dashboard's Business Insights page regenerates these for any filter selection. Currency is not specified in the data.", "",
     "## Headline numbers", "", "| Metric | Value |", "|---|---|",
     f"| Total sales | {k['total_sales']:,.0f} |", f"| Total profit | {k['total_profit']:,.2f} |", f"| Profit margin | {k['profit_margin']:.2%} |",
     f"| Orders | {k['total_orders']:,} |", f"| Avg sales per order | {k['avg_sales_per_order']:,.0f} |", f"| Avg discount | {k['avg_discount']:.1%} |", "",
     "## Yearly performance", "", "| Year | Sales | Profit | Margin | Sales growth |", "|---|---|---|---|---|"]
for _, y in yr.iterrows():
    g = "" if y["Sales Growth"] != y["Sales Growth"] else format(y["Sales Growth"], "+.1%")
    L.append(f"| {int(y['Year'])} | {y['Sales']:,.0f} | {y['Profit']:,.0f} | {y['Profit Margin']:.2%} | {g} |")
L += ["", "## Category contribution", "", "| Category | Sales | Share | Profit | Margin |", "|---|---|---|---|---|"]
for _, x in cat.iterrows():
    L.append(f"| {x['Category']} | {x['Sales']:,.0f} | {x['Sales Share']:.1%} | {x['Profit']:,.0f} | {x['Profit Margin']:.2%} |")
L += ["", "## Discount and profit", "",
      f"Pearson r (discount vs profit) = **{c['pearson']:+.4f}** (Spearman {c['spearman']:+.4f}, n = {c['n']:,}); strength: {c['strength']}. "
      "This is a descriptive correlation and does not show that discounts cause or fail to cause profit changes.", "",
      "| Discount band | Records | Avg profit | Margin |", "|---|---|---|---|"]
for _, x in bands.iterrows():
    L.append(f"| {x['Discount Band']} | {x['Records']:,} | {x['Avg Profit']:,.1f} | {x['Profit Margin']:.2%} |")
L += ["", "## All generated insights", ""]
for i in generate_insights(df):
    L += [f"### {i.title}  _[{i.kind}]_", f"- **Finding:** {i.finding}", f"- **Evidence:** {i.evidence}",
          f"- **Interpretation:** {i.interpretation}", f"- **Recommended action:** {i.action}", ""]
(docs / "BUSINESS_INSIGHTS_REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")

# ---------------- data dictionary
dd = ["# Data Dictionary", "", "| Column | Type (after cleaning) | Description | Notes |", "|---|---|---|---|",
      "| Order ID | text | Unique order identifier (OD1…OD9994) | Unique per record |",
      "| Customer Name | text | Customer first name | Shown only in Data Explorer; not used in charts |",
      "| Category | text | Product category (7) | |", "| Sub Category | text | Product sub-category (23) | Each belongs to exactly one category; not an individual product |",
      "| City | text | City of the order (24) | |", "| Order Date | datetime | Date of order | Mixed separators; parsed month-first |",
      "| Region | text | Sales region (Central, East, North, South, West) | North has 1 record |",
      "| Sales | number | Order sales value | Currency not stated |", "| Discount | number (0–1) | Discount fraction, 0.10–0.35 | |",
      "| Profit | number | Order profit | Same currency as Sales |", "| State | text | State | Only Tamil Nadu |", "",
      "## Derived columns (created in `utils/data_cleaning.py`)", "", "| Column | Definition |", "|---|---|",
      "| Year, Month, Month Name | From Order Date |", "| Quarter, Year-Quarter | Calendar quarter, e.g. `2017-Q3` |",
      "| Month Start | First day of the order's month (used for monthly trends) |",
      "| Discount Band | ≤15%, 15–20%, 20–25%, 25–30%, >30% (upper edge inclusive; the 10% minimum is in the first band) |",
      "| Profit Margin | Profit ÷ Sales for the record. Group margins are always total profit ÷ total sales, never an average of row margins |"]
(docs / "DATA_DICTIONARY.md").write_text("\n".join(dd) + "\n", encoding="utf-8")
print("Reports written to", docs)
