"""
Phase 1 - Generate all standalone EDA chart PNGs (mirrors notebooks/eda.ipynb visuals).
Run after build_master.py. Saves to results/figures/.
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

plt.rcParams["figure.dpi"] = 100
sns.set_style("whitegrid")

master = pd.read_csv("data/processed/master_orders.csv", parse_dates=["order_purchase_timestamp"])
reviews = pd.read_csv("data/raw/olist_order_reviews_dataset.csv")
payments = pd.read_csv("data/raw/olist_order_payments_dataset_2.csv")
order_items = pd.read_csv("data/raw/olist_order_items_dataset.csv")
customers = pd.read_csv("data/raw/olist_customers_dataset.csv")

# 1. Order volume over time
monthly_orders = master.set_index("order_purchase_timestamp").resample("ME").size()
fig, ax = plt.subplots(figsize=(10,4))
monthly_orders.plot(ax=ax, marker="o", color="#2c7fb8")
ax.set_title("Monthly Order Volume")
ax.set_ylabel("Number of Orders")
plt.tight_layout()
plt.savefig("results/figures/order_volume_over_time.png")
plt.close()

# 2. Revenue trend
monthly_revenue = master.set_index("order_purchase_timestamp").resample("ME")["total_item_price"].sum()
fig, ax = plt.subplots(figsize=(10,4))
monthly_revenue.plot(ax=ax, marker="o", color="#238b45")
ax.set_title("Monthly Revenue (item price)")
ax.set_ylabel("Revenue (R$)")
plt.tight_layout()
plt.savefig("results/figures/revenue_trend.png")
plt.close()

# 3. AOV trend
aov_monthly = master.groupby("order_purchase_year_month")["total_item_price"].mean()
fig, ax = plt.subplots(figsize=(10,4))
aov_monthly.plot(ax=ax, marker="o", color="#d95f0e")
ax.set_title("Average Order Value (AOV) by Month")
ax.set_ylabel("AOV (R$)")
ax.tick_params(axis="x", rotation=45)
plt.tight_layout()
plt.savefig("results/figures/aov_trend.png")
plt.close()

# 4. Payment type distribution
fig, ax = plt.subplots(figsize=(6,5))
payments["payment_type"].value_counts().plot(kind="bar", ax=ax, color="#6a51a3")
ax.set_title("Payment Type Distribution")
plt.tight_layout()
plt.savefig("results/figures/payment_type_distribution.png")
plt.close()

# 5. Delivery time histogram
fig, ax = plt.subplots(figsize=(8,4))
master["delivery_days"].dropna().clip(upper=60).hist(bins=40, ax=ax, color="#e6550d")
ax.set_title("Delivery Time Distribution (days, capped at 60)")
ax.set_xlabel("Days")
plt.tight_layout()
plt.savefig("results/figures/delivery_time_distribution.png")
plt.close()

# 6. Review score distribution
fig, ax = plt.subplots(figsize=(6,5))
reviews["review_score"].value_counts().sort_index().plot(kind="bar", ax=ax, color="#3182bd")
ax.set_title("Review Score Distribution")
plt.tight_layout()
plt.savefig("results/figures/review_score_distribution.png")
plt.close()

# 7. Delivery delay vs review score
rev_delay = reviews[["order_id","review_score"]].merge(
    master[["order_id","delivery_delay_vs_estimate"]], on="order_id"
).dropna()
late = rev_delay[rev_delay["delivery_delay_vs_estimate"] > 0]["review_score"]
on_time = rev_delay[rev_delay["delivery_delay_vs_estimate"] <= 0]["review_score"]
fig, ax = plt.subplots(figsize=(6,5))
ax.bar(["Delivered late", "On-time / early"], [late.mean(), on_time.mean()], color=["#de2d26", "#31a354"])
ax.set_title("Average Review Score: Late vs On-Time Delivery")
ax.set_ylabel("Avg review score")
ax.set_ylim(0, 5)
plt.tight_layout()
plt.savefig("results/figures/delivery_vs_review_score.png")
plt.close()

# 8. Customer geographic distribution
fig, ax = plt.subplots(figsize=(8,5))
customers["customer_state"].value_counts().head(15).plot(kind="bar", ax=ax, color="#31a354")
ax.set_title("Top 15 States by Customer Count")
plt.tight_layout()
plt.savefig("results/figures/customer_geo_distribution.png")
plt.close()

# 9. Repeat-purchase distribution
order_counts = master.groupby("customer_unique_id")["order_id"].count()
fig, ax = plt.subplots(figsize=(6,5))
order_counts.value_counts().sort_index().head(6).plot(kind="bar", ax=ax, color="#2c7fb8")
ax.set_title("Distribution of Orders per Customer")
ax.set_xlabel("Number of orders placed")
ax.set_ylabel("Number of customers")
plt.tight_layout()
plt.savefig("results/figures/repeat_customer_distribution.png")
plt.close()

# 10. Seller concentration curve
seller_rev = order_items.groupby("seller_id")["price"].sum().sort_values(ascending=False)
n_sellers = seller_rev.shape[0]
fig, ax = plt.subplots(figsize=(8,4))
ax.plot(range(1, n_sellers + 1), seller_rev.cumsum().values / seller_rev.sum() * 100, color="#756bb1")
ax.set_title("Cumulative Revenue Share by Seller (sorted by revenue)")
ax.set_xlabel("Number of sellers (ranked)")
ax.set_ylabel("Cumulative % of total revenue")
plt.tight_layout()
plt.savefig("results/figures/seller_concentration_curve.png")
plt.close()

# 11. Freight % of price distribution
valid_freight = master["freight_pct"].replace([np.inf, -np.inf], np.nan).dropna()
fig, ax = plt.subplots(figsize=(8,4))
valid_freight.clip(upper=100).hist(bins=40, ax=ax, color="#e6550d")
ax.set_title("Freight Cost as % of Item Price (capped at 100%)")
ax.set_xlabel("Freight / item price (%)")
plt.tight_layout()
plt.savefig("results/figures/freight_pct_distribution.png")
plt.close()

# 12. Orders by day of week
dow_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
fig, ax = plt.subplots(figsize=(8,4))
master["order_purchase_dow"].value_counts().reindex(dow_order).plot(kind="bar", ax=ax, color="#3182bd")
ax.set_title("Orders by Day of Week")
plt.tight_layout()
plt.savefig("results/figures/orders_by_day_of_week.png")
plt.close()

# 13. Correlation heatmap
numeric_cols = ["total_item_price", "total_freight_value", "total_payment_value",
                "n_items", "n_distinct_products", "n_distinct_sellers",
                "delivery_days", "delivery_delay_vs_estimate", "n_payment_installments_max"]
corr_matrix = master[numeric_cols].corr()
fig, ax = plt.subplots(figsize=(8,6))
sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap="coolwarm", center=0, ax=ax)
ax.set_title("Correlation Matrix - Order-Level Numeric Features")
plt.tight_layout()
plt.savefig("results/figures/correlation_heatmap.png")
plt.close()

print("All 13 plots saved to results/figures/")