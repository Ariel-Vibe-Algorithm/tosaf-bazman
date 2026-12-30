"""Check the "ויטמין D" (risk) screen of the app: the score it shows must equal the saved model.

Runs app.py headless with Streamlit's AppTest (no browser, nothing is retrained), fills the form for
several people, and compares the score on the result screen to the model computed directly.
Run it after every change to the app or the design. From the repo root:
    python scripts/check_risk_view.py
Ends with "כל הבדיקות עברו" or stops at the first failure.
"""
import logging
import re
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from streamlit.testing.v1 import AppTest

logging.getLogger("streamlit").setLevel(logging.ERROR)  # hides "missing ScriptRunContext" noise
ROOT = Path(__file__).resolve().parent.parent
APP = str(ROOT / "app.py")
AVERAGE = "לא לבחור (ממוצע של כל הקבוצות)"  # same text as risk_view.AVERAGE

model = joblib.load(ROOT / "models" / "vitd_low_logreg.joblib")
df = pd.read_csv(ROOT / "data" / "nhanes_model_ready.csv")
X = df[list(model.feature_names_in_)]
X_train, X_test, y_train, y_test = train_test_split(  # same split as model.ipynb
    X, df.vitd_low, test_size=0.2, random_state=42, stratify=df.vitd_low.astype(str) + "_" + df.cycle)
shares = X_train.race_ethnicity.value_counts(normalize=True)
cap = X_train.select_dtypes("number").max()


def model_score(p: dict, race: str | None) -> int:
    """The score (0-100) computed straight from the model, the way risk_view.py should do it."""
    p = {k: (min(v, cap[k]) if k in cap else v) for k, v in p.items()}
    if race:
        return round(model.predict_proba(pd.DataFrame([{**p, "race_ethnicity": race}]))[0, 1] * 100)
    rows = pd.DataFrame([{**p, "race_ethnicity": r} for r in shares.index])
    return round(float(np.dot(model.predict_proba(rows)[:, 1], shares.values)) * 100)


def person(age, sex, height, weight, season, vitd=0.0, n=0, kinds=(), iron=0, sleep_wd=7.5, sleep_we=8.5, sit_h=6.0):
    return {"cycle": "2021-2023", "age_years": age, "sex": sex, "exam_season": season,
            "bmi": weight / (height / 100) ** 2, "takes_supplement": int(n > 0), "n_supplements": n,
            "supp_vitd_mcg": vitd, "supp_vitc_mg": 0, "supp_magnesium_mg": 0, "supp_iron_mg": iron,
            "supp_zinc_mg": 0, "supp_b12_mcg": 0, "supp_calcium_mg": 0,
            "takes_creatine": int("קריאטין" in kinds), "takes_probiotic": int("פרוביוטיקה" in kinds),
            "takes_fish_oil": int("שמן דגים" in kinds), "takes_multivitamin": int("מולטי-ויטמין" in kinds),
            "takes_protein_powder": int("אבקת חלבון" in kinds), "sleep_weekday_h": sleep_wd,
            "sleep_weekend_h": sleep_we, "sedentary_min": min(sit_h * 60, (24 - sleep_wd) * 60)}


def open_screen(answers: dict, step: int) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=90)
    at.session_state["s_onboarded"] = True  # skip the first-visit questions
    at.session_state["tab"] = "vitd"
    for k, v in {**answers, "r_step": step}.items():
        at.session_state[k] = v
    return at.run()


def check(ok: bool, text: str):
    print(("עבר   " if ok else "נכשל  ") + text)
    if not ok:
        sys.exit(1)


BASE = {"r_age": 25, "r_sex": "female", "r_height": 170, "r_weight": 65, "r_season": "Nov-Apr", "r_race": AVERAGE}
CASES = [  # (name, form answers, the same person for the model, race or None for the average)
    ("בלי תוספים, חורף", {**BASE, "r_uses": "לא"}, person(25, "female", 170, 65, "Nov-Apr"), None),
    ("1000 IU ויטמין D ומולטי-ויטמין", {**BASE, "r_uses": "כן", "r_unit": "IU", "r_vitd_iu": 1000,
     "r_kinds": ["מולטי-ויטמין"], "r_n": 2}, person(25, "female", 170, 65, "Nov-Apr", vitd=25, n=2, kinds=["מולטי-ויטמין"]), None),
    ("מוצא נבחר, גבר 40, BMI 31, קיץ", {**BASE, "r_age": 40, "r_sex": "male", "r_height": 175, "r_weight": 95,
     "r_season": "May-Oct", "r_race": "Non-Hispanic Black", "r_uses": "לא"},
     person(40, "male", 175, 95, "May-Oct"), "Non-Hispanic Black"),
    ("50 מק\"ג וברזל 18, ישיבה 20 שעות (מקוצרת)", {**BASE, "r_uses": "כן", "r_unit": "מק\"ג", "r_vitd_mcg": 50.0,
     "r_iron": 18, "r_n": 1, "r_sleep_wd": 9.0, "r_sit": 20.0},
     person(25, "female", 170, 65, "Nov-Apr", vitd=50, n=1, iron=18, sleep_wd=9.0, sit_h=20.0), None),
    ("ענה 'לא' אחרי שמילא כמויות: הכמויות מתאפסות", {**BASE, "r_uses": "לא", "r_vitd_iu": 4000, "r_n": 3},
     person(25, "female", 170, 65, "Nov-Apr"), None),
    ("10,000 IU: מוקטן לערך הגבוה בנתונים", {**BASE, "r_uses": "כן", "r_unit": "IU", "r_vitd_iu": 10000, "r_n": 1},
     person(25, "female", 170, 65, "Nov-Apr", vitd=250, n=1), None),
    ("גיל 80, BMI 45", {**BASE, "r_age": 80, "r_height": 150, "r_weight": 101, "r_uses": "לא"},
     person(80, "female", 150, 101, "Nov-Apr"), None),
]

for name, answers, p, race in CASES:
    at = open_screen(answers, step=4)
    check(not at.exception, f"{name}: מסך התוצאה נפתח בלי שגיאה")
    html = " ".join(m.value for m in at.markdown)
    shown = re.search(r'class="num">(\d+)<', html)
    expected = model_score(p, race)
    check(shown is not None and int(shown.group(1)) == expected,
          f"{name}: המסך מציג {shown.group(1) if shown else '?'}, המודל נותן {expected}")
    check("-0 עד" not in html, f"{name}: אין \"-0\" בטווח הציון")

for step in (1, 2, 3):
    at = open_screen({"r_uses": "כן"}, step)
    check(not at.exception, f"שלב {step} מתוך 3 נפתח בלי שגיאה")

at = open_screen({}, step=1)
for key in ("next_1", "next_2", "next_3"):
    at = at.button(key=key).click().run()
check(not at.exception and 'class="num"' in " ".join(m.value for m in at.markdown),
      "לחיצה על \"המשך\" שלוש פעמים מגיעה למסך התוצאה")

score = model.predict_proba(X_test)[:, 1]
bins = pd.cut(score, [0, .2, .4, .5, .6, .8, 1], include_lowest=True)
pct = (pd.Series(y_test.values).groupby(bins, observed=True).mean() * 100).round(1).tolist()
check(pct == [2.2, 12.3, 21.8, 28.2, 41.2, 68.0], f"% נמוכים לפי טווח ציון ב-test: {pct}")

print("\nכל הבדיקות עברו")
