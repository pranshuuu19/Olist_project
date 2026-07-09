"""
Phase 3 - Train and evaluate churn prediction models (Logistic Regression, Random Forest).

Split strategy: TIME-BASED, not random. Customers are sorted by first-order date; the
earliest 80% train the model, the most recent 20% test it. This mimics real deployment
(predicting churn for new customers using patterns learned from past ones) and is a
stricter, more honest test than a random split, since it can't benefit from any subtle
period-specific pattern leaking between train and test.

Class imbalance: churn is ~97.7% of the eligible population (expected, given the ~3%
overall repeat-purchase rate found in Phase 1/2). Both models use class_weight='balanced'
so they don't just learn to always predict "churned". Accuracy is reported but de-emphasized
in favor of precision/recall/F1 on the minority (retained) class, plus ROC-AUC and PR-AUC,
which are far more informative under this level of imbalance.
"""
import pandas as pd
import numpy as np
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                              confusion_matrix, roc_auc_score, average_precision_score,
                              classification_report, roc_curve, ConfusionMatrixDisplay)

df = pd.read_csv("data/processed/churn_features.csv", parse_dates=["order_purchase_timestamp"])
df = df.sort_values("order_purchase_timestamp").reset_index(drop=True)

split_idx = int(len(df) * 0.8)
split_date = df.iloc[split_idx]["order_purchase_timestamp"]
train_df = df[df["order_purchase_timestamp"] < split_date].copy()
test_df = df[df["order_purchase_timestamp"] >= split_date].copy()

print(f"Time-based split at {split_date.date()}")
print(f"Train: {len(train_df):,} customers ({train_df['order_purchase_timestamp'].min().date()} to {train_df['order_purchase_timestamp'].max().date()})")
print(f"Test:  {len(test_df):,} customers ({test_df['order_purchase_timestamp'].min().date()} to {test_df['order_purchase_timestamp'].max().date()})")
print(f"Train churn rate: {train_df['churned'].mean()*100:.2f}% | Test churn rate: {test_df['churned'].mean()*100:.2f}%")

NUMERIC_FEATURES = [
    "order_value_first_order", "freight_pct_first_order",
    "n_items_first_order", "n_distinct_categories_first_order", "n_distinct_sellers_first_order",
    "n_installments_first_order", "n_payment_methods_first_order",
    "delivery_days_first_order", "was_late_first_order",
    "review_score_first_order", "had_review",
    "signup_month", "signup_hour", "delivery_days_missing",
]
CATEGORICAL_FEATURES = [
    "dominant_payment_type_first_order", "signup_dow",
    "customer_state_grouped", "top_category_grouped",
]

X_train = train_df[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
y_train = train_df["churned"]
X_test = test_df[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
y_test = test_df["churned"]

preprocessor = ColumnTransformer([
    ("num", StandardScaler(), NUMERIC_FEATURES),
    ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
])

models = {
    "baseline_stratified": Pipeline([
        ("preprocess", preprocessor),
        ("clf", DummyClassifier(strategy="stratified", random_state=42)),
    ]),
    "logistic_regression": Pipeline([
        ("preprocess", preprocessor),
        ("clf", LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42)),
    ]),
    "random_forest": Pipeline([
        ("preprocess", preprocessor),
        ("clf", RandomForestClassifier(
            n_estimators=300, max_depth=10, min_samples_leaf=20,
            class_weight="balanced", random_state=42, n_jobs=-1
        )),
    ]),
}

results = []
fitted_models = {}
roc_data = {}

for name, pipe in models.items():
    print(f"\n{'='*60}\nTraining {name}\n{'='*60}")
    pipe.fit(X_train, y_train)
    fitted_models[name] = pipe

    y_pred = pipe.predict(X_test)
    y_proba = pipe.predict_proba(X_test)[:, 1]
    roc_data[name] = roc_curve(y_test, y_proba)

    acc = accuracy_score(y_test, y_pred)
    # "Retained" (churned=0) is the minority/positive-interest class for precision/recall
    prec_retained = precision_score(y_test, y_pred, pos_label=0)
    rec_retained = recall_score(y_test, y_pred, pos_label=0)
    f1_retained = f1_score(y_test, y_pred, pos_label=0)
    prec_churned = precision_score(y_test, y_pred, pos_label=1)
    rec_churned = recall_score(y_test, y_pred, pos_label=1)
    f1_churned = f1_score(y_test, y_pred, pos_label=1)
    f1_macro = f1_score(y_test, y_pred, average="macro")
    roc_auc = roc_auc_score(y_test, y_proba)
    pr_auc = average_precision_score(y_test, 1 - y_proba, pos_label=0)
    cm = confusion_matrix(y_test, y_pred)

    print(f"Accuracy: {acc:.4f}")
    print(f"ROC-AUC: {roc_auc:.4f} | PR-AUC (retained class): {pr_auc:.4f}")
    print(f"Retained class  - Precision: {prec_retained:.4f}  Recall: {rec_retained:.4f}  F1: {f1_retained:.4f}")
    print(f"Churned class   - Precision: {prec_churned:.4f}  Recall: {rec_churned:.4f}  F1: {f1_churned:.4f}")
    print(f"Macro F1: {f1_macro:.4f}")
    print("Confusion matrix ([[TN, FP],[FN, TP]], where positive=churned=1):")
    print(cm)

    fig, ax = plt.subplots(figsize=(5,5))
    ConfusionMatrixDisplay(cm, display_labels=["Retained","Churned"]).plot(ax=ax, cmap="Blues", colorbar=False)
    ax.set_title(f"Confusion Matrix - {name}")
    plt.tight_layout()
    plt.savefig(f"results/confusion_matrix_{name}.png")
    plt.close()

    results.append({
        "model": name, "accuracy": acc, "roc_auc": roc_auc, "pr_auc_retained": pr_auc,
        "precision_retained": prec_retained, "recall_retained": rec_retained, "f1_retained": f1_retained,
        "precision_churned": prec_churned, "recall_churned": rec_churned, "f1_churned": f1_churned,
        "f1_macro": f1_macro,
        "tn": cm[0,0], "fp": cm[0,1], "fn": cm[1,0], "tp": cm[1,1],
    })

# ROC curve comparison plot (all models overlaid)
fig, ax = plt.subplots(figsize=(7,6))
for name, (fpr, tpr, _) in roc_data.items():
    auc_val = [r["roc_auc"] for r in results if r["model"] == name][0]
    ax.plot(fpr, tpr, label=f"{name} (AUC={auc_val:.3f})")
ax.plot([0,1],[0,1],"k--", alpha=0.4, label="Random")
ax.set_xlabel("False Positive Rate")
ax.set_ylabel("True Positive Rate")
ax.set_title("ROC Curve Comparison")
ax.legend()
plt.tight_layout()
plt.savefig("results/roc_curve_comparison.png")
plt.close()

results_df = pd.DataFrame(results)
results_df.to_csv("results/churn_model_metrics.csv", index=False)
print(f"\n\nSaved metrics to results/churn_model_metrics.csv")
print(results_df[["model","accuracy","roc_auc","f1_retained","f1_churned","f1_macro"]])

# Best model = highest F1 on the retained (minority, business-relevant) class, among the
# two real models (baseline is for context only, never eligible to be "best")
real_models_df = results_df[results_df["model"] != "baseline_stratified"]
best_name = real_models_df.sort_values("f1_retained", ascending=False).iloc[0]["model"]
print(f"\nBest model by F1 (retained class), excluding baseline: {best_name}")
joblib.dump(fitted_models[best_name], f"models/best_churn_model_{best_name}.joblib")
print(f"Saved to models/best_churn_model_{best_name}.joblib")

# Feature importance / coefficients for interpretability
print(f"\n=== Feature importance / coefficients ===")
cat_encoder = fitted_models["random_forest"].named_steps["preprocess"].named_transformers_["cat"]
cat_feature_names = list(cat_encoder.get_feature_names_out(CATEGORICAL_FEATURES))
all_feature_names = NUMERIC_FEATURES + cat_feature_names

rf_importances = fitted_models["random_forest"].named_steps["clf"].feature_importances_
rf_imp_df = pd.DataFrame({"feature": all_feature_names, "importance": rf_importances}).sort_values("importance", ascending=False)
rf_imp_df.to_csv("results/rf_feature_importance.csv", index=False)
print("\nTop 10 Random Forest feature importances:")
print(rf_imp_df.head(10).to_string(index=False))

lr_coefs = fitted_models["logistic_regression"].named_steps["clf"].coef_[0]
lr_coef_df = pd.DataFrame({"feature": all_feature_names, "coefficient": lr_coefs}).sort_values("coefficient")
lr_coef_df.to_csv("results/lr_coefficients.csv", index=False)
print("\nTop 5 Logistic Regression coefficients pushing toward CHURN (positive):")
print(lr_coef_df.tail(5).to_string(index=False))
print("\nTop 5 pushing toward RETENTION (negative):")
print(lr_coef_df.head(5).to_string(index=False))
