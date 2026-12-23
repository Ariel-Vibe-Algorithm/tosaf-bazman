"""Every model from model.ipynb step 6, plus the baseline and a simple rule, scored on the TEST set.

For the M3 page only. The model was chosen before this, on 5-fold CV on train (model.ipynb
step 6); these test numbers are a report, not a reason to re-select.
Same split as model.ipynb. Writes docs/test_all_models.csv. Run from the repo root:
    .venv/bin/python scripts/test_all_models.py
"""
from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

df = pd.read_csv(Path("data") / "nhanes_model_ready.csv")
TARGET = "vitd_low"
DROP = ["vitd_nmol_l", "vitd_status", "iron_low", "ferritin_ng_ml",
        "ferritin_measured", "seqn", "weight_kg"]
X = df.drop(columns=[TARGET, *DROP])
y = df[TARGET]
strata = y.astype(str) + "_" + df.cycle
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=strata)

categorical = ["cycle", "sex", "race_ethnicity", "exam_season"]
numeric = [c for c in X.columns if c not in categorical]


def make_pipe(clf, cats=categorical):
    return Pipeline([("prep", ColumnTransformer([
        ("num", StandardScaler(), numeric),
        ("cat", OneHotEncoder(handle_unknown="ignore"), cats)])), ("clf", clf)])


candidates = {
    "logistic regression": make_pipe(LogisticRegression(max_iter=1000, class_weight="balanced")),
    "random forest": make_pipe(RandomForestClassifier(n_estimators=300, min_samples_leaf=5,
                                                      class_weight="balanced", n_jobs=-1, random_state=42)),
    "gradient boosting": make_pipe(HistGradientBoostingClassifier(class_weight="balanced", random_state=42)),
    "SVM": make_pipe(SVC(class_weight="balanced")),
    "decision tree (depth 5)": make_pipe(DecisionTreeClassifier(max_depth=5, class_weight="balanced",
                                                                random_state=42)),
    "KNN (k=25)": make_pipe(KNeighborsClassifier(n_neighbors=25)),
    "naive Bayes": make_pipe(GaussianNB()),
    "logistic, no cycle/race": make_pipe(LogisticRegression(max_iter=1000, class_weight="balanced"),
                                         cats=["sex", "exam_season"]),
    "baseline: always 'not low'": DummyClassifier(strategy="most_frequent"),
}


def scores(y_true, pred):
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {"missed_low (FN)": fn, "false_alarm (FP)": fp, "caught_low (TP)": tp, "correct_not_low (TN)": tn,
            "accuracy": accuracy_score(y_true, pred), "recall": recall_score(y_true, pred, zero_division=0),
            "precision": precision_score(y_true, pred, zero_division=0)}


rows = {}
for name, est in candidates.items():
    est.fit(X_train, y_train)
    rows[name] = {**scores(y_test, est.predict(X_test)),
                  "train_recall": recall_score(y_train, est.predict(X_train), zero_division=0)}

# Simple rule, no model: "low" if the person takes no vitamin D from supplements
rule = lambda d: (d.supp_vitd_mcg == 0).astype(int)
rows["rule: no vitamin D supplement"] = {**scores(y_test, rule(X_test)),
                                         "train_recall": recall_score(y_train, rule(X_train))}

out = pd.DataFrame(rows).T
for c in ["accuracy", "recall", "precision", "train_recall"]:
    out[c] = out[c].astype(float).round(3)
dest = Path("docs") / "test_all_models.csv"
out.to_csv(dest, index_label="model")
pd.set_option("display.width", 200)
print(f"test rows: {len(y_test):,}, truly low: {int(y_test.sum())}")
print(out.to_string())
print(f"\nSaved {dest}")
