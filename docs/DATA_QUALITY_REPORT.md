# Data Quality Report

Source file: `supermart-analytics/data/` (loaded by `utils/data_loader.py`). All figures are measured from the file.

## Summary

| Check | Result |
|---|---|
| Records in file | 9,994 |
| Records analysed | 9,994 |
| Records rejected | 0 |
| raw = analysed + rejected | Yes |
| Missing values | 0 across all columns |
| Duplicate rows | 0 |
| Repeated Order IDs | 0 (each order appears once) |
| Unique customers | 50 |
| Categories / sub-categories / cities / regions | 7 / 23 / 24 / 5 |
| States | Tamil Nadu |
| Date range | 03 Jan 2015 to 30 Dec 2018 |
| Sales range | 500 to 2,500 |
| Discount range | 10% to 35% |
| Profit range | 25.25 to 1,120.95 (negative-profit rows: 0) |
| Row-level margin range | 5% to 45% |

## Findings and decisions

- **Date format:** dates use mixed separators (`-` and `/`) and mixed padding (e.g. `11-08-2017`, `1/3/2017`). 5,952 dates have a second part above 12, which is only valid month-first, and 0 have a first part above 12. All dates are therefore parsed as **month-first (MM-DD-YYYY)**; 0 failed.
- **North region:** North = 1 record. Regions with fewer than 30 records are excluded from comparisons and flagged.
- **Single state:** every record is Tamil Nadu, so no state-versus-state comparison is made.
- **Currency:** not stated in the file; the dashboard shows no symbol unless the user picks one.
- **Not available:** quantities, unit costs, product names, customer counts.
- **Orders:** each Order ID appears once, so orders = records.
- **No rows were removed or altered.** The raw file is read as text and never modified; cleaning produces a separate analytical table.

## Cleaning log

1. Trimmed leading/trailing whitespace in text columns (0 cell(s) changed).
1. Converted Sales, Discount and Profit to numeric (invalid text becomes missing).
1. Parsed Order Date as month-first (MM-DD-YYYY) after normalising '/' and '-' separators. Evidence: 5,952 dates have a second part > 12 (only valid month-first) and 0 have a first part > 12 (would indicate day-first).
1. Quarantined 0 row(s) with missing/invalid required values (kept in the 'rejected' table, never discarded silently).
1. Duplicate check: 0 fully duplicated row(s), 0 repeated Order ID(s); nothing removed.
1. Added Year, Quarter, Year-Quarter, Month, Month Name, Month Start, Discount Band and row-level Profit Margin.

## Missing values by column

| Column | Missing |
|---|---|
| Order ID | 0 |
| Customer Name | 0 |
| Category | 0 |
| Sub Category | 0 |
| City | 0 |
| Order Date | 0 |
| Region | 0 |
| Sales | 0 |
| Discount | 0 |
| Profit | 0 |
| State | 0 |
