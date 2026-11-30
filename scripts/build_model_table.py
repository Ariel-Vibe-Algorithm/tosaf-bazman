"""בונה טבלה למודל (M3): הקובץ הנקי של M2 + עמודת "נמדד פריטין" + שינה וישיבה.
הרצה: python scripts/build_model_table.py   (מהתיקייה הראשית של הריפו, אחרי clean_data.py)
קלט: data/nhanes_supplements_vitd_clean.csv + data/raw/SLQ_*.xpt + data/raw/PAQ_*.xpt
פלט: data/nhanes_model_ready.csv
הקובץ הנקי של M2 לא משתנה. הניקוי של השינה והישיבה זהה לזה שבמחברת (eda.ipynb, נספח).
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW, DATA = ROOT / "data" / "raw", ROOT / "data"
read = lambda n: pd.read_sas(RAW / f"{n}.xpt", format="xport", encoding=None)

df = pd.read_csv(DATA / "nhanes_supplements_vitd_clean.csv")
n_start = len(df)

# 1) האם נמדד פריטין: 1 = יש ערך, 0 = לא נמדד (ב-2021-2023 נמדד רק לנשים עד גיל 49)
df["ferritin_measured"] = df.ferritin_ng_ml.notna().astype(int)

# 2) שינה וישיבה: רק שלוש השאלות שנשאלו באותה צורה בשני הסבבים
keep = {"SLD012": "sleep_weekday_h", "SLD013": "sleep_weekend_h", "PAD680": "sedentary_min"}
parts = []
for s in ["J", "L"]:
    both = read(f"SLQ_{s}").merge(read(f"PAQ_{s}"), on="SEQN", how="outer")
    parts.append(both[["SEQN", *keep]].rename(columns={"SEQN": "seqn", **keep}))
life = pd.concat(parts, ignore_index=True)
# 7777 = סירב, 9999 = לא יודע -> חסר. round() הופך את ה-0 של SAS (5e-79) ל-0 אמיתי
life["sedentary_min"] = life.sedentary_min.mask(life.sedentary_min >= 7777).round()
df = df.merge(life, on="seqn", how="left")

sleep_cols = ["sleep_weekday_h", "sleep_weekend_h"]
life_cols = sleep_cols + ["sedentary_min"]
missing = df[life_cols].isna().any(axis=1)
df = df[~missing].copy()                                      # מורידים מי שחסרה לו תשובה (לא ממלאים)
df[sleep_cols] = df[sleep_cols].replace(2, 3)                 # "פחות מ-3 שעות" -> 3; "14 ומעלה" נשאר 14
over = df.sleep_weekday_h + df.sedentary_min / 60 > 24        # שינה + ישיבה מעל 24 שעות: מקצצים את הישיבה
df.loc[over, "sedentary_min"] = (24 - df.loc[over, "sleep_weekday_h"]) * 60

# העמודות באותו סדר כמו בקובץ הנקי, והעמודות החדשות לפני משתני היעד
targets = ["vitd_nmol_l", "vitd_status", "vitd_low", "iron_low"]
cols = [c for c in df.columns if c not in targets + ["ferritin_measured"] + life_cols]
df = df[cols + ["ferritin_measured"] + life_cols + targets].reset_index(drop=True)

assert not df.seqn.duplicated().any()
assert df.drop(columns=["ferritin_ng_ml", "iron_low"]).isna().sum().sum() == 0
assert (df.ferritin_measured == df.ferritin_ng_ml.notna()).all()
assert (df.sleep_weekday_h + df.sedentary_min / 60 <= 24).all()
df.to_csv(DATA / "nhanes_model_ready.csv", index=False, encoding="utf-8")

by_cycle = ", ".join(f"{c}: {k}" for c, k in df.cycle.value_counts().sort_index().items())
print(f"{n_start} שורות -> {len(df)} שורות, {df.shape[1]} עמודות ({by_cycle})")
print(f"הורדו {missing.sum()} בלי תשובה על שינה או ישיבה, קוצצה ישיבה ל-{over.sum()}")
print(f"פריטין נמדד ב-{df.ferritin_measured.sum()} שורות, לא נמדד ב-{(df.ferritin_measured == 0).sum()}")
