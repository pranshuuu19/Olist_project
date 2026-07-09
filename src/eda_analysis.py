"""
Phase 1 - Full EDA computations for Olist project (script version, mirrors notebooks/eda.ipynb).
Run after build_master.py. Prints every finding referenced in results/phase1_summary.txt.
"""
import pandas as pd
import numpy as np

RAW = "data/raw/"
PROCESSED = "data/processed/"

customers = pd.read_csv(RAW + "olist_customers_dataset.csv")
orders = pd.read_csv(RAW + "olist_orders_dataset.csv")
order_items = pd.read_csv(RAW + "olist_order_items_dataset.csv")
payments = pd.read_csv(RAW + "olist_order_payments_dataset_2.csv")
reviews = pd.read_csv(RAW + "olist_order_reviews_dataset.csv")
products = pd.read_csv(RAW + "olist_products_dataset.csv")
sellers = pd.read_csv(RAW + "olist_sellers_dataset.csv")
cat_translation = pd.read_csv(RAW + "product_category_name_translation.csv")

date_cols = ["order_purchase_timestamp", "order_approved_at",
             "order_delivered_carrier_date", "order_delivered_customer_date",
             "order_estimated_delivery_date"]
for c in date_cols:
    orders[c] = pd.to_datetime(orders[c], errors="coerce")

try:
    master = pd.read_csv(PROCESSED + "master_orders.csv", parse_dates=["order_purchase_timestamp"])
except FileNotFoundError:
    raise SystemExit("data/processed/master_orders.csv not found - run src/build_master.py first.")

print("=== MISSING VALUES ===")
for name, df in [("orders", orders), ("order_items", order_items),
                  ("payments", payments), ("reviews", reviews),
                  ("products", products), ("customers", customers)]:
    miss = df.isnull().sum()
    miss = miss[miss > 0]
    if len(miss):
        print(f"\n{name}:")
        print((miss / len(df) * 100).round(2).astype(str) + "%")

print("\n=== DATE RANGE ===")
print("Min purchase date:", orders["order_purchase_timestamp"].min())
print("Max purchase date:", orders["order_purchase_timestamp"].max())

print("\n=== ORDER STATUS DISTRIBUTION ===")
print(orders["order_status"].value_counts())

print("\n=== REVENUE (delivered orders only, item price + freight) ===")
delivered_orders = orders[orders["order_status"] == "delivered"]
items_delivered = order_items.merge(delivered_orders[["order_id"]], on="order_id")
total_item_revenue = items_delivered["price"].sum()
total_freight = items_delivered["freight_value"].sum()
print(f"Total item revenue (delivered): R$ {total_item_revenue:,.2f}")
print(f"Total freight (delivered): R$ {total_freight:,.2f}")
print(f"Total revenue incl freight: R$ {total_item_revenue + total_freight:,.2f}")

print("\n=== AVERAGE ORDER VALUE (AOV) ===")
print("Overall AOV:", round(master["total_item_price"].mean(), 2))
print(master.groupby("order_purchase_year_month")["total_item_price"].mean().tail(6))

print("\n=== TOP PRODUCT CATEGORIES BY REVENUE ===")
items_with_cat = order_items.merge(products[["product_id", "product_category_name"]], on="product_id", how="left")
items_with_cat = items_with_cat.merge(cat_translation, on="product_category_name", how="left")
cat_revenue = items_with_cat.groupby("product_category_name_english")["price"].sum().sort_values(ascending=False)
print(cat_revenue.head(10))

print("\n=== PAYMENT TYPE DISTRIBUTION ===")
print(payments["payment_type"].value_counts())
print((payments["payment_type"].value_counts(normalize=True) * 100).round(2))

print("\n=== DELIVERY TIME ANALYSIS (days, delivered orders) ===")
delivered = orders[orders["order_status"] == "delivered"].copy()
delivered["delivery_days"] = (delivered["order_delivered_customer_date"] - delivered["order_purchase_timestamp"]).dt.days
delivered["delivery_delay_vs_estimate"] = (delivered["order_delivered_customer_date"] - delivered["order_estimated_delivery_date"]).dt.days
print("Avg delivery days:", round(delivered["delivery_days"].mean(), 2))
print("Median delivery days:", delivered["delivery_days"].median())
print("Avg delay vs estimate (negative=early):", round(delivered["delivery_delay_vs_estimate"].mean(), 2))
late_pct = (delivered["delivery_delay_vs_estimate"] > 0).mean() * 100
print(f"% delivered late vs estimate: {late_pct:.2f}%")

print("\n=== REVIEW SCORE DISTRIBUTION ===")
print(reviews["review_score"].value_counts().sort_index())
print("Avg review score:", round(reviews["review_score"].mean(), 3))

print("\n=== DELIVERY PERFORMANCE VS REVIEW SCORE ===")
rev_delay = reviews[["order_id", "review_score"]].merge(
    master[["order_id", "delivery_delay_vs_estimate"]], on="order_id"
).dropna()
late_scores = rev_delay[rev_delay["delivery_delay_vs_estimate"] > 0]["review_score"]
ontime_scores = rev_delay[rev_delay["delivery_delay_vs_estimate"] <= 0]["review_score"]
corr = rev_delay["delivery_delay_vs_estimate"].corr(rev_delay["review_score"])
print(f"Correlation (delay vs review score): {corr:.3f}")
print(f"Avg review score - delivered LATE: {late_scores.mean():.2f}")
print(f"Avg review score - on-time/early: {ontime_scores.mean():.2f}")

print("\n=== CUSTOMER GEOGRAPHIC DISTRIBUTION (top 10 states) ===")
print(customers["customer_state"].value_counts().head(10))

print("\n=== REPEAT-PURCHASE BEHAVIOR (person-level via customer_unique_id) ===")
order_counts = master.groupby("customer_unique_id")["order_id"].count()
total_customers = order_counts.shape[0]
repeat_customers = (order_counts > 1).sum()
print(f"Total unique customers (people): {total_customers:,}")
print(f"Repeat customers (2+ orders): {repeat_customers:,} ({repeat_customers/total_customers*100:.2f}%)")
print(f"Orders placed by repeat customers: {order_counts[order_counts>1].sum():,}")

print("\n=== SELLER CONCENTRATION ===")
seller_rev = order_items.groupby("seller_id")["price"].sum().sort_values(ascending=False)
n_sellers = seller_rev.shape[0]
top10_share = seller_rev.head(10).sum() / seller_rev.sum() * 100
top1pct_share = seller_rev.head(max(1, int(n_sellers * 0.01))).sum() / seller_rev.sum() * 100
print(f"Total sellers: {n_sellers:,}")
print(f"Top 10 sellers' revenue share: {top10_share:.2f}%")
print(f"Top 1% of sellers' revenue share: {top1pct_share:.2f}%")

print("\n=== FREIGHT AS % OF ITEM PRICE ===")
valid_freight = master["freight_pct"].replace([np.inf, -np.inf], np.nan).dropna()
print("Median freight % of item price:", round(valid_freight.median(), 2))

print("\n=== ORDERS BY DAY OF WEEK ===")
print(master["order_purchase_dow"].value_counts())

print("\n=== LOWEST-RATED CATEGORIES (min 50 reviews) ===")
items_cat_rev = items_with_cat.merge(reviews[["order_id", "review_score"]], on="order_id", how="left")
cat_score = items_cat_rev.groupby("product_category_name_english")["review_score"].mean().sort_values()
counts = items_cat_rev.groupby("product_category_name_english")["review_score"].count()
valid = counts[counts >= 50].index
print(cat_score[cat_score.index.isin(valid)].head(5))

print("\n=== ROW COUNTS SUMMARY ===")
print("customers:", len(customers))
print("orders:", len(orders))
print("order_items:", len(order_items))
print("payments:", len(payments))
print("reviews:", len(reviews))
print("products:", len(products))
print("sellers:", len(sellers))