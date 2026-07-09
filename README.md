# Olist E-Commerce Analytics & Churn Prediction

Multi-phase project using the Olist Brazilian E-Commerce Public Dataset (Kaggle).

## Data Setup
Raw CSVs and `data/processed/master_orders.csv` are **not tracked in git** (see
`.gitignore`) — they're large and fully reproducible. To set up:
1. Download "Brazilian E-Commerce Public Dataset by Olist" from Kaggle
2. Place the 9 CSVs into `data/raw/`
3. Run `python3 src/build_master.py` to regenerate `data/processed/master_orders.csv`

## Structure
```
Olist_project/
├── data/raw/          # original CSVs (9 files), untouched
├── data/processed/    # master_orders.csv - cleaned, deduplicated, feature-enriched
├── src/               # Python scripts (see below)
├── notebooks/         # eda.ipynb - full narrative EDA notebook
├── sql/               # SQL scripts (Phase 2)
├── results/           # figures/, summary txt files
└── README.md
```

## Scripts (src/) and run order
1. `load_data.py` - loads all 9 CSVs, prints schema + row counts (sanity check only)
2. `eda_analysis.py` - prints every EDA finding to terminal (mirrors the notebook)
3. `build_master.py` - required: builds `data/processed/master_orders.csv`
4. `make_plots.py` - saves all 13 standalone chart PNGs to `results/figures/`
5. `build_notebook.py` - regenerates `notebooks/eda.ipynb` from scratch (optional - already built)

## Phase 1 - Setup, Ingestion, EDA - COMPLETE

### Master table (data/processed/master_orders.csv)
One row per order (99,441 rows, 32 columns). Built from orders + customers + aggregated
order_items + aggregated payments + aggregated reviews. Includes derived features used
throughout the EDA and needed downstream:

| Feature | Description |
|---|---|
| freight_pct | freight as % of item price |
| order_purchase_dow / order_purchase_hour | timing features |
| is_late | 1 if delivered after the estimated date |
| avg_review_score | mean review score for the order |
| customer_order_seq | 1st/2nd/3rd... order for that person (via customer_unique_id) |
| is_repeat_customer | 1 if that person placed more than one order |
| total_order_value | item price + freight |

### Key findings
- Date range: Sept 2016 - Oct 2018. Order volume grew steadily, but AOV stayed flat
  (~R$130-145/month) - growth came from more orders, not bigger baskets.
- Revenue: ~R$13.2M item revenue (delivered orders), ~R$15.4M including freight.
- Top category: health_beauty, then watches_gifts, bed_bath_table.
- Payments: credit_card dominates (~74%), boleto (~19%).
- Delivery: ~12 days average; ~12 days ahead of estimate on average; only ~6.8% arrive late.
- Delivery vs satisfaction - strongest relationship in the data: orders delivered late
  average a 2.27/5 review score vs 4.29/5 for on-time/early - a clean 2-star swing.
- Reviews: average 4.09/5, heavily skewed positive. Lowest-rated categories (min. 50
  reviews): office_furniture, fashion_male_clothing, fixed_telephony.
- Geography: Sao Paulo (SP) dominates the customer base (~42% of customers).
- Repeat purchases: only ~3.1% of customers (via customer_unique_id, since Olist
  assigns a new customer_id per order) ever place a second order - a key input to the
  Phase 3 churn definition.
- Sellers: deconcentrated marketplace - top 10 sellers (of 3,095) are only ~13% of revenue.
- Freight: median freight is ~22% of item price - a meaningful logistics cost layer.
- Timing: orders peak Monday-Wednesday, lowest on weekends.

Full figures in results/phase1_summary.txt. Full narrative + all 13 charts in
notebooks/eda.ipynb and results/figures/.

## Phase 2 - PostgreSQL Analytics Layer (KPIs, Cohort, RFM) - COMPLETE

### Setup
- Database: `olist_analytics` (PostgreSQL 16). Schema in `sql/00_schema.sql` (7 normalized
  tables: customers, sellers, products, orders, order_items, payments, order_reviews).
- Load data: `python3 src/load_to_postgres.py` (reads raw CSVs, enforces referential
  integrity, loads via SQLAlchemy).
- Run all analysis: `python3 src/run_sql_analysis.py` (runs all 15 SQL scripts, saves
  results to `results/*.csv`, prints key figures).

### SQL scripts (sql/)
- `01`-`12`: KPIs (monthly revenue, AOV, MoM growth, repeat rate, category/seller/state
  ranking, payment mix, delivery trend, review trend, freight-by-category, status funnel)
- `13_cohort_analysis.sql`: acquisition-month cohorts, retention by month-offset
- `14_rfm_segmentation.sql` / `15_rfm_segment_summary.sql`: RFM scoring and segment rollup

### Key findings
- Repeat purchase rate: **3.12%** (2,997 of 96,096 customers)
- Cohort retention drops to **~5.2%** by month 1 and under 1% by month 2 - customers are
  overwhelmingly one-time buyers
- RFM: frequency scoring uses explicit thresholds, not NTILE - 94.3% of customers have
  frequency=1, so NTILE would score one-time buyers 1-5 arbitrarily. With the corrected
  scoring, only **~2,801 customers** (2.9%) land in the repeat-buyer segments (Loyal,
  At Risk, Champions) - consistent with the 3.12% repeat rate above. The rest of revenue
  comes from one-time buyers, reinforcing that **retention**, not repeat-customer upsell,
  is the highest-leverage lever here
- Delivery speed improved late in the dataset (11.5 -> 7.7 avg days, Apr-Aug 2018) but
  late-delivery % didn't improve in lockstep
- Peak revenue month: Nov 2017 (R$987,765, Black Friday effect)

Full figures in `results/phase2_summary.txt`. All 15 result CSVs in `results/`.

## Phase 3 - Churn Feature Engineering + Modeling - COMPLETE

### Pipeline
1. `python3 src/churn_features.py` - builds churn labels + 21 leakage-safe features,
   saves `data/processed/churn_features.csv`
2. `python3 src/train_churn_models.py` - trains Logistic Regression + Random Forest
   (time-based split, class-balanced), saves model + metrics + plots

### Churn definition
Customer "churned" if no 2nd order within **90 days** of their first order. Window
chosen empirically (balances capturing 68.3% of true repeat-purchase timing against
keeping 81.7% of customers non-censored/usable - see `results/phase3_summary.txt`
for the full trade-off table across 60/90/120/180-day candidates).

### Class balance
77,549 eligible customers: **97.65% churned, 2.35% retained** - a severe imbalance,
consistent with the ~3.1% overall repeat-purchase rate from Phase 1/2.

### Leakage prevention
All 21 features are built strictly from each customer's **first order only** - nothing
from any later order. Time-based train/test split (not random) - train on the earliest
80% of customers by acquisition date, test on the most recent 20%.

### Results (held-out test set)
| Model | Accuracy | ROC-AUC | F1 (retained) | F1 (churned) |
|---|---|---|---|---|
| Baseline (random) | 0.960 | 0.499 | 0.019 | 0.979 |
| Logistic Regression | 0.609 | 0.546 | 0.038 | 0.754 |
| **Random Forest (best)** | 0.831 | 0.551 | **0.046** | 0.907 |

**Honest takeaway:** both real models beat the random baseline (Random Forest ~2x the
baseline's retained-class F1), but ROC-AUC ~0.55 is weak in absolute terms. This is an
expected finding, not a modeling shortfall - predicting a first-time shopper's return
from first-order characteristics alone is inherently hard, and is consistent with the
~3% overall repeat rate already found. The model is best used for **ranking** customers
by relative return-likelihood (e.g. prioritizing a win-back campaign budget), not for
confidently predicting individual behavior.

Top predictive features: order value, freight %, payment installments, and delivery
speed - transaction economics matter more than review score here.

Full write-up in `results/phase3_summary.txt`. Model saved to
`models/best_churn_model_random_forest.joblib`.

## Phase 4 - Dashboard
Not started.
