# Data Dictionary

| Column | Type (after cleaning) | Description | Notes |
|---|---|---|---|
| Order ID | text | Unique order identifier (OD1…OD9994) | Unique per record |
| Customer Name | text | Customer first name | Shown only in Data Explorer; not used in charts |
| Category | text | Product category (7) | |
| Sub Category | text | Product sub-category (23) | Each belongs to exactly one category; not an individual product |
| City | text | City of the order (24) | |
| Order Date | datetime | Date of order | Mixed separators; parsed month-first |
| Region | text | Sales region (Central, East, North, South, West) | North has 1 record |
| Sales | number | Order sales value | Currency not stated |
| Discount | number (0–1) | Discount fraction, 0.10–0.35 | |
| Profit | number | Order profit | Same currency as Sales |
| State | text | State | Only Tamil Nadu |

## Derived columns (created in `utils/data_cleaning.py`)

| Column | Definition |
|---|---|
| Year, Month, Month Name | From Order Date |
| Quarter, Year-Quarter | Calendar quarter, e.g. `2017-Q3` |
| Month Start | First day of the order's month (used for monthly trends) |
| Discount Band | ≤15%, 15–20%, 20–25%, 25–30%, >30% (upper edge inclusive; the 10% minimum is in the first band) |
| Profit Margin | Profit ÷ Sales for the record. Group margins are always total profit ÷ total sales, never an average of row margins |
