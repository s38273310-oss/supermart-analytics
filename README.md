# Supermart Grocery Sales Dashboard

An interactive business-intelligence dashboard built with **Python, Pandas, Plotly and Streamlit** for the SapphireIQ student project *"Supermart Grocery Sales Dashboard"*. It turns 9,994 grocery orders into answers to the four management questions in the project brief (`docs/SapphireIQ_Project_Brief.pdf`).

## 1. Problem statement

Management wants one place to understand **sales, profit, products, discounts and geography** without reading the whole dataset. The brief defines four objectives:

| # | Business question | Tasks from the brief | Where it is answered |
|---|---|---|---|
| 1 | How is the overall business performing? | Total sales & profit · category share of sales · sales over time · top regions | Executive Overview, Sales Analysis |
| 2 | Which products and categories drive sales and profit? | Top categories / sub-categories by sales · high sales but comparatively low profit | Product Analysis |
| 3 | How are discounts and profit related? | Categories and regions with highest profit · discount–profit relationship | Profit & Discount Analysis |
| 4 | Which locations contribute most? | States and cities with highest sales · high sales but comparatively low profit | Geographic Analysis |

## 2. Technologies

Python 3.10+ · Pandas · NumPy · Plotly · Streamlit · pytest (Streamlit `AppTest` for UI tests).

## 3. Dataset

`data/Supermart Grocery Sales - Retail Analytics Dataset (2).csv` — 9,994 records, 11 columns: Order ID, Customer Name, Category, Sub Category, City, Order Date, Region, Sales, Discount, Profit, State. Full column definitions are in [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md).

Verified facts: 7 categories · 23 sub-categories · 24 cities · 5 regions · 1 state (Tamil Nadu) · 2015-01-03 to 2018-12-30 · no missing values · no duplicates · each Order ID appears once.

**Limitations to keep in mind**

- No product names: *sub-categories are not individual products* and the dashboard never calls them products.
- No quantity, cost or customer-count fields, so none are shown.
- **Currency is not stated.** No symbol is assumed; pick one in the sidebar if you know it.
- Only one state, so there is no state-vs-state comparison.
- The **North** region has **a single record**; it is flagged and excluded from rankings and comparisons (rule: at least 30 records).

## 4. Data cleaning methodology

Implemented in `utils/data_cleaning.py` and `utils/data_loader.py`; full log in [`docs/DATA_QUALITY_REPORT.md`](docs/DATA_QUALITY_REPORT.md).

1. The CSV is read **as text** and never modified (original preserved).
2. Text is trimmed; Sales, Discount and Profit are converted to numbers.
3. **Dates** have mixed separators (`-` and `/`) and padding. They are parsed **month-first (MM-DD-YYYY)**. Evidence: 5,952 dates have a second part above 12 (only valid month-first) and none has a first part above 12. All 9,994 parse.
4. Rows with missing or invalid required values would be **quarantined into a `rejected` table, not silently dropped**. In this file there are none, and the tests assert `raw = analysed + rejected`.
5. Duplicates are checked and flagged, not removed (none found).
6. Derived fields: Year, Quarter, Year-Quarter, Month, Month Name, Month Start, Discount Band, row-level Profit Margin.

## 5. Analytical methodology

- **Margin** = total profit ÷ total sales (never an average of row margins). **Orders** = unique Order IDs. **Avg discount** = mean of the Discount column.
- **High sales, comparatively low profit:** a sub-category or city is flagged when its sales are at or above the median **and** its margin is more than **0.5 percentage points** below the overall margin (adjustable on the Product page). The tolerance exists because margins differ by only ±1.3 pp, so flagging tiny gaps would mislead.
- **Discount vs profit:** Pearson correlation (primary) with Spearman as a rank-based check. Results are presented as association only, never as cause.
- **Discount bands:** ≤15%, 15–20%, 20–25%, 25–30%, >30% (upper edges inclusive).
- **Insights** (`utils/insights.py`) are generated from the filtered data by rules; every sentence is built from computed values and each insight is tagged *Descriptive*, *Correlational (not causal)* or *Data limitation*.
- **Map:** the CSV has city names only. Bubbles use approximate city-centre coordinates stored in `utils/config.py` (reference data, labelled as approximate on the page).

## 6. Dashboard features

Seven pages: **Executive Overview · Sales Analysis · Product Analysis · Profit & Discount · Geographic Analysis · Data Explorer · Business Insights.**

- Sidebar filters: date range, category, sub-category, region, city; **Reset filters**; active filters shown as chips on every page.
- Every KPI, chart, table and insight recalculates from the filtered data.
- Click a category bar on Product Analysis to focus the sub-category views (interactive chart filtering).
- Downloads: filtered data (CSV), analytical summary (CSV), profitability table (CSV), explorer records (CSV), insights (Markdown).
- Data Explorer: search by Order ID or customer, filter, sort, rows per page, pagination, dataset statistics, cleaning log. Customer names appear **only** here.
- Empty states (no matching records), loading spinner, error handling for missing/invalid files, optional upload of another CSV with the same columns.
- Configurable currency symbol.

## 7. Key findings (full, unfiltered data)

| Finding | Value |
|---|---|
| Total sales / profit / margin | 14,956,982 / 3,747,121 / **25.05%** |
| Orders · avg sales per order · avg discount | 9,994 · 1,497 · 22.7% |
| Largest category | Eggs, Meat & Fish, 15.2% of sales; categories are evenly spread (13.6%–15.2%) |
| Sales growth | 2015 → 2018: 2.98M → 4.98M (+5.3%, +23.6%, +28.6% per year); margin stayed near 25% |
| Leading region | West, 32.1% of sales; margins by region 24.7%–25.6% |
| Top sub-category | Health Drinks: highest sales (1.05M) and profit (267.5K) |
| High sales, comparatively low profit | Sub-categories: Masalas, Spices · Cities: Kanyakumari, Salem, Tenkasi (gaps of 0.6–1.2 pp, small) |
| Discount vs profit | Pearson r ≈ **0.000** (negligible); discount bands have near-identical average profit |
| Sales vs profit | r ≈ 0.61: larger orders earn more profit in absolute terms |

These are **descriptive**. The data cannot show why sales grew or whether changing discounts would change profit. See [`docs/BUSINESS_INSIGHTS_REPORT.md`](docs/BUSINESS_INSIGHTS_REPORT.md).

## 8. Project structure

```
supermart-analytics/
├── app.py                      # entry point + navigation
├── requirements.txt
├── pytest.ini
├── README.md
├── .gitignore
├── .streamlit/config.toml      # light theme, sapphire accent
├── data/                       # the supplied CSV
├── pages/                      # 1_Executive_Overview … 7_Business_Insights
├── utils/
│   ├── config.py               # paths, palette, constants
│   ├── data_loader.py          # CSV loading + validation
│   ├── data_cleaning.py        # cleaning, date parsing, features, quality report
│   ├── calculations.py         # KPIs, summaries, trends, correlation
│   ├── analytics.py            # rankings, flags, filters, exports
│   ├── insights.py             # data-driven insight generator
│   ├── visualizations.py       # Plotly figure builders
│   └── ui.py                   # CSS, sidebar filters, cards, empty states
├── tests/                      # test_data.py, test_calculations.py, test_app.py
├── scripts/generate_reports.py # builds the docs below from the data
└── docs/                       # data dictionary, quality report, insights report, project brief
```

## 9. Installation (macOS)

```bash
cd supermart-analytics
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 10. Run

```bash
streamlit run app.py
```

Open http://localhost:8501. To use another CSV with the same columns: `SUPERMART_DATA_PATH="/path/to/file.csv" streamlit run app.py`, or use **Data source** in the sidebar.

## 11. Tests

```bash
pytest -q
```

56 tests: data loading and cleaning, calculations reconciled against independent Pandas/NumPy results, filters, search, insight generation, and an end-to-end run of every page (including filters, reset, empty state, currency). Regenerate the reports with `python scripts/generate_reports.py`.

## 12. Publish on GitHub

```bash
cd supermart-analytics
git init
git add .
git commit -m "Supermart Grocery Sales Dashboard"
git branch -M main
# create an empty repo on github.com first, then:
git remote add origin https://github.com/<your-username>/supermart-analytics.git
git push -u origin main
```

To host it free, deploy the repo on Streamlit Community Cloud with `app.py` as the main file.

## 13. Future improvements

Add quantity and unit-cost data for true profit-per-unit analysis; add product names; add multi-state data for real geographic comparison; add forecasting once cost and seasonality drivers are known; confirm and set the currency.
