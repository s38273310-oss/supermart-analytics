# Business Insights Report

Generated from the full, unfiltered dataset by `scripts/generate_reports.py`. The dashboard's Business Insights page regenerates these for any filter selection. Currency is not specified in the data.

## Headline numbers

| Metric | Value |
|---|---|
| Total sales | 14,956,982 |
| Total profit | 3,747,121.20 |
| Profit margin | 25.05% |
| Orders | 9,994 |
| Avg sales per order | 1,497 |
| Avg discount | 22.7% |

## Yearly performance

| Year | Sales | Profit | Margin | Sales growth |
|---|---|---|---|---|
| 2015 | 2,975,599 | 752,529 | 25.29% |  |
| 2016 | 3,131,959 | 797,193 | 25.45% | +5.3% |
| 2017 | 3,871,912 | 953,216 | 24.62% | +23.6% |
| 2018 | 4,977,512 | 1,244,183 | 25.00% | +28.6% |

## Category contribution

| Category | Sales | Share | Profit | Margin |
|---|---|---|---|---|
| Eggs, Meat & Fish | 2,267,401 | 15.2% | 567,357 | 25.02% |
| Snacks | 2,237,546 | 15.0% | 568,179 | 25.39% |
| Food Grains | 2,115,272 | 14.1% | 529,163 | 25.02% |
| Bakery | 2,112,281 | 14.1% | 528,521 | 25.02% |
| Fruits & Veggies | 2,100,727 | 14.0% | 530,400 | 25.25% |
| Beverages | 2,085,313 | 13.9% | 525,606 | 25.21% |
| Oil & Masala | 2,038,442 | 13.6% | 497,895 | 24.43% |

## Discount and profit

Pearson r (discount vs profit) = **+0.0000** (Spearman +0.0048, n = 9,994); strength: negligible. This is a descriptive correlation and does not show that discounts cause or fail to cause profit changes.

| Discount band | Records | Avg profit | Margin |
|---|---|---|---|
| ≤15% | 2,207 | 374.7 | 25.05% |
| 15–20% | 1,875 | 373.1 | 24.84% |
| 20–25% | 2,012 | 373.5 | 24.87% |
| 25–30% | 1,944 | 380.1 | 25.60% |
| >30% | 1,956 | 373.4 | 24.92% |

## All generated insights

### Overall business performance  _[Descriptive]_
- **Finding:** The selection generated 14.96M in sales and 3.75M in profit, a profit margin of 25.1%.
- **Evidence:** 9,994 orders; average sales per order 1,497; average discount 22.7%.
- **Interpretation:** Roughly one-quarter of every sales unit is retained as profit. This is a descriptive summary of the selected records.
- **Recommended action:** Use this margin as the benchmark when judging categories, sub-categories and locations.

### Category contribution to sales  _[Descriptive]_
- **Finding:** Eggs, Meat & Fish is the largest category with 15.2% of sales; Oil & Masala is the smallest with 13.6%.
- **Evidence:** Top 3 categories = 44.3% of sales (Eggs, Meat & Fish, Snacks, Food Grains). Gap between largest and smallest category = 10.1% of the largest.
- **Interpretation:** Sales are spread fairly evenly across categories, so no single category dominates the business.
- **Recommended action:** Protect availability and promotions for Eggs, Meat & Fish, and review whether Oil & Masala has room to grow.

### Year-over-year sales trend  _[Descriptive]_
- **Finding:** Sales in 2018 were 4.98M, up 28.6% on 2017 (3.87M).
- **Evidence:** Highest year: 2018 (4.98M). Yearly margin range: 24.6%–25.5%. Compound annual growth from 2015 to 2018 = 18.7%.
- **Interpretation:** Sales have grown while the margin stayed broadly stable, so growth came from sales volume/value rather than margin gains.
- **Recommended action:** Investigate what drove the growth years (assortment, locations, pricing) and whether it is repeatable. The data cannot identify the cause.

### Monthly pattern  _[Descriptive]_
- **Finding:** Nov is the strongest month on average (548.5K) and Feb the weakest (114.0K).
- **Evidence:** Peak-to-trough difference = 381.0%. Calculated as the average monthly total across the years in the selection.
- **Interpretation:** Because sales trend upward over the years, calendar-month averages partly reflect growth, not only seasonality.
- **Recommended action:** Plan stock and promotions around the stronger months, after confirming the pattern repeats in each year.

### Regional contribution  _[Descriptive]_
- **Finding:** West leads with 32.1% of sales (4.80M); South is the lowest among regions with enough data (16.3%).
- **Evidence:** Margins by region range from 24.7% to 25.6%.
- **Interpretation:** Regional sales differ much more than regional margins do: regions differ in volume, not profitability.
- **Recommended action:** Study what makes West work and whether it can be replicated in South.

### Small-sample region  _[Data limitation]_
- **Finding:** North (1 record) has too few records to analyse.
- **Evidence:** Rule: a region needs at least 30 records to be compared.
- **Interpretation:** Any ranking or margin figure for this region is not statistically meaningful and is excluded from region insights.
- **Recommended action:** Verify with the data owner whether the record is a mis-tagged region before drawing any conclusion about it.

### Leading sub-categories  _[Descriptive]_
- **Finding:** Health Drinks (Beverages) has the highest sales (1.05M); Health Drinks has the highest profit (267.5K).
- **Evidence:** 23 sub-categories compared. Sub-category margins range from 23.8% to 26.3%.
- **Interpretation:** The dataset has no product names, so these are sub-category groups, not individual products.
- **Recommended action:** Keep top sales and profit sub-categories well stocked and prominent.

### High sales but comparatively low profit  _[Descriptive]_
- **Finding:** 2 sub-categories sell strongly but earn below-average margin: Masalas, Spices.
- **Evidence:** Largest gap: Spices at 23.8% vs overall 25.1% (-1.23 pp). Together they account for 1.37M in sales.
- **Interpretation:** These lines add volume but retain a little less profit per unit of sales. The gaps are small (about one percentage point), so this is a prioritisation signal, not a crisis.
- **Recommended action:** Review pricing, sourcing cost and promotion depth for Spices first; cost data is not in this dataset.

### Relationship between discount and profit  _[Correlational (not causal)]_
- **Finding:** Discount and profit show a negligible linear relationship (Pearson r = 0.000); discount and sales: r = -0.006.
- **Evidence:** n = 9,994 records; Spearman rank correlation = 0.005; r² = 0.0000 (share of profit variation linearly associated with discount).
- **Interpretation:** Correlation describes how two variables move together and does not prove one causes the other. Here the association is essentially zero, so within this data higher discounts are not linked with lower or higher profit.
- **Recommended action:** Do not set discount policy from this chart alone; test discounts with a controlled comparison and add cost/quantity data.

### Profit across discount bands  _[Correlational (not causal)]_
- **Finding:** Average profit per record is highest in the 25–30% band (380) and lowest in the 15–20% band (373).
- **Evidence:** Spread between bands = 7 (1.9%). Highest margin band: 25–30% (25.60%).
- **Interpretation:** Differences between bands are small relative to the average, which agrees with the near-zero correlation. Band differences are descriptive and not evidence that a discount level causes a profit level.
- **Recommended action:** Treat discount bands as roughly equivalent in profitability unless cost-aware testing shows otherwise.

### Order value and profit  _[Correlational (not causal)]_
- **Finding:** Profit rises with order sales value (Pearson r = 0.605).
- **Evidence:** n = 9,994; Spearman = 0.592.
- **Interpretation:** Larger orders produce more profit in absolute terms, partly by construction since profit is a share of sales.
- **Recommended action:** Encourage higher-value baskets (bundles, minimum-order offers) rather than deeper discounts.

### Leading cities  _[Descriptive]_
- **Finding:** Kanyakumari has the highest sales (706.8K, 4.7%); Vellore has the highest profit (174.1K).
- **Evidence:** Top 5 cities = 22.5% of sales across 24 cities. City margins range from 24.3% to 26.4%.
- **Interpretation:** Sales are spread across many cities with no dominant location.
- **Recommended action:** Use top-performing cities as reference markets and check why lower cities trail.

### High-sales, comparatively low-profit cities  _[Descriptive]_
- **Finding:** Kanyakumari, Salem, Tenkasi have above-median sales but margins more than 0.5 pp below the overall 25.1%.
- **Evidence:** 3 of 24 cities flagged.
- **Interpretation:** Gaps are small, so treat the list as a prioritisation aid.
- **Recommended action:** Examine local pricing, discounting and product mix in these cities.

### Single-state dataset  _[Data limitation]_
- **Finding:** All records belong to one state (Tamil Nadu).
- **Evidence:** 24 cities and 5 region labels are in the selection.
- **Interpretation:** A state-versus-state comparison is not possible. 'Region' is an internal grouping that is not a geographic sub-division of the state, so it should not be read as a map location.
- **Recommended action:** Add multi-state data or a region-to-city mapping before drawing geographic strategy conclusions.

### Metrics not available in the data  _[Data limitation]_
- **Finding:** Quantities, product names, unit costs, customer counts and a currency are not provided.
- **Evidence:** Orders are counted as unique Order IDs; each Order ID appears once, so orders equal records.
- **Interpretation:** Profit-per-unit, basket-size and customer-level analysis cannot be performed, and currency is shown as unspecified unless chosen in the sidebar.
- **Recommended action:** Collect quantity, cost and product-level fields to extend the analysis.

