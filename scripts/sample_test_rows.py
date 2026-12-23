"""30 random rows from the TEST set, with the saved model's prediction next to the real answer.

Reproduces the split from model.ipynb (same drop list, 80/20, random_state=42,
stratified on vitd_low + cycle), loads models/vitd_low_logreg.joblib (no retraining)
and writes docs/test_sample_30.csv. Run from the repo root:
    .venv/bin/python scripts/sample_test_rows.py
"""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split

df = pd.read_csv(Path("data") / "nhanes_model_ready.csv")
TARGET = "vitd_low"
DROP = ["vitd_nmol_l", "vitd_status", "iron_low", "ferritin_ng_ml",
        "ferritin_measured", "seqn", "weight_kg"]
X = df.drop(columns=[TARGET, *DROP])
y = df[TARGET]
strata = y.astype(str) + "_" + df.cycle
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=strata)

model = joblib.load(Path("models") / "vitd_low_logreg.joblib")
pred = model.predict(X_test)
proba = model.predict_proba(X_test)[:, 1]

# Sanity check: must match step 7 of model.ipynb (1,014 TN, 419 FP, 95 FN, 366 TP)
tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
assert (tn, fp, fn, tp) == (1014, 419, 95, 366), (tn, fp, fn, tp)
print(f"Full test set OK: {len(y_test):,} rows, TN {tn}, FP {fp}, FN {fn}, TP {tp}")

OUTCOME = {(1, 1): "TP: correct, caught a low", (0, 0): "TN: correct, not low",
           (1, 0): "FP: false alarm", (0, 1): "FN: missed a low"}

sample = X_test.sample(30, random_state=7).index
out = pd.DataFrame({
    "seqn": df.loc[sample, "seqn"],
    "cycle": df.loc[sample, "cycle"],
    "age": df.loc[sample, "age_years"],
    "sex": df.loc[sample, "sex"],
    "race_ethnicity": df.loc[sample, "race_ethnicity"],
    "season": df.loc[sample, "exam_season"],
    "bmi": df.loc[sample, "bmi"],
    "supp_vitd_mcg": df.loc[sample, "supp_vitd_mcg"],
    "n_supplements": df.loc[sample, "n_supplements"],
    "score_0_100": (pd.Series(proba, index=X_test.index)[sample] * 100).round(0).astype(int),
    "model_says_low": pd.Series(pred, index=X_test.index)[sample],
    "real_vitd_nmol_l": df.loc[sample, "vitd_nmol_l"],
    "really_low": y_test[sample],
})
out["outcome"] = [OUTCOME[(p, r)] for p, r in zip(out.model_says_low, out.really_low)]
out = out.reset_index(drop=True)
out.index += 1

dest = Path("docs") / "test_sample_30.csv"
out.to_csv(dest, index_label="row", encoding="utf-8-sig")
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 30)
print(out.to_string())
print()
print(out.outcome.value_counts().to_string())
print(f"\nSaved {dest}")
