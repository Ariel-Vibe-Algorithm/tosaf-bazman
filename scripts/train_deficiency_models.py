"""Two more deficiency models, built the same way as the vitamin D model in model.ipynb: iron and vitamin C.

For each nutrient: same 22-23 features as the vitamin D model (things the app can ask), 80/20 split before
anything else, 5-fold CV on train only to compare models, the choice made on CV, then the test set used once.
Saves models/<name>.joblib and docs/deficiency_models.json (numbers for the app and the README).

- iron_low: ferritin < 15 ng/mL (WHO), already in data/nhanes_model_ready.csv. Only people with ferritin
  (ferritin_measured = 1). In 2021-2023 the CDC measured ferritin only in women up to 49.
  Note (30/12/2026): a first version of this script chose by ROC AUC alone and picked a random forest that
  memorised train; its iron test result was seen before the rule was changed to the M3 rule below, so the
  iron test set has been looked at twice. The vitamin C choice is the same under both rules.
- vitc_low: serum vitamin C < 11.4 umol/L (CDC; source in the research table). VIC_J.xpt exists only for
  2017-2018, so this model uses one cycle and has no cycle feature.
Run from the repo root (after scripts/build_model_table.py):  python scripts/train_deficiency_models.py
"""
import json
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parent.parent
VITD_MODEL = joblib.load(ROOT / "models" / "vitd_low_logreg.joblib")
FEATURES = list(VITD_MODEL.feature_names_in_)  # the 23 columns the app already knows how to fill
CATEGORICAL = ["cycle", "sex", "race_ethnicity", "exam_season"]
BINS = [0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0]
VITC_CUTOFF = 11.4  # umol/L, https://stacks.cdc.gov/view/cdc/130710


def load(name: str):
    df = pd.read_csv(ROOT / "data" / "nhanes_model_ready.csv")
    if name == "iron_low":
        df = df[df.ferritin_measured == 1].copy()
        df["y"] = df.iron_low.astype(int)
        # No cycle feature: in 2021-2023 ferritin was measured only in women up to 49, so "cycle" would stand
        # for sex and age, and the app (which fixes cycle to 2021-2023) would show a man a value no man had.
        feats, strata = [f for f in FEATURES if f != "cycle"], df.iron_low.astype(int).astype(str) + "_" + df.cycle
    else:
        raw = ROOT / "data" / "raw" / "VIC_J.xpt"
        if not raw.exists():
            raise SystemExit(f"חסר {raw}. מורידים מ-https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/VIC_J.xpt")
        vic = pd.read_sas(raw)[["SEQN", "LBDVICSI"]].rename(columns={"SEQN": "seqn", "LBDVICSI": "vitc_umol_l"})
        df = df[df.cycle == "2017-2018"].merge(vic.dropna(), on="seqn", how="inner")
        df["y"] = (df.vitc_umol_l < VITC_CUTOFF).astype(int)
        feats = [f for f in FEATURES if f != "cycle"]
        strata = df.y.astype(str)
    return df, feats, strata


def make_pipe(clf, feats):
    cats = [c for c in CATEGORICAL if c in feats]
    nums = [c for c in feats if c not in cats]
    return Pipeline([("prep", ColumnTransformer([("num", StandardScaler(), nums),
                                                 ("cat", OneHotEncoder(handle_unknown="ignore"), cats)])),
                     ("clf", clf)])


def run(name: str) -> dict:
    df, feats, strata = load(name)
    X, y = df[feats], df.y
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=strata)
    cv = StratifiedKFold(5, shuffle=True, random_state=42)
    candidates = {
        "logistic regression": make_pipe(LogisticRegression(max_iter=2000, class_weight="balanced"), feats),
        "random forest": make_pipe(RandomForestClassifier(n_estimators=300, min_samples_leaf=5, class_weight="balanced",
                                                          n_jobs=-1, random_state=42), feats),
        "gradient boosting": make_pipe(HistGradientBoostingClassifier(class_weight="balanced", random_state=42), feats),
        "decision tree (depth 5)": make_pipe(DecisionTreeClassifier(max_depth=5, class_weight="balanced",
                                                                    random_state=42), feats),
        "baseline: always 'not low'": DummyClassifier(strategy="most_frequent"),
    }
    compare = {}
    for m, est in candidates.items():
        res = cross_validate(est, X_train, y_train, cv=cv, return_train_score=True,
                             scoring={"roc_auc": "roc_auc", "recall": "recall",
                                      "precision": "precision"}, error_score="raise")
        compare[m] = {k: round(float(res[f"test_{k}"].mean()), 3) for k in ("roc_auc", "recall", "precision")}
        compare[m]["train_roc_auc"] = round(float(res["train_roc_auc"].mean()), 3)
    # The choice, on CV only, with the M3 rule of the team (docs/index.html): the costly error is a missed
    # deficiency. 1) drop models that memorise train (train AUC - CV AUC > 0.1); 2) among models whose CV AUC is
    # within 0.02 of the best remaining one, take the highest CV recall; a tie goes to logistic regression.
    real = {m: v for m, v in compare.items() if not m.startswith("baseline")}
    fair = {m: v for m, v in real.items() if v["train_roc_auc"] - v["roc_auc"] <= 0.1} or real
    top = max(v["roc_auc"] for v in fair.values())
    close = {m: v for m, v in fair.items() if v["roc_auc"] >= top - 0.02}
    chosen = max(close, key=lambda m: (close[m]["recall"], m == "logistic regression"))

    model = candidates[chosen].fit(X_train, y_train)  # the test set is used once, here
    prob = model.predict_proba(X_test)[:, 1]
    pred = (prob >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, pred, labels=[0, 1]).ravel()
    t = pd.DataFrame({"low": y_test.values, "bin": pd.cut(prob, BINS, include_lowest=True)})
    bins = [{"lo": max(float(b.left), 0.0), "hi": float(b.right), "n": int(len(g)), "pct_low": round(float(g.low.mean() * 100), 1)}
            for b, g in t.groupby("bin", observed=True)]
    joblib.dump(model, ROOT / "models" / f"{name}.joblib")
    out = {
        "target": name, "rows": int(len(df)), "n_train": int(len(X_train)), "n_test": int(len(X_test)),
        "pct_low_all": round(float(y.mean() * 100), 1), "features": feats, "chosen": chosen, "cv": compare,
        "test": {"roc_auc": round(float(roc_auc_score(y_test, prob)), 3), "recall": round(float(recall_score(y_test, pred)), 3),
                 "precision": round(float(precision_score(y_test, pred, zero_division=0)), 3),
                 "accuracy": round(float((pred == y_test).mean()), 3), "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
                 "baseline_accuracy": round(float((y_test == 0).mean()), 3), "n_low": int(y_test.sum())},
        "train_recall": round(float(recall_score(y_train, model.predict(X_train))), 3),
        "score_bins": bins,
        # for the app (deficiency.py): race is not asked, so the app averages over groups by their train share;
        # train_mean = the average train person after the pipeline's scaling, for "what raised your score"
        "race_share": X_train.race_ethnicity.value_counts(normalize=True).round(4).to_dict(),
        "train_mean": dict(zip(model.named_steps["prep"].get_feature_names_out(),
                               model.named_steps["prep"].transform(X_train).mean(axis=0).round(5).tolist())),
    }
    if chosen == "logistic regression":
        names = model.named_steps["prep"].get_feature_names_out()
        coef = pd.Series(model.named_steps["clf"].coef_[0], index=[n.split("__", 1)[1] for n in names])
        out["top_coef"] = coef.reindex(coef.abs().sort_values(ascending=False).index).head(8).round(2).to_dict()
    return out


if __name__ == "__main__":
    warnings.filterwarnings("ignore", category=UserWarning)  # precision of the baseline is 0/0
    report = {name: run(name) for name in ("iron_low", "vitc_low")}
    (ROOT / "docs" / "deficiency_models.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for name, r in report.items():
        print(f"\n=== {name}: {r['rows']:,} אנשים, {r['pct_low_all']}% בחוסר. train {r["n_train"]:,}, test {r["n_test"]:,}")
        print(pd.DataFrame(r["cv"]).T.to_string())
        t = r["test"]
        print(f"נבחר (לפי CV): {r['chosen']}")
        print(f"test: AUC {t['roc_auc']}, recall {t['recall']} ({t['tp']}/{t['n_low']}), precision {t['precision']}, "
              f"accuracy {t['accuracy']} (baseline {t['baseline_accuracy']}), train recall {r['train_recall']}")
        print("% בחוסר לפי טווח ציון ב-test:", [(f"{b['lo']*100:.0f}-{b['hi']*100:.0f}", b["n"], b["pct_low"]) for b in r["score_bins"]])
        if "top_coef" in r:
            print("מקדמים חזקים:", r["top_coef"])
    print("\nנשמר: models/iron_low.joblib, models/vitc_low.joblib, docs/deficiency_models.json")
