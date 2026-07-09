"""
Phase 2 - Load cleaned Olist CSVs into PostgreSQL (olist_analytics database).
Run after sql/00_schema.sql has been applied.

Connection settings are read from environment variables with sensible local defaults:
  PGHOST (default: localhost)
  PGPORT (default: 5432)
  PGDATABASE (default: olist_analytics)
  PGUSER (default: claude)
  PGPASSWORD (default: claude)
"""
import os
import pandas as pd
from sqlalchemy import create_engine

RAW = "data/raw/"

PGHOST = os.environ.get("PGHOST", "localhost")
PGPORT = os.environ.get("PGPORT", "5432")
PGDATABASE = os.environ.get("PGDATABASE", "olist_analytics")
PGUSER = os.environ.get("PGUSER", "claude")
PGPASSWORD = os.environ.get("PGPASSWORD", "claude")

engine = create_engine(f"postgresql+psycopg2://{PGUSER}:{PGPASSWORD}@{PGHOST}:{PGPORT}/{PGDATABASE}")

def load_table(df, table_name, dtype=None):
    df.to_sql(table_name, engine, if_exists="append", index=False, method="multi", chunksize=5000, dtype=dtype)
    print(f"Loaded {len(df):,} rows into {table_name}")

print("Reading CSVs...")
customers = pd.read_csv(RAW + "olist_customers_dataset.csv")
sellers = pd.read_csv(RAW + "olist_sellers_dataset.csv")
products = pd.read_csv(RAW + "olist_products_dataset.csv")
cat_translation = pd.read_csv(RAW + "product_category_name_translation.csv")
orders = pd.read_csv(RAW + "olist_orders_dataset.csv")
order_items = pd.read_csv(RAW + "olist_order_items_dataset.csv")
payments = pd.read_csv(RAW + "olist_order_payments_dataset_2.csv")
reviews = pd.read_csv(RAW + "olist_order_reviews_dataset.csv")

# Products enriched with English category name
products = products.merge(cat_translation, on="product_category_name", how="left")
products = products.rename(columns={
    "product_name_lenght": "product_name_length",
    "product_description_lenght": "product_description_length",
})[["product_id", "product_category_name", "product_category_name_english",
    "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]]

# Parse order date columns
date_cols = ["order_purchase_timestamp", "order_approved_at",
             "order_delivered_carrier_date", "order_delivered_customer_date",
             "order_estimated_delivery_date"]
for c in date_cols:
    orders[c] = pd.to_datetime(orders[c], errors="coerce")

reviews["review_creation_date"] = pd.to_datetime(reviews["review_creation_date"], errors="coerce")
reviews["review_answer_timestamp"] = pd.to_datetime(reviews["review_answer_timestamp"], errors="coerce")

# Referential integrity: keep only rows whose FK actually exists in the parent table
# (Olist's raw files have a handful of orphaned rows - e.g. order_items referencing
# products/sellers not present in their respective files)
valid_customer_ids = set(customers["customer_id"])
orders = orders[orders["customer_id"].isin(valid_customer_ids)]

valid_order_ids = set(orders["order_id"])
valid_product_ids = set(products["product_id"])
valid_seller_ids = set(sellers["seller_id"])

order_items = order_items[
    order_items["order_id"].isin(valid_order_ids) &
    order_items["product_id"].isin(valid_product_ids) &
    order_items["seller_id"].isin(valid_seller_ids)
]
payments = payments[payments["order_id"].isin(valid_order_ids)]
reviews = reviews[reviews["order_id"].isin(valid_order_ids)]

# Dedupe review_id (a very small number of duplicate review_id rows exist in the raw file)
reviews = reviews.drop_duplicates(subset=["review_id", "order_id"])

print("\nLoading tables (respecting FK order: customers/sellers/products -> orders -> order_items/payments/reviews)...")
load_table(customers, "customers")
load_table(sellers, "sellers")
load_table(products, "products")
load_table(orders, "orders")
load_table(order_items, "order_items")
load_table(payments, "payments")
load_table(reviews, "order_reviews")

print("\nDone. Row counts in Postgres:")
with engine.connect() as conn:
    for t in ["customers", "sellers", "products", "orders", "order_items", "payments", "order_reviews"]:
        n = conn.exec_driver_sql(f"SELECT COUNT(*) FROM {t}").scalar()
        print(f"  {t}: {n:,}")
