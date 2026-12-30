"""הנורה: האם ייתכן שחסר ויטמין D, ברזל או ויטמין C, כשהתוסף הזה לא בלוח של המשתמש.

שלושה מודלים של רגרסיה לוגיסטית, כולם אומנו על NHANES באותה דרך:
- ויטמין D: models/vitd_low_logreg.joblib (המודל של M3, model.ipynb).
- ברזל ו-ויטמין C: models/iron_low.joblib ו-models/vitc_low.joblib (scripts/train_deficiency_models.py,
  המספרים שלהם ב-docs/deficiency_models.json).

מה המודלים מקבלים: גיל, מין, גובה ומשקל (שאלה בפתיחה, נשמרים במכשיר), העונה לפי החודש של היום,
והתוספים שבלוח. מה שהאפליקציה לא שואלת: מינון לא ידוע = המינון החציוני של מי שלוקח את התוסף ב-train,
זמן ישיבה = החציון ב-train, שעות שינה = מהשינה עד הקימה, מוצא = ממוצע משוקלל לפי ה-train (כמו בטופס ויטמין D).
הנורה נדלקת כשהציון 0.5 ומעלה (הסף שבו נבדקו המודלים) והתוסף לא בלוח. זו המלצה להיבדק, לא אבחנה.
"""
import json
from datetime import date
from functools import cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

import risk_view
import ui
from nav import go_to, title

ROOT = Path(__file__).resolve().parent
THRESHOLD = 0.5
ABOUT = ("s_age", "s_sex", "s_height", "s_weight")
LIMITS = {"s_age": (18, 80), "s_height": (120, 220), "s_weight": (35, 250)}  # גיל: הטווח שהמודלים ראו

NUTRIENTS = {  # מפתח: שם, התוסף בטבלת התזמון ובטבלת המחקר, המודל, הבדיקה והסף
    "vitd": {"name": "ויטמין D", "supp": "ויטמין D3", "model": "vitd_low_logreg",
             "test": "בדיקת דם של ויטמין D (25(OH)D)", "cutoff": "מתחת ל-50 nmol/L"},
    "iron": {"name": "ברזל", "supp": "ברזל", "model": "iron_low",
             "test": "בדיקת דם של פריטין (מאגרי הברזל בגוף)", "cutoff": "פריטין מתחת ל-15 ng/mL"},
    "vitc": {"name": "ויטמין C", "supp": "ויטמין C", "model": "vitc_low",
             "test": "בדיקת דם של ויטמין C", "cutoff": "מתחת ל-11.4 µmol/L"},
}
DOSE = {"ויטמין D3": "supp_vitd_mcg", "ויטמין C": "supp_vitc_mg", "מגנזיום": "supp_magnesium_mg", "ברזל": "supp_iron_mg",
        "אבץ": "supp_zinc_mg", "ויטמין B12": "supp_b12_mcg", "סידן": "supp_calcium_mg"}
KIND = {"קריאטין": "takes_creatine", "פרוביוטיקה": "takes_probiotic", "אומגה 3 (שמן דגים)": "takes_fish_oil",
        "מולטי-ויטמין": "takes_multivitamin", "ויטמינים להריון": "takes_multivitamin", "אבקת חלבון": "takes_protein_powder"}
HIDDEN = ("cycle", "race_ethnicity", "sedentary_min", "sleep_weekend_h")  # לא שאלנו עליהם, ולכן לא מוצגים כסיבה
CAUSES = ("גורמים לחוסר", "מי בסיכון לחוסר")
SIGNS = ("חוסר", "חסר")
STEPS = ("צעד ראשון", "מה משפר ספיגה")


@st.cache_resource
def models() -> dict:
    return {k: joblib.load(ROOT / "models" / f"{v['model']}.joblib") for k, v in NUTRIENTS.items()}


@cache
def report() -> dict:
    """מה שנשמר באימון: ציונים לפי טווח ב-test, מוצא ב-train, הממוצע ב-train. ויטמין D מחושב כמו במסך שלו."""
    out = json.loads((ROOT / "docs" / "deficiency_models.json").read_text(encoding="utf-8"))
    rep = {"iron": out["iron_low"], "vitc": out["vitc_low"]}
    X_train, X_test, _, y_test = risk_view.load_split()
    prep = models()["vitd"].named_steps["prep"]
    bins = risk_view.test_score_table()
    rep["vitd"] = {
        "n_test": len(X_test), "pct_low_all": round(float(y_test.mean() * 100), 1), "test": {"recall": 0.794},
        "score_bins": [{"lo": max(float(r.lo), 0.0), "hi": float(r.hi), "n": int(r["size"]), "pct_low": round(float(r["mean"]) * 100, 1)}
                       for _, r in bins.iterrows()],
        "race_share": X_train.race_ethnicity.value_counts(normalize=True).to_dict(),
        "train_mean": dict(zip(prep.get_feature_names_out(), prep.transform(X_train).mean(axis=0))),
    }
    return rep


@cache
def typical() -> dict:
    """מה ממלאים כשלא שאלנו: חציונים מה-train של ויטמין D (אותם אנשים, מנוקים באותה דרך)."""
    X_train = risk_view.load_split()[0]
    return {"cap": X_train.select_dtypes("number").max().to_dict(),
            "sedentary": float(X_train.sedentary_min.median()),
            "dose": {c: float(X_train.loc[X_train[c] > 0, c].median()) for c in DOSE.values()}}


@cache
def research() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data" / "supplement_research.csv", encoding="utf-8-sig")


def about_ready(state=None) -> bool:
    state = st.session_state if state is None else state
    return all(state.get(k) is not None for k in ABOUT)


def sleep_hours(state) -> float:
    wake, sleep = state["s_wake"], state["s_sleep"]
    gap = ((wake.hour * 60 + wake.minute) - (sleep.hour * 60 + sleep.minute)) % 1440
    return float(min(max(gap / 60, 3), 14))  # 3 עד 14, כמו קודי השינה בסקר


def person(state=None) -> dict:
    """התכונות של המשתמש, באותם שמות כמו בנתונים."""
    state = st.session_state if state is None else state
    chosen, t = state.get("s_chosen", []), typical()
    sleep = sleep_hours(state)
    p = {
        "cycle": "2021-2023", "age_years": state["s_age"], "sex": state["s_sex"],
        "exam_season": "Nov-Apr" if date.today().month in (11, 12, 1, 2, 3, 4) else "May-Oct",
        "bmi": state["s_weight"] / (state["s_height"] / 100) ** 2,
        "takes_supplement": int(bool(chosen)), "n_supplements": len(chosen),
        **{col: (t["dose"][col] if supp in chosen else 0.0) for supp, col in DOSE.items()},
        **{col: 0 for col in KIND.values()},
        "sleep_weekday_h": sleep, "sleep_weekend_h": sleep,
        "sedentary_min": min(t["sedentary"], (24 - sleep) * 60),
    }
    for supp, col in KIND.items():
        p[col] = max(p[col], int(supp in chosen))
    return {k: (min(v, t["cap"][k]) if k in t["cap"] else v) for k, v in p.items()}


def score(key: str, p: dict) -> float:
    """הציון (0 עד 1), ממוצע על קבוצות המוצא לפי החלק שלהן ב-train."""
    model, shares = models()[key], report()[key]["race_share"]
    rows = pd.DataFrame([{**p, "race_ethnicity": r} for r in shares])[list(model.feature_names_in_)]
    return float(np.dot(model.predict_proba(rows)[:, 1], list(shares.values())))


def score_bin(key: str, s: float) -> dict:
    bins = report()[key]["score_bins"]
    return next((b for b in bins if b["lo"] < s <= b["hi"]), bins[0] if s <= 0.5 else bins[-1])


def reasons(key: str, p: dict, chosen: list) -> list[str]:
    """עד 3 דברים שהכי מעלים את הציון, לעומת האדם הממוצע ב-train (מקדם × המרחק מהממוצע)."""
    model = models()[key]
    prep, clf = model.named_steps["prep"], model.named_steps["clf"]
    user = pd.DataFrame([{**p, "race_ethnicity": next(iter(report()[key]["race_share"]))}])[list(model.feature_names_in_)]
    mean = report()[key]["train_mean"]
    names = prep.get_feature_names_out()
    diff = (prep.transform(user).ravel() - np.array([mean[n] for n in names])) * clf.coef_.ravel()
    by = {}
    for name, d in zip(names, diff):
        col = name.split("__", 1)[1]
        base = next((c for c in risk_view.FEATURE_HE if col == c or col.startswith(c + "_")), None)
        if base and base not in HIDDEN:
            by[base] = by.get(base, 0) + d
    top = [c for c, d in sorted(by.items(), key=lambda x: -x[1]) if d > 0.05][:3]
    return [label(c, p, chosen) for c in top]


def label(col: str, p: dict, chosen: list) -> str:
    if col.startswith("supp_"):  # המינון לא נשאל, ולכן לא מציגים מספר
        supp = next(s for s, c in DOSE.items() if c == col)
        return f"לוקח/ת {supp}" if supp in chosen else f"לא לוקח/ת {risk_view.FEATURE_HE[col]}"
    if col == "sleep_weekday_h":
        return f"שעות שינה: {p[col]:g}"
    return risk_view.label(col, p)


def check(state=None) -> list[dict]:
    """לכל אחד משלושת הרכיבים: הציון, האם התוסף בלוח, והאם הנורה דולקת. ריק אם לא ענו על 'קצת עליך'."""
    state = st.session_state if state is None else state
    if not about_ready(state):
        return []
    p, chosen = person(state), state.get("s_chosen", [])
    out = []
    for key, n in NUTRIENTS.items():
        s = score(key, p)
        covered = n["supp"] in chosen
        out.append({"key": key, "score": s, "covered": covered, "lit": s >= THRESHOLD and not covered})
    return out


# ================================================================= מסכים
def about_fields():
    """ארבע השאלות. מופיעות במסכי הפתיחה וב'השעות שלי'."""
    a, b = st.columns(2)
    a.number_input("גיל", *LIMITS["s_age"], key="s_age", placeholder="18 עד 80", help="המודלים למדו על גילאי 18 עד 80.")
    b.radio("מין", ["female", "male"], key="s_sex", horizontal=True, format_func={"female": "אישה", "male": "גבר"}.get)
    a.number_input("גובה (ס\"מ)", *LIMITS["s_height"], key="s_height", placeholder="למשל 170")
    b.number_input("משקל (ק\"ג)", *LIMITS["s_weight"], key="s_weight", placeholder="למשל 65")


def setup():
    for k in ABOUT:
        st.session_state.setdefault(k, None)


def today_card():
    """במסך 'היום': נורה לכל רכיב שייתכן שחסר ולא בלוח. אם לא ענו על 'קצת עליך', הזמנה לענות."""
    setup()
    if not about_ready():
        with ui.section("deficiency"):
            ui.row("האם ייתכן שחסר לך ויטמין?", "4 שאלות קצרות, ב\"השעות שלי\"", icon_name="bulb",
                   key="def_about", on_click=go_to, args=("profile",))
        return
    lit = [r for r in check() if r["lit"]]
    if lit:
        with ui.section("deficiency"):
            for r in lit:
                n = NUTRIENTS[r["key"]]
                ui.row(f"ייתכן שחסר לך {n['name']}", f"{n['supp']} לא בלוח שלך · למה ומה אפשר לעשות", icon_name="bulb",
                       tone="warn", key=f"def_{r['key']}", on_click=go_to, args=("home", f"def_{r['key']}"))


def facts(supp: str, topics: tuple) -> str:
    rows = research()
    rows = rows[(rows.supplement_he == supp) & rows.topic.isin(topics)]
    return "\n".join(f"- {r.fact_he} ([{r.source.split(' — ')[0]}]({r.url}))" for r in rows.itertuples())


def show_detail(key: str):
    setup()
    n, rep = NUTRIENTS[key], report()[key]
    title(f"{n['name']}: כדאי לבדוק?", back_to="home")
    if not about_ready():
        st.info("כדי לבדוק צריך לענות על 4 שאלות קצרות.")
        about_fields()
        return
    chosen = st.session_state["s_chosen"]
    p = person()
    s = score(key, p)
    b = score_bin(key, s)
    lit = s >= THRESHOLD
    tone = "systemOrange" if lit else "systemGreen"  # כתום ולא אדום: המלצה להיבדק, לא אבחנה
    verdict = f"כדאי לבדוק {n['name']} בבדיקת דם" if lit else f"הסיכון לחוסר ב{n['name']} נמוך יחסית"
    st.markdown(f'<div class="gauge tone-{tone}" style="--p:{s * 100:.0f}%"><div class="in"><div class="num">{s * 100:.0f}'
                '</div><div class="cap">ציון מתוך 100</div></div></div>'
                f'<div class="verdict">{verdict}</div>'
                f'<div class="verdict-sub">ל-{b["pct_low"]:g}% מהאנשים עם ציון {b["lo"] * 100:.0f} עד {b["hi"] * 100:.0f} '
                f"באמת היה חוסר ({n['cutoff']}). בכלל הנתונים: {rep['pct_low_all']:g}%.</div>", unsafe_allow_html=True)
    if n["supp"] in chosen:
        st.caption(f"{n['supp']} כבר בלוח שלך, ולכן הנורה לא נדלקת.")

    why = reasons(key, p, chosen)
    with st.expander("למה הנורה דלקה?" if lit else "מה השפיע על הציון?", expanded=lit):
        st.markdown(f"{n['supp']} {'לא ' if n['supp'] not in chosen else ''}בלוח שלך, והציון שלך {s * 100:.0f} מתוך 100 "
                    f"(הנורה נדלקת מ-50)." + ("\n\n**מה הכי העלה את הציון** (לעומת האדם הממוצע בנתונים):\n"
                                              + "\n".join(f"- {x}" for x in why) if why else ""))
        st.caption("זה קשר סטטיסטי, לא סיבה ותוצאה.")
    with st.expander(f"מה גורם לחוסר ב{n['name']}?"):
        st.markdown(facts(n["supp"], CAUSES))
        signs = facts(n["supp"], SIGNS)
        if signs:
            st.markdown("**מה חוסר עלול לגרום**\n" + signs)
    with st.expander("מה אפשר לעשות?", expanded=lit):
        st.markdown(f"- **להיבדק:** {n['test']}. רק בדיקת דם אומרת מה הרמה שלך.\n"
                    "- **להתייעץ עם רופא או דיאטנית** לפני שמתחילים תוסף, ובמיוחד עם תרופות, הריון או מחלה כרונית. "
                    "האפליקציה לא קובעת מינון.\n" + facts(n["supp"], STEPS))
        st.button(f"אם הוחלט לקחת {n['supp']}: להוסיף ללוח", key=f"def_add_{key}", width="stretch",
                  on_click=go_to, args=("supps", "list"))
    with st.expander("עד כמה אפשר לסמוך על זה?"):
        st.markdown(
            f"- הציון נבדק על {rep['n_test']:,} אנשים שהמודל לא ראה. {b['n']} מהם קיבלו ציון בטווח שלך.\n"
            f"- המודל מצא כ-{rep['test']['recall'] * 100:.0f}% מבעלי החוסר, אבל רוב מי שהנורה דולקת אצלו "
            "לא היה בחוסר. לכן זו המלצה להיבדק, לא אבחנה.\n"
            "- מה שלא שאלנו (מינון, זמן ישיבה, מוצא) מולא בערך הטיפוסי בנתונים.\n"
            "- המודל למד מאמריקאים (NHANES), לא מישראלים.")
    if key == "vitd":
        st.button("לבדיקה המלאה של ויטמין D", key="def_to_vitd", type="tertiary", width="stretch",
                  on_click=go_to, args=("vitd",))
    st.caption("כלי לימודי, לא ייעוץ רפואי.")
