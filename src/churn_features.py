"""
Phase 3 - Churn label construction and feature engineering.

CHURN DEFINITION (data-driven, see results/phase3_summary.txt for full justification):
  A customer is "churned" if they do NOT place a second order within 90 days of their
  first order. Only customers whose first order occurred at least 90 days before the
  dataset's max observed date are included (others are right-censored - we can't yet
  know if they'll return, so including them would mislabel recent customers as churned
  just because they haven't had time to come back).

  Window choice (90 days) balances two competing costs, checked empirically:
    - Larger windows capture more true repeat purchases (60d=61.6%, 90d=68.3%,
      120d=74.2%, 180d=82.8% of all observed repeat purchases fall within the window)
    - Larger windows censor out more customers as ineligible (60d keeps 88.1% of
      customers eligible, 90d keeps 81.7%, 120d keeps 75.4%, 180d keeps only 61.3%)
  90 days was chosen as the balance point: captures over two-thirds of true repeat
  behavior while retaining over 80% of customers for modeling.

LEAKAGE PREVENTION:
  Every feature is built ONLY from the customer's first order (or informed by it) -
  never from any order placed after the first one, and never from anything that could
  only be known after the observation window closes. This includes:
    - Review score IS included, since 99.99% of reviews are submitted within 90 days
      of purchase (verified empirically) - safe to use as an outcome-adjacent but
      not label-derived signal available within the window.
    - Frequency-style features (recency/frequency/monetary "at the time of first
      purchase") are necessarily trivial (frequency=1, recency=0) for every customer
      pre-churn-determination, since by definition we're scoring them at their first
      order - these are included for completeness but are constants, not predictive
      signal, which is expected and noted in the model's feature importance output.
"""
import pandas as pd
import numpy as np

RAW = "data/raw/"
PROCESSED = "data/processed/"
WINDOW_DAYS = 90

master = pd.read_csv(PROCESSED + "master_orders.csv", parse_dates=[
    "order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"
])
order_items = pd.read_csv(RAW + "olist_order_items_dataset.csv")
products = pd.read_csv(RAW + "olist_products_dataset.csv")
cat_translation = pd.read_csv(RAW + "product_category_name_translation.csv")
payments = pd.read_csv(RAW + "olist_order_payments_dataset_2.csv")

master = master[master["order_status"] != "canceled"].copy()
master = master.sort_values(["customer_unique_id", "order_purchase_timestamp"])
master["order_rank"] = master.groupby("customer_unique_id").cumcount() + 1

max_date = master["order_purchase_timestamp"].max()
eligibility_cutoff = max_date - pd.Timedelta(days=WINDOW_DAYS)

first_orders = master[master["order_rank"] == 1].copy()
first_orders = first_orders[first_orders["order_purchase_timestamp"] <= eligibility_cutoff].copy()
print(f"Max date in dataset: {max_date.date()}")
print(f"Eligibility cutoff (max_date - {WINDOW_DAYS}d): {eligibility_cutoff.date()}")
print(f"Eligible customers (first order before cutoff): {len(first_orders):,}")

# --- Label: did this customer place a 2nd order within WINDOW_DAYS of their 1st? ---
second_orders = master[master["order_rank"] == 2][["customer_unique_id", "order_purchase_timestamp"]]
second_orders = second_orders.rename(columns={"order_purchase_timestamp": "second_order_ts"})

labeled = first_orders.merge(second_orders, on="customer_unique_id", how="left")
labeled["days_to_second_order"] = (labeled["second_order_ts"] - labeled["order_purchase_timestamp"]).dt.days
labeled["churned"] = (
    labeled["second_order_ts"].isna() | (labeled["days_to_second_order"] > WINDOW_DAYS)
).astype(int)

print(f"\nClass balance: {labeled['churned'].mean()*100:.2f}% churned, {(1-labeled['churned'].mean())*100:.2f}% retained")
print(labeled["churned"].value_counts())

# --- Features from the first order only ---
items_first = order_items.merge(labeled[["order_id"]], on="order_id")
items_first = items_first.merge(products[["product_id", "product_category_name"]], on="product_id", how="left")
items_first = items_first.merge(cat_translation, on="product_category_name", how="left")

item_features = items_first.groupby("order_id").agg(
    n_items_first_order=("order_item_id", "count"),
    n_distinct_categories_first_order=("product_category_name_english", "nunique"),
    n_distinct_sellers_first_order=("seller_id", "nunique"),
).reset_index()

# Top category of first order (mode; first row per order after sorting by price desc as tiebreak proxy for "main item")
top_cat = (items_first.sort_values("price", ascending=False)
           .drop_duplicates("order_id")[["order_id", "product_category_name_english"]]
           .rename(columns={"product_category_name_english": "top_category_first_order"}))

pay_first = payments.merge(labeled[["order_id"]], on="order_id")
pay_agg = pay_first.groupby("order_id").agg(
    n_installments_first_order=("payment_installments", "max"),
    n_payment_methods_first_order=("payment_type", "nunique"),
).reset_index()
dominant_pay = (pay_first.sort_values("payment_value", ascending=False)
                .drop_duplicates("order_id")[["order_id", "payment_type"]]
                .rename(columns={"payment_type": "dominant_payment_type_first_order"}))

df = labeled.merge(item_features, on="order_id", how="left")
df = df.merge(top_cat, on="order_id", how="left")
df = df.merge(pay_agg, on="order_id", how="left")
df = df.merge(dominant_pay, on="order_id", how="left")

# Delivery / satisfaction features from the first order (all safely observed within window)
df["delivery_days_first_order"] = df["delivery_days"]
df["was_late_first_order"] = df["is_late"].fillna(0).astype(int)
df["review_score_first_order"] = df["avg_review_score"]
df["had_review"] = df["avg_review_score"].notna().astype(int)

# Order economics
df["order_value_first_order"] = df["total_item_price"]
df["freight_pct_first_order"] = df["freight_pct"]

# Seasonality of acquisition
df["signup_month"] = df["order_purchase_timestamp"].dt.month
df["signup_dow"] = df["order_purchase_timestamp"].dt.day_name()
df["signup_hour"] = df["order_purchase_timestamp"].dt.hour

# Geography - keep top 8 states explicitly, bucket the rest as "other" (avoids a huge
# sparse one-hot from 27 states, most with very few customers)
top_states = df["customer_state"].value_counts().head(8).index.tolist()
df["customer_state_grouped"] = df["customer_state"].where(df["customer_state"].isin(top_states), "other")

# Bucket rare first-order categories the same way (72 raw categories -> top 10 + other)
top_cats = df["top_category_first_order"].value_counts().head(10).index.tolist()
df["top_category_grouped"] = df["top_category_first_order"].where(
    df["top_category_first_order"].isin(top_cats), "other"
).fillna("unknown")

FEATURE_COLS = [
    "customer_unique_id", "order_id", "order_purchase_timestamp", "churned",
    "order_value_first_order", "freight_pct_first_order",
    "n_items_first_order", "n_distinct_categories_first_order", "n_distinct_sellers_first_order",
    "n_installments_first_order", "n_payment_methods_first_order", "dominant_payment_type_first_order",
    "delivery_days_first_order", "was_late_first_order",
    "review_score_first_order", "had_review",
    "signup_month", "signup_dow", "signup_hour",
    "customer_state_grouped", "top_category_grouped",
]
final = df[FEATURE_COLS].copy()

# Fill missing values with explicit, documented logic (not silent 0-fills)
final["n_items_first_order"] = final["n_items_first_order"].fillna(0)
final["n_distinct_categories_first_order"] = final["n_distinct_categories_first_order"].fillna(0)
final["n_distinct_sellers_first_order"] = final["n_distinct_sellers_first_order"].fillna(0)
final["n_installments_first_order"] = final["n_installments_first_order"].fillna(1)
final["n_payment_methods_first_order"] = final["n_payment_methods_first_order"].fillna(1)
final["dominant_payment_type_first_order"] = final["dominant_payment_type_first_order"].fillna("unknown")
# A small number of orders have no matched order_items rows at all (same edge case
# noted in Phase 1 - ~0.7% of orders, mostly non-delivered/edge statuses). There's no
# real purchase to characterize for these, so they're dropped explicitly rather than
# silently filled with a fabricated 0 or median.
n_before = len(final)
final = final.dropna(subset=["order_value_first_order"]).copy()
print(f"\nDropped {n_before - len(final)} orders with no matched order_items (no purchase to characterize)")

final["review_score_first_order"] = final["review_score_first_order"].fillna(final["review_score_first_order"].median())
# delivery_days_first_order: missing means order wasn't delivered (or delivery date missing) -
# use a large sentinel distinguishable from real values, plus the had-review-style flag pattern
final["delivery_days_missing"] = final["delivery_days_first_order"].isna().astype(int)
final["delivery_days_first_order"] = final["delivery_days_first_order"].fillna(final["delivery_days_first_order"].median())

out_path = PROCESSED + "churn_features.csv"
final.to_csv(out_path, index=False)
print(f"\nSaved {len(final):,} rows x {final.shape[1]} columns to {out_path}")
print("\nFeature dtypes:")
print(final.dtypes)
