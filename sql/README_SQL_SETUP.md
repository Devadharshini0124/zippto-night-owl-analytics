# Zippto Night Owl — SQL Starter Pack

## Files
- `01_schema_and_tables.sql`: creates the MySQL 8 database and tables.
- `02_business_analysis_queries.sql`: business analysis queries.

## Recommended import workflow (MySQL Workbench)
1. Open MySQL Workbench and connect to your local MySQL server.
2. Open and execute `01_schema_and_tables.sql`.
3. In the Schemas panel, refresh and select `zippto_night_owl`.
4. Right-click the schema's Tables area and choose **Table Data Import Wizard**.
5. Import `data/processed/order_level_margin_corrected.csv` into `order_margin`.
   The table is already created; map the CSV columns in their existing order.
6. Import these raw files into their matching supporting tables:
   - `data/raw/experiment_assignment.csv` -> `experiment_assignment`
   - `data/raw/customers.csv` -> `customers`
   - `data/raw/stores.csv` -> `stores`
   - `data/raw/cost_rider_by_hour.csv` -> `rider_cost_by_hour`
7. Open and execute `02_business_analysis_queries.sql`.

## Important data notes
- Use `created_at_ist` for time analysis. The original `created_at` values have mixed timestamp formats.
- The processed margin file has one row per cleaned order ID and contains precomputed revenue and cost fields.
- Query 8 is an order-frequency/AOV summary. It does not reproduce the full customer-level causal margin test in the Python script.
- The experiment's Python analysis includes fixed cost for zero-order store-nights; the per-order corrected CSV cannot represent those nights as order rows.
- Refund rows should be treated as adjustments linked to original orders, not as delivery events.
- Cancelled-order rider assignment is not proof of dispatch or incurred rider cost.

## Validation
After import, compare the `order_margin` row count and status counts with:
- `data/processed/data_quality_audit.json`
- Delivered: 316,981
- Refunded: 10,005
- Cancelled: 8,661
- Total: 335,647
