"""תצוגת "בדיקת סיכון" של האפליקציה: המודל של M3 (model.ipynb) מעריך אם כדאי לבדוק ויטמין D.

המודל: רגרסיה לוגיסטית שאומנה על ה-train ונשמרה ב-models/vitd_low_logreg.joblib.
האפליקציה לא מאמנת שום דבר מחדש. היא רק טוענת את המודל וחוזה.

שתי עמודות של המודל לא קיימות אצל משתמש ישראלי, והחלטנו להשאיר את המודל כמו שהוא:
- cycle (סבב הסקר): קבוע "2021-2023", הסבב החדש ביותר.
- race_ethnicity (מוצא לפי הקטגוריות האמריקאיות): המשתמש יכול לבחור, וברירת המחדל היא ממוצע
  של התחזיות לכל 6 הקטגוריות, משוקלל לפי החלק של כל קטגוריה ב-train.
"""
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

from nav import title
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models" / "vitd_low_logreg.joblib"
DATA_PATH = ROOT / "data" / "nhanes_model_ready.csv"
THRESHOLD = 0.5  # הסף שבו נבדק המודל במחברת (recall 0.794 על ה-test)
IU_PER_MCG = 40  # 1 מק"ג ויטמין D = 40 יחידות בינלאומיות (IU)

RACE_HE = {
    "Non-Hispanic White": "לבן לא היספני",
    "Non-Hispanic Black": "שחור לא היספני",
    "Mexican American": "אמריקאי ממוצא מקסיקני",
    "Other Hispanic": "היספני אחר",
    "Non-Hispanic Asian": "אסייתי לא היספני",
    "Other/Multiracial": "אחר / מעורב",
}
AVERAGE = "לא לבחור (ממוצע של כל הקבוצות)"

# שמות בעברית לעמודות, להסבר "מה מעלה ומה מוריד את הציון"
FEATURE_HE = {
    "age_years": "גיל", "sex": "מין", "exam_season": "עונה", "bmi": "BMI",
    "takes_supplement": "לוקח/ת תוסף כלשהו", "n_supplements": "מספר תוספים שונים",
    "supp_vitd_mcg": "ויטמין D מתוסף", "supp_vitc_mg": "ויטמין C מתוסף",
    "supp_magnesium_mg": "מגנזיום מתוסף", "supp_iron_mg": "ברזל מתוסף", "supp_zinc_mg": "אבץ מתוסף",
    "supp_b12_mcg": "ויטמין B12 מתוסף", "supp_calcium_mg": "סידן מתוסף",
    "takes_creatine": "קריאטין", "takes_probiotic": "פרוביוטיקה", "takes_fish_oil": "שמן דגים",
    "takes_multivitamin": "מולטי-ויטמין", "takes_protein_powder": "אבקת חלבון",
    "sleep_weekday_h": "שעות שינה באמצע השבוע", "sleep_weekend_h": "שעות שינה בסוף השבוע",
    "sedentary_min": "זמן ישיבה ביום",
}


@st.cache_resource
def load_model():
    return joblib.load(MODEL_PATH)


@st.cache_data
def load_split():
    """אותה חלוקה בדיוק כמו במחברת (80/20, random_state=42, שכבות לפי vitd_low + cycle)."""
    df = pd.read_csv(DATA_PATH)
    y = df.vitd_low
    X = df[list(load_model().feature_names_in_)]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y.astype(str) + "_" + df.cycle)
    return X_train, X_test, y_train, y_test


@st.cache_data
def test_score_table() -> pd.DataFrame:
    """כמה אנשים ב-test היו באמת נמוכים, לפי טווח הציון שהמודל נתן להם.
    ה-test לא שימש לאימון, ולכן זו בדיקה הוגנת של מה שהציון אומר."""
    model = load_model()
    _, X_test, _, y_test = load_split()
    score = model.predict_proba(X_test)[:, 1]
    bins = [0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0]
    t = pd.DataFrame({"low": y_test.values, "bin": pd.cut(score, bins, include_lowest=True)})
    out = t.groupby("bin", observed=True).low.agg(["size", "mean"]).reset_index()
    out["lo"], out["hi"] = [b.left for b in out.bin], [b.right for b in out.bin]
    return out


def predict(model, person: dict, race: str) -> float:
    """הציון של המודל (0 עד 1). אם לא נבחר מוצא: ממוצע משוקלל על כל הקבוצות."""
    if race != AVERAGE:
        return float(model.predict_proba(pd.DataFrame([{**person, "race_ethnicity": race}]))[0, 1])
    shares = load_split()[0].race_ethnicity.value_counts(normalize=True)
    rows = pd.DataFrame([{**person, "race_ethnicity": r} for r in shares.index])
    return float(np.dot(model.predict_proba(rows)[:, 1], shares.values))


def contributions(model, person: dict, race: str) -> pd.Series:
    """כמה כל תכונה מזיזה את הציון לעומת האדם הממוצע ב-train (ביחידות של המודל, log-odds).
    מקדם × (הערך של המשתמש אחרי נרמול פחות הממוצע ב-train). סבב ומוצא לא מוצגים."""
    prep, clf = model.named_steps["prep"], model.named_steps["clf"]
    X_train = load_split()[0]
    user = pd.DataFrame([{**person, "race_ethnicity": race if race != AVERAGE else X_train.race_ethnicity.iloc[0]}])
    diff = (prep.transform(user) - prep.transform(X_train).mean(axis=0)).ravel() * clf.coef_.ravel()
    names = prep.get_feature_names_out()
    by_feature = {}
    for name, d in zip(names, diff):
        col = name.split("__", 1)[1]
        base = next((c for c in FEATURE_HE if col == c or col.startswith(c + "_")), None)
        if base is not None:  # cycle ו-race_ethnicity לא ב-FEATURE_HE, ולכן לא נספרים
            by_feature[base] = by_feature.get(base, 0) + d
    return pd.Series(by_feature).rename(index=lambda c: label(c, person))


def label(col: str, person: dict) -> str:
    """שם קריא עם הערך של המשתמש, למשל 'גיל: 25' או 'לא לוקח/ת ויטמין D מתוסף'."""
    v, name = person[col], FEATURE_HE[col]
    if col == "takes_supplement":
        return name if v else f"לא {name}"
    if col.startswith("takes_"):
        return f"לוקח/ת {name}" if v else f"לא לוקח/ת {name}"
    if col.startswith("supp_"):
        unit = "מק\"ג" if col.endswith("_mcg") else "מ\"ג"
        return f"לא לוקח/ת {name}" if v == 0 else f"{name}: {v:g} {unit} ליום"
    if col == "sex":
        return {"female": "מין: אישה", "male": "מין: גבר"}[v]
    if col == "exam_season":
        return {"Nov-Apr": "עונה: נובמבר–אפריל", "May-Oct": "עונה: מאי–אוקטובר"}[v]
    if col == "sedentary_min":
        return f"{name}: {v / 60:g} שעות"
    if col in ("bmi",):
        return f"{name}: {v:.1f}"
    return f"{name}: {v:g}"


DOSES = [  # מפתח, שם בשאלון, מקסימום, קפיצה
    ("r_vitc", "ויטמין C (מ\"ג)", 2000, 100), ("r_mag", "מגנזיום (מ\"ג)", 700, 50), ("r_iron", "ברזל (מ\"ג)", 130, 5),
    ("r_zinc", "אבץ (מ\"ג)", 90, 5), ("r_b12", "ויטמין B12 (מק\"ג)", 5000, 100), ("r_calcium", "סידן (מ\"ג)", 1600, 100),
]
DEFAULTS = {
    "r_step": 1, "r_age": 25, "r_sex": "female", "r_height": 170, "r_weight": 65, "r_race": AVERAGE,
    "r_uses": "לא", "r_unit": "IU", "r_vitd_iu": 0, "r_vitd_mcg": 0.0, **{d[0]: 0 for d in DOSES},
    "r_kinds": [], "r_n": 1, "r_sleep_wd": 7.5, "r_sleep_we": 8.5, "r_sit": 6.0,
}


def go(step: int):
    st.session_state["r_step"] = step


def nav(step: int, next_label: str = "המשך"):
    """כפתורי "המשך" ו"חזרה" בתחתית כל שלב."""
    st.button(next_label, type="primary", width="stretch", key=f"next_{step}", on_click=go, args=(step + 1,))
    if step > 1:
        st.button("חזרה", width="stretch", key=f"back_{step}", on_click=go, args=(step - 1,))


def show_risk_view():
    state = st.session_state
    for r, s in (("r_age", "s_age"), ("r_sex", "s_sex"), ("r_height", "s_height"), ("r_weight", "s_weight")):
        if state.get(s) is not None:  # מה שכבר ענו ב"קצת עליך" ממלא את הטופס (ואפשר לשנות כאן)
            state.setdefault(r, state[s])
    for key, value in DEFAULTS.items():
        state.setdefault(key, value)
    state.setdefault("r_season", "Nov-Apr" if date.today().month in (11, 12, 1, 2, 3, 4) else "May-Oct")
    step = state["r_step"]

    title("כדאי לבדוק ויטמין D?", "שלושה שלבים קצרים. זה כלי לימודי ולא אבחנה." if step <= 3 else "")
    if step <= 3:
        st.progress(step / 3, text=f"שלב {step} מתוך 3: {['עליך', 'תוספים', 'הרגלים'][step - 1]}")

    if step == 1:
        with st.container(border=True):
            a, b = st.columns(2)
            a.number_input("גיל", 18, 80, key="r_age", help="המודל למד על גילאי 18 עד 80.")
            b.radio("מין", ["female", "male"], horizontal=True, key="r_sex",
                    format_func={"female": "אישה", "male": "גבר"}.get)
            a.number_input("גובה (ס\"מ)", 120, 220, key="r_height")
            b.number_input("משקל (ק\"ג)", 35, 250, key="r_weight")
            st.radio("עונה עכשיו", ["Nov-Apr", "May-Oct"], horizontal=True, key="r_season",
                     format_func={"Nov-Apr": "נובמבר–אפריל", "May-Oct": "מאי–אוקטובר"}.get)
            with st.expander("מוצא (לא חובה)"):
                st.selectbox("מוצא לפי הסקר האמריקאי", [AVERAGE, *RACE_HE], key="r_race",
                             format_func=lambda r: RACE_HE.get(r, r),
                             help="הקטגוריות לא מתאימות לישראל. אם לא בוחרים, הציון הוא ממוצע של כל הקבוצות "
                                  "לפי גודלן בנתונים.")
        nav(1)
        return

    if step == 2:
        with st.container(border=True):
            uses = st.radio("לקחת תוספים בחודש האחרון?", ["לא", "כן"], horizontal=True, key="r_uses")
            if uses == "כן":
                st.pills("אילו מהסוגים האלה?",
                         ["מולטי-ויטמין", "שמן דגים", "פרוביוטיקה", "קריאטין", "אבקת חלבון"],
                         selection_mode="multi", key="r_kinds")
                st.number_input("כמה תוספים שונים בסך הכול", 1, 30, key="r_n")
                st.markdown("**כמה ליום, בממוצע?** הכמות כתובה על האריזה. מה שלא לוקחים נשאר 0.")
                unit = st.radio("יחידות ויטמין D", ["IU", "מק\"ג"], horizontal=True, key="r_unit",
                                help="על אריזות בישראל רשום לרוב IU. 1 מק\"ג = 40 IU.")
                if unit == "IU":
                    st.number_input("ויטמין D (IU ליום)", 0, 10_000, step=400, key="r_vitd_iu")
                else:
                    st.number_input("ויטמין D (מק\"ג ליום)", 0.0, 250.0, step=10.0, key="r_vitd_mcg")
                with st.expander("כמויות של תוספים אחרים: C, ברזל, מגנזיום ועוד"):
                    cols = st.columns(2)
                    for i, (key, name, top, jump) in enumerate(DOSES):
                        cols[i % 2].number_input(name, 0, top, step=jump, key=key)
                    st.caption("במולטי-ויטמין, כתבו את הכמויות מהתווית שלו.")
        nav(2)
        return

    if step == 3:
        with st.container(border=True):
            st.slider("שעות שינה בלילה באמצע השבוע", 3.0, 14.0, step=0.5, key="r_sleep_wd")
            st.slider("שעות שינה בלילה בסוף השבוע", 3.0, 14.0, step=0.5, key="r_sleep_we")
            st.slider("שעות ישיבה ביום (בלי שינה)", 0.0, 21.0, step=0.5, key="r_sit")
        nav(3, "הצגת התוצאה שלי")
        return

    # ----- שלב 4: התוצאה, מתוך כל התשובות
    model = load_model()
    X_train = load_split()[0]
    cap = X_train.select_dtypes("number").max()  # לא חוזים מחוץ לטווח שהמודל ראה
    uses = state["r_uses"] == "כן"  # מי שענה "לא" מקבל 0 בכל המינונים, גם אם מילא אותם קודם
    vitd = state["r_vitd_iu"] / IU_PER_MCG if state["r_unit"] == "IU" else state["r_vitd_mcg"]
    vitd, vitc, mag, iron, zinc, b12, calcium = [
        v if uses else 0 for v in (vitd, *(state[d[0]] for d in DOSES))]
    kinds = state["r_kinds"] if uses else []
    n_supp = state["r_n"] if uses else 0
    sleep_wd, race = state["r_sleep_wd"], state["r_race"]
    person = {
        "cycle": "2021-2023", "age_years": state["r_age"], "sex": state["r_sex"], "exam_season": state["r_season"],
        "bmi": state["r_weight"] / (state["r_height"] / 100) ** 2,
        "takes_supplement": int(n_supp > 0), "n_supplements": n_supp,
        "supp_vitd_mcg": vitd, "supp_vitc_mg": vitc, "supp_magnesium_mg": mag, "supp_iron_mg": iron,
        "supp_zinc_mg": zinc, "supp_b12_mcg": b12, "supp_calcium_mg": calcium,
        "takes_creatine": int("קריאטין" in kinds), "takes_probiotic": int("פרוביוטיקה" in kinds),
        "takes_fish_oil": int("שמן דגים" in kinds), "takes_multivitamin": int("מולטי-ויטמין" in kinds),
        "takes_protein_powder": int("אבקת חלבון" in kinds),
        "sleep_weekday_h": sleep_wd, "sleep_weekend_h": state["r_sleep_we"],
        "sedentary_min": min(state["r_sit"] * 60, (24 - sleep_wd) * 60),  # כמו בניקוי: שינה + ישיבה עד 24 שעות
    }
    clipped = [FEATURE_HE[k] for k, v in person.items() if k in cap and v > cap[k]]
    person = {k: (min(v, cap[k]) if k in cap else v) for k, v in person.items()}
    if clipped:
        st.caption("ערכים מעל הטווח שהמודל ראה הוקטנו לערך הגבוה בנתונים: " + ", ".join(clipped) + ".")

    score = predict(model, person, race)
    table = test_score_table()
    row = table[(table.lo < score) & (score <= table.hi)]
    row = row.iloc[0] if not row.empty else table.iloc[0 if score <= 0.5 else -1]
    recommend = score >= THRESHOLD

    n, hi, pct = int(row["size"]), row.hi * 100, row["mean"] * 100
    lo = max(row.lo, 0) * 100  # pd.cut מתחיל את הטווח הראשון קצת מתחת ל-0, ובלי זה מוצג "-0"
    tone = "systemOrange" if recommend else "systemGreen"  # כתום ולא אדום: זו המלצה להיבדק, לא אבחנה
    st.markdown(f'<div class="gauge tone-{tone}" style="--p:{score * 100:.0f}%"><div class="in"><div class="num">{score * 100:.0f}'
                '</div><div class="cap">ציון סיכון מתוך 100</div></div></div>'
                f'<div class="verdict">{"כדאי לבדוק ויטמין D בבדיקת דם" if recommend else "הסיכון לרמה נמוכה נמוך יחסית"}</div>'
                f'<div class="verdict-sub">ל-{pct:.0f}% מהאנשים עם ציון {lo:.0f} עד {hi:.0f} באמת היה ויטמין D נמוך. '
                'בכלל הנתונים: 24%.</div>', unsafe_allow_html=True)
    if not recommend:
        st.caption("המודל מפספס בערך 1 מכל 5 אנשים עם רמה נמוכה. אם יש תסמינים או המלצה של רופא, כדאי להיבדק בכל מקרה.")

    contrib = contributions(model, person, race)
    contrib = contrib[contrib.abs() > 0.05]
    up = contrib[contrib > 0].sort_values(ascending=False).head(3)
    down = contrib[contrib < 0].sort_values().head(3)
    with st.expander("מה השפיע על הציון שלך?"):
        st.markdown("**מעלה את הציון** (לעומת האדם הממוצע בנתונים)")
        st.markdown("\n".join(f"- {x}" for x in up.index) or "שום דבר בולט.")
        st.markdown("**מוריד את הציון**")
        st.markdown("\n".join(f"- {x}" for x in down.index) or "שום דבר בולט.")
        st.caption("זה קשר סטטיסטי, לא סיבה ותוצאה. למשל, אצל מי שלוקחים ויטמין D מתוסף הרמה בדם גבוהה בממוצע, "
                   "אבל זה לא אומר כמה כדאי לך לקחת.")
    with st.expander("עד כמה אפשר לסמוך על זה?"):
        st.markdown(
            "- הציון הוא לא אחוז סיכוי. הוא גבוה מהסיכוי האמיתי, כי המודל אומן לשים לב יותר לאנשים עם רמה נמוכה.\n"
            "- הדרך היחידה לדעת מה הרמה שלך היא בדיקת דם.\n"
            f"- הציון נבדק על 1,894 אנשים שהמודל לא ראה. {n} מהם קיבלו ציון בטווח שלך.\n"
            "- המודל מצא 79% מבעלי ויטמין D נמוך. בערך חצי ממי שהוא ממליץ להם להיבדק לא היו צריכים.\n"
            "- המודל למד מאמריקאים (NHANES). בישראל חוסר נפוץ יותר (בכללית 2009: 46.5% מהיהודים ו-76.7% "
            "מהערבים היו מתחת ל-50 nmol/L), ולכן ייתכן שהוא ממעיט בסיכון.\n"
            "- אין כאן הוראות מינון. לפני שמתחילים או מפסיקים תוסף כדאי להתייעץ עם רופא, רוקח או דיאטנית.")
    st.button("שינוי התשובות", key="edit_answers", width="stretch", on_click=go, args=(1,))
