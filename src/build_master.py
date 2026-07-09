"""
Phase 1 - Build merged, cleaned master dataframe.
orders + order_items + customers + payments + reviews, deduplicated correctly,
enriched with derived features used throughout the EDA and needed by Phase 2/3.

Dedup logic:
- order_items: aggregated to order level (item count, distinct products/sellers, totals)
  rather than duplicating order/customer/payment rows once per item.
- payments: aggregated to order level (sum, installments, dominant payment type),
  since an order can have multiple payment rows (installments / split methods).
- reviews: aggregated to order level (mean score), since a small number of orders
  have more than one review record.

Derived features added (used across EDA, Phase 2 KPIs, and Phase 3 churn modeling):
- freight_pct                  freight as % of item price
- order_purchase_dow           day of week name of purchase
- order_purchase_hour          hour of day of purchase
- is_late                      1 if delivered later than the estimated date, else 0
- avg_review_score             mean review score for the order (NaN if no review)
- customer_order_seq           1st, 2nd, 3rd... order for that customer_unique_id (chronological)
- is_repeat_customer            1 if this customer_unique_id has more than one order total
- total_order_value            total_item_price + total_freight_value
"""
import pandas as pd

RAW = "data/raw/"
OUT = "data/processed/master_orders.csv"

orders = pd.read_csv(RAW + "olist_orders_dataset.csv")
order_items = pd.read_csv(RAW + "olist_order_items_dataset.csv")
customers = pd.read_csv(RAW + "olist_customers_dataset.csv")
payments = pd.read_csv(RAW + "olist_order_payments_dataset_2.csv")
reviews = pd.read_csv(RAW + "olist_order_reviews_dataset.csv")

date_cols = ["order_purchase_timestamp", "order_approved_at",
             "order_delivered_carrier_date", "order_delivered_customer_date",
             "order_estimated_delivery_date"]
for c in date_cols:
    orders[c] = pd.to_datetime(orders[c], errors="coerce")

# Aggregate order_items to order level
items_agg = order_items.groupby("order_id").agg(
    n_items=("order_item_id", "count"),
    n_distinct_products=("product_id", "nunique"),
    n_distinct_sellers=("seller_id", "nunique"),
    total_item_price=("price", "sum"),
    total_freight_value=("freight_value", "sum"),
).reset_index()

# Aggregate payments to order level; dominant type = highest summed payment_value for that order
payments_sorted = payments.sort_values("payment_value", ascending=False)
dominant_payment = payments_sorted.drop_duplicates("order_id", keep="first")[["order_id", "payment_type"]]
dominant_payment = dominant_payment.rename(columns={"payment_type": "dominant_payment_type"})

payments_agg = payments.groupby("order_id").agg(
    total_payment_value=("payment_value", "sum"),
    n_payment_installments_max=("payment_installments", "max"),
    n_payment_methods_used=("payment_type", "nunique"),
).reset_index()
payments_agg = payments_agg.merge(dominant_payment, on="order_id", how="left")

# Aggregate reviews to order level (mean score; a few orders have >1 review record)
reviews_agg = reviews.groupby("order_id").agg(avg_review_score=("review_score", "mean")).reset_index()

# Merge everything at order level
master = orders.merge(customers, on="customer_id", how="left")
master = master.merge(items_agg, on="order_id", how="left")
master = master.merge(payments_agg, on="order_id", how="left")
master = master.merge(reviews_agg, on="order_id", how="left")

# --- Derived features ---
master["delivery_days"] = (master["order_delivered_customer_date"] - master["order_purchase_timestamp"]).dt.days
master["delivery_delay_vs_estimate"] = (master["order_delivered_customer_date"] - master["order_estimated_delivery_date"]).dt.days
master["is_late"] = (master["delivery_delay_vs_estimate"] > 0).astype("Int64")
master["order_purchase_year_month"] = master["order_purchase_timestamp"].dt.to_period("M").astype(str)
master["order_purchase_dow"] = master["order_purchase_timestamp"].dt.day_name()
master["order_purchase_hour"] = master["order_purchase_timestamp"].dt.hour
master["freight_pct"] = (master["total_freight_value"] / master["total_item_price"] * 100).round(2)
master["total_order_value"] = master["total_item_price"] + master["total_freight_value"]

# customer_order_seq / is_repeat_customer (person-level, via customer_unique_id, not order-level customer_id)
master = master.sort_values("order_purchase_timestamp")
master["customer_order_seq"] = master.groupby("customer_unique_id").cumcount() + 1
order_counts = master.groupby("customer_unique_id")["order_id"].transform("count")
master["is_repeat_customer"] = (order_counts > 1).astype(int)
master = master.sort_values("order_id").reset_index(drop=True)

# Sanity checks
assert master["order_id"].is_unique, "order_id is not unique in master - dedup failed!"
print(f"Master shape: {master.shape}")
print(f"Unique order_id: {master['order_id'].nunique()}")
print(f"Unique customer_id: {master['customer_id'].nunique()}")
print(f"Unique customer_unique_id (people): {master['customer_unique_id'].nunique()}")
print(f"Orders with no items matched: {master['n_items'].isnull().sum()}")
print(f"Orders with no payment matched: {master['total_payment_value'].isnull().sum()}")
print(f"Orders with no review: {master['avg_review_score'].isnull().sum()}")
print(f"Repeat-customer orders: {master['is_repeat_customer'].sum()}")

master.to_csv(OUT, index=False)
print(f"\nSaved to {OUT}")