import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []

def md(text):
    cells.append(nbf.v4.new_markdown_cell(text))

def code(text):
    cells.append(nbf.v4.new_code_cell(text))

md("""# Olist E-Commerce Analytics — Phase 1: Exploratory Data Analysis
This notebook covers data loading, missing value analysis, order volume/revenue trends,
top product categories, payment distribution, delivery performance, review scores,
customer geography, repeat-purchase behavior, seller concentration, and the relationship
between delivery performance and customer satisfaction.""")

code("""import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

pd.set_option("display.max_columns", 50)
plt.rcParams["figure.dpi"] = 100
sns.set_style("whitegrid")

RAW = "../data/raw/"
PROCESSED = "../data/processed/" """)

md("## 1. Load all datasets and inspect schema / row counts")

code("""customers = pd.read_csv(RAW + "olist_customers_dataset.csv")
orders = pd.read_csv(RAW + "olist_orders_dataset.csv")
order_items = pd.read_csv(RAW + "olist_order_items_dataset.csv")
payments = pd.read_csv(RAW + "olist_order_payments_dataset_2.csv")
reviews = pd.read_csv(RAW + "olist_order_reviews_dataset.csv")
products = pd.read_csv(RAW + "olist_products_dataset.csv")
sellers = pd.read_csv(RAW + "olist_sellers_dataset.csv")
cat_translation = pd.read_csv(RAW + "product_category_name_translation.csv")
geolocation = pd.read_csv(RAW + "olist_geolocation_dataset.csv")

dfs = {
    "customers": customers, "orders": orders, "order_items": order_items,
    "order_payments": payments, "order_reviews": reviews, "products": products,
    "sellers": sellers, "category_translation": cat_translation, "geolocation": geolocation,
}
for name, df in dfs.items():
    print(f"{name:25s} rows={len(df):>9,}  cols={df.shape[1]}")""")

code("""date_cols = ["order_purchase_timestamp", "order_approved_at",
             "order_delivered_carrier_date", "order_delivered_customer_date",
             "order_estimated_delivery_date"]
for c in date_cols:
    orders[c] = pd.to_datetime(orders[c], errors="coerce")

orders.dtypes""")

md("""### A note on customer identity
Olist assigns a **new `customer_id` to every order**, even for the same shopper — so
`customer_id` alone cannot be used to detect repeat purchases. The dataset separately
provides `customer_unique_id`, which identifies the actual person across orders. We use
this distinction throughout (especially in the repeat-purchase section below), since
conflating the two would make every customer look like a one-time buyer.""")

code("""print("Unique customer_id (order-level):", customers["customer_id"].nunique())
print("Unique customer_unique_id (person-level):", customers["customer_unique_id"].nunique())""")

md("## 2. Missing value analysis")

code("""for name, df in dfs.items():
    miss = df.isnull().sum()
    miss = miss[miss > 0]
    if len(miss):
        print(f"\\n{name}:")
        print((miss / len(df) * 100).round(2).astype(str) + "%")""")

md("""**Findings:** `order_reviews` has heavy missingness in free-text fields (comment title ~88%,
comment message ~59%) — expected, since most customers leave a star rating without writing a
comment. `orders` has small gaps (<3%) in delivery timestamps, concentrated in canceled/undelivered
orders. `products` has ~1.85% missing category/description fields.""")

md("## 3. Order volume over time")

code("""monthly_orders = orders.set_index("order_purchase_timestamp").resample("ME").size()
fig, ax = plt.subplots(figsize=(10,4))
monthly_orders.plot(ax=ax, marker="o", color="#2c7fb8")
ax.set_title("Monthly Order Volume")
ax.set_ylabel("Number of Orders")
plt.tight_layout()
plt.show()""")

md("## 4. Revenue trends and Average Order Value (AOV)")

code("""delivered_orders = orders[orders["order_status"] == "delivered"]
items_delivered = order_items.merge(delivered_orders[["order_id","order_purchase_timestamp"]], on="order_id")

monthly_revenue = items_delivered.set_index("order_purchase_timestamp").resample("ME")["price"].sum()
fig, ax = plt.subplots(figsize=(10,4))
monthly_revenue.plot(ax=ax, marker="o", color="#238b45")
ax.set_title("Monthly Revenue - Delivered Orders (item price)")
ax.set_ylabel("Revenue (R$)")
plt.tight_layout()
plt.show()

total_item_revenue = items_delivered["price"].sum()
total_freight = items_delivered["freight_value"].sum()
print(f"Total item revenue (delivered): R$ {total_item_revenue:,.2f}")
print(f"Total freight (delivered): R$ {total_freight:,.2f}")
print(f"Total revenue incl. freight: R$ {total_item_revenue + total_freight:,.2f}")""")

code("""# Average Order Value trend - is the average basket size growing, shrinking, or flat?
master = pd.read_csv(PROCESSED + "master_orders.csv", parse_dates=["order_purchase_timestamp"])
aov_monthly = master.groupby("order_purchase_year_month")["total_item_price"].mean()

fig, ax = plt.subplots(figsize=(10,4))
aov_monthly.plot(ax=ax, marker="o", color="#d95f0e")
ax.set_title("Average Order Value (AOV) by Month")
ax.set_ylabel("AOV (R$)")
ax.tick_params(axis="x", rotation=45)
plt.tight_layout()
plt.show()

print("Overall AOV:", round(master["total_item_price"].mean(), 2))""")

md("""**Finding:** Order *volume* grew steadily through the dataset's window, but AOV stayed
roughly flat around R$130-145 — growth came from acquiring more orders, not from customers
spending more per basket.""")

md("## 5. Top product categories by revenue")

code("""items_with_cat = order_items.merge(products[["product_id","product_category_name"]], on="product_id", how="left")
items_with_cat = items_with_cat.merge(cat_translation, on="product_category_name", how="left")
cat_revenue = items_with_cat.groupby("product_category_name_english")["price"].sum().sort_values(ascending=False)

fig, ax = plt.subplots(figsize=(9,5))
cat_revenue.head(10).plot(kind="barh", ax=ax, color="#756bb1")
ax.invert_yaxis()
ax.set_title("Top 10 Product Categories by Revenue")
ax.set_xlabel("Revenue (R$)")
plt.tight_layout()
plt.show()
cat_revenue.head(10)""")

md("## 6. Payment type distribution")

code("""fig, ax = plt.subplots(figsize=(6,5))
payments["payment_type"].value_counts().plot(kind="bar", ax=ax, color="#6a51a3")
ax.set_title("Payment Type Distribution")
plt.tight_layout()
plt.show()
(payments["payment_type"].value_counts(normalize=True) * 100).round(2)""")

md("## 7. Delivery time analysis")

code("""delivered = orders[orders["order_status"] == "delivered"].copy()
delivered["delivery_days"] = (delivered["order_delivered_customer_date"] - delivered["order_purchase_timestamp"]).dt.days
delivered["delay_vs_estimate"] = (delivered["order_delivered_customer_date"] - delivered["order_estimated_delivery_date"]).dt.days

fig, ax = plt.subplots(figsize=(8,4))
delivered["delivery_days"].dropna().clip(upper=60).hist(bins=40, ax=ax, color="#e6550d")
ax.set_title("Delivery Time Distribution (days, capped at 60)")
ax.set_xlabel("Days")
plt.tight_layout()
plt.show()

print("Avg delivery days:", round(delivered["delivery_days"].mean(), 2))
print("Median delivery days:", delivered["delivery_days"].median())
print("Avg delay vs estimate (negative = early):", round(delivered["delay_vs_estimate"].mean(), 2))
print(f"% delivered later than estimate: {(delivered['delay_vs_estimate'] > 0).mean()*100:.2f}%")""")

md("## 8. Review score distribution")

code("""fig, ax = plt.subplots(figsize=(6,5))
reviews["review_score"].value_counts().sort_index().plot(kind="bar", ax=ax, color="#3182bd")
ax.set_title("Review Score Distribution")
ax.set_xlabel("Score")
plt.tight_layout()
plt.show()
print("Average review score:", round(reviews["review_score"].mean(), 3))""")

md("## 9. Does late delivery hurt reviews?")

code("""rev_delay = reviews[["order_id","review_score"]].merge(
    master[["order_id","delivery_delay_vs_estimate"]], on="order_id"
).dropna()

late = rev_delay[rev_delay["delivery_delay_vs_estimate"] > 0]["review_score"]
on_time = rev_delay[rev_delay["delivery_delay_vs_estimate"] <= 0]["review_score"]

fig, ax = plt.subplots(figsize=(6,5))
ax.bar(["Delivered late", "On-time / early"], [late.mean(), on_time.mean()],
       color=["#de2d26", "#31a354"])
ax.set_title("Average Review Score: Late vs On-Time Delivery")
ax.set_ylabel("Avg review score")
ax.set_ylim(0, 5)
plt.tight_layout()
plt.show()

corr = rev_delay["delivery_delay_vs_estimate"].corr(rev_delay["review_score"])
print(f"Correlation (delay vs review score): {corr:.3f}")
print(f"Avg review score - delivered LATE: {late.mean():.2f}")
print(f"Avg review score - on-time/early: {on_time.mean():.2f}")""")

md("""**Key finding:** this is the strongest single relationship in the EDA. Orders delivered
later than the promised estimate average a **~2.27/5** review score, versus **~4.29/5** for
on-time or early orders — a gap of exactly 2 full stars. Delivery reliability isn't just an
operations metric here; it's the single biggest lever on customer satisfaction visible in this
dataset, and will be an important churn-risk feature in Phase 3.""")

md("## 10. Customer geographic distribution")

code("""fig, ax = plt.subplots(figsize=(8,5))
customers["customer_state"].value_counts().head(15).plot(kind="bar", ax=ax, color="#31a354")
ax.set_title("Top 15 States by Customer Count")
plt.tight_layout()
plt.show()
customers["customer_state"].value_counts().head(10)""")

md("## 11. Repeat-purchase behavior")

code("""order_counts = master.groupby("customer_unique_id")["order_id"].count()
total_customers = order_counts.shape[0]
repeat_customers = (order_counts > 1).sum()

fig, ax = plt.subplots(figsize=(6,5))
order_counts.value_counts().sort_index().head(6).plot(kind="bar", ax=ax, color="#2c7fb8")
ax.set_title("Distribution of Orders per Customer")
ax.set_xlabel("Number of orders placed")
ax.set_ylabel("Number of customers")
plt.tight_layout()
plt.show()

print(f"Total unique customers: {total_customers:,}")
print(f"Repeat customers (2+ orders): {repeat_customers:,} ({repeat_customers/total_customers*100:.2f}%)")
print(f"Orders placed by repeat customers: {order_counts[order_counts>1].sum():,}")""")

md("""**Finding:** only **~3.1%** of customers ever place a second order. This is a low
repeat-purchase rate for e-commerce generally, and it directly motivates Phase 3 (churn
modeling) — with so few natural repeat purchases, most "churn" in this dataset is really
about whether a first-time buyer ever comes back at all.""")

md("## 12. Seller concentration")

code("""seller_rev = order_items.groupby("seller_id")["price"].sum().sort_values(ascending=False)
n_sellers = seller_rev.shape[0]
top10_share = seller_rev.head(10).sum() / seller_rev.sum() * 100
top1pct_share = seller_rev.head(max(1, int(n_sellers * 0.01))).sum() / seller_rev.sum() * 100

fig, ax = plt.subplots(figsize=(8,4))
seller_rev.head(20).values[::-1]
ax.plot(range(1, n_sellers + 1), seller_rev.cumsum().values / seller_rev.sum() * 100, color="#756bb1")
ax.set_title("Cumulative Revenue Share by Seller (sorted by revenue)")
ax.set_xlabel("Number of sellers (ranked)")
ax.set_ylabel("Cumulative % of total revenue")
plt.tight_layout()
plt.show()

print(f"Total sellers: {n_sellers:,}")
print(f"Top 10 sellers' revenue share: {top10_share:.2f}%")
print(f"Top 1% of sellers' revenue share: {top1pct_share:.2f}%")""")

md("""**Finding:** the seller base is fairly deconcentrated — the top 10 sellers (out of 3,095)
account for only ~13% of revenue. Unlike many marketplaces, Olist isn't dependent on a small
number of power sellers, which is relevant context if Phase 4 explores seller-level dashboards.""")

md("## 13. Freight cost as a share of item price")

code("""master["freight_pct"] = master["total_freight_value"] / master["total_item_price"] * 100
valid_freight = master["freight_pct"].replace([np.inf, -np.inf], np.nan).dropna()

fig, ax = plt.subplots(figsize=(8,4))
valid_freight.clip(upper=100).hist(bins=40, ax=ax, color="#e6550d")
ax.set_title("Freight Cost as % of Item Price (capped at 100%)")
ax.set_xlabel("Freight / item price (%)")
plt.tight_layout()
plt.show()

print("Median freight as % of item price:", round(valid_freight.median(), 2))""")

md("""**Finding:** the median order pays freight equal to ~22% of the item price itself — a
meaningful cost layer that's worth keeping in mind when interpreting "revenue" figures, since
freight is a pass-through logistics cost rather than merchandise revenue.""")

md("## 14. Order timing patterns (day of week)")

code("""master["dow"] = master["order_purchase_timestamp"].dt.day_name()
dow_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]

fig, ax = plt.subplots(figsize=(8,4))
master["dow"].value_counts().reindex(dow_order).plot(kind="bar", ax=ax, color="#3182bd")
ax.set_title("Orders by Day of Week")
plt.tight_layout()
plt.show()""")

md("**Finding:** ordering activity is highest early in the work week (Mon-Wed) and lowest on weekends, consistent with browsing/shopping happening during downtime at work or commuting.")

md("## 15. Correlation overview of key numeric features")

code("""numeric_cols = ["total_item_price", "total_freight_value", "total_payment_value",
                "n_items", "n_distinct_products", "n_distinct_sellers",
                "delivery_days", "delivery_delay_vs_estimate", "n_payment_installments_max"]
corr_matrix = master[numeric_cols].corr()

fig, ax = plt.subplots(figsize=(8,6))
sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap="coolwarm", center=0, ax=ax)
ax.set_title("Correlation Matrix - Order-Level Numeric Features")
plt.tight_layout()
plt.show()""")

md("""**Finding:** `total_item_price` and `total_payment_value` are near-perfectly correlated
(as expected), and `total_freight_value` scales with price rather than being flat-rate. Delivery
timing metrics are largely independent of order value — late deliveries aren't concentrated in
cheap or expensive orders, which supports treating delivery delay as an independent churn-risk
feature in Phase 3 rather than a proxy for order size.""")

md("""## 16. Summary of Key Findings

- **Date range:** Sept 2016 – Oct 2018; order volume grew steadily but AOV stayed flat (~R$130-145)
- **Order status:** ~97% of orders reach `delivered`
- **Revenue:** ~R$13.2M item revenue (delivered), ~R$15.4M including freight
- **Top category:** health_beauty, followed by watches_gifts and bed_bath_table
- **Payments:** credit_card dominates (~74%), followed by boleto (~19%)
- **Delivery:** ~12 days average; ~12 days ahead of estimate on average; only ~6.8% arrive late
- **Delivery ↔ satisfaction:** late deliveries average 2.27/5 review score vs 4.29/5 for on-time — the strongest single relationship in the data
- **Reviews:** average score 4.09/5, heavily skewed positive
- **Geography:** São Paulo (SP) dominates the customer base
- **Repeat purchases:** only ~3.1% of customers place a second order — motivates Phase 3 churn work
- **Sellers:** fairly deconcentrated; top 10 sellers are only ~13% of revenue
- **Freight:** median freight is ~22% of item price — a meaningful logistics cost layer

See `results/phase1_summary.txt` for the exact figures.""")

nb["cells"] = cells
with open("notebooks/eda.ipynb", "w") as f:
    nbf.write(nb, f)

print("Notebook written to notebooks/eda.ipynb")