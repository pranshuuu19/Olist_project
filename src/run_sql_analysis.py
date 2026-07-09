"""
Phase 2 - Run all KPI / cohort / RFM SQL scripts against olist_analytics Postgres DB,
pull results into pandas, and save each to results/*.csv.
"""
import os
import pandas as pd
from sqlalchemy import create_engine

PGHOST = os.environ.get("PGHOST", "localhost")
PGPORT = os.environ.get("PGPORT", "5432")
PGDATABASE = os.environ.get("PGDATABASE", "olist_analytics")
PGUSER = os.environ.get("PGUSER", "claude")
PGPASSWORD = os.environ.get("PGPASSWORD", "claude")

engine = create_engine(f"postgresql+psycopg2://{PGUSER}:{PGPASSWORD}@{PGHOST}:{PGPORT}/{PGDATABASE}")

SQL_DIR = "sql/"
OUT_DIR = "results/"
os.makedirs(OUT_DIR, exist_ok=True)

KPI_SCRIPTS = [
    ("01_monthly_revenue_trend.sql", "kpi_01_monthly_revenue_trend.csv"),
    ("02_aov_trend.sql", "kpi_02_aov_trend.csv"),
    ("03_mom_growth.sql", "kpi_03_mom_growth.csv"),
    ("04_repeat_purchase_rate.sql", "kpi_04_repeat_purchase_rate.csv"),
    ("05_category_revenue_ranking.sql", "kpi_05_category_revenue_ranking.csv"),
    ("06_seller_revenue_ranking.sql", "kpi_06_seller_revenue_ranking.csv"),
    ("07_payment_type_distribution.sql", "kpi_07_payment_type_distribution.csv"),
    ("08_delivery_performance_trend.sql", "kpi_08_delivery_performance_trend.csv"),
    ("09_review_score_trend.sql", "kpi_09_review_score_trend.csv"),
    ("10_state_revenue_ranking.sql", "kpi_10_state_revenue_ranking.csv"),
    ("11_freight_pct_by_category.sql", "kpi_11_freight_pct_by_category.csv"),
    ("12_order_status_funnel.sql", "kpi_12_order_status_funnel.csv"),
]
COHORT_SCRIPT = ("13_cohort_analysis.sql", "cohort_analysis.csv")
RFM_SCRIPT = ("14_rfm_segmentation.sql", "rfm_segments.csv")
RFM_SUMMARY_SCRIPT = ("15_rfm_segment_summary.sql", "rfm_segment_summary.csv")

def run_and_save(sql_file, out_file, label):
    with open(SQL_DIR + sql_file) as f:
        query = f.read()
    # psycopg2's default paramstyle scans for '%' - escape literal % (e.g. in comments)
    query = query.replace("%", "%%")
    df = pd.read_sql(query, engine)
    df.to_csv(OUT_DIR + out_file, index=False)
    print(f"[{label}] {sql_file} -> {out_file}  ({len(df)} rows)")
    return df

print("=== Running KPI scripts ===")
kpi_results = {}
for sql_file, out_file in KPI_SCRIPTS:
    kpi_results[sql_file] = run_and_save(sql_file, out_file, "KPI")

print("\n=== Running cohort analysis ===")
cohort_df = run_and_save(*COHORT_SCRIPT, "COHORT")

print("\n=== Running RFM segmentation ===")
rfm_df = run_and_save(*RFM_SCRIPT, "RFM")
rfm_summary_df = run_and_save(*RFM_SUMMARY_SCRIPT, "RFM-SUMMARY")

print("\n\n=== KEY NUMBERS FOR PHASE 2 SUMMARY ===")

repeat = kpi_results["04_repeat_purchase_rate.sql"].iloc[0]
print(f"\nRepeat purchase rate: {repeat['repeat_purchase_rate_pct']}% "
      f"({repeat['repeat_customers']:,} of {repeat['total_customers']:,} customers)")

print("\nTop 5 categories by revenue:")
print(kpi_results["05_category_revenue_ranking.sql"].head(5)[["category", "revenue", "pct_of_total_revenue"]])

print("\nPayment type distribution:")
print(kpi_results["07_payment_type_distribution.sql"][["payment_type", "pct_of_payments", "pct_of_value"]])

print("\nMonth-1 retention across cohorts (avg):")
month1 = cohort_df[cohort_df["month_offset"] == 1]
print(f"  Average month-1 retention: {month1['retention_pct'].mean():.2f}%")

print("\nRFM segment summary (revenue share):")
print(rfm_summary_df[["segment", "n_customers", "pct_of_customers", "pct_of_total_revenue"]])

top_segment = rfm_summary_df.iloc[0]
print(f"\nTop segment by revenue: '{top_segment['segment']}' drives "
      f"{top_segment['pct_of_total_revenue']}% of total revenue "
      f"from {top_segment['pct_of_customers']}% of customers")
