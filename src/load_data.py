"""
Phase 1 - Data loading script for Olist E-Commerce Analytics project.
Loads all raw CSVs, prints row counts and schema for each.
"""
import pandas as pd

RAW = "data/raw/"

FILES = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset_2.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
    "geolocation": "olist_geolocation_dataset.csv",
}

def load_all():
    dfs = {}
    for name, fname in FILES.items():
        df = pd.read_csv(RAW + fname)
        dfs[name] = df
        print(f"\n=== {name} ({fname}) ===")
        print(f"Rows: {len(df):,}  Columns: {df.shape[1]}")
        print(df.dtypes)
    return dfs

if __name__ == "__main__":
    load_all()
