"""תצוגת "הלוח שלי": בונה לוח יומי לנטילת תוספים לפי שעות היום של המשתמש.

הכללים מגיעים מ-data/timing_rules.csv:
- מתי לקחת (best_time) ← תורגם כאן לרשימת "עוגנים" לכל תוסף (ארוחת בוקר, ארוחה גדולה, לפני השינה...),
  לפי סדר עדיפות. אם העוגן הראשון מתנגש עם תוסף שצריך הפרדה ממנו, עוברים לעוגן הבא.
- doses_per_day ← כמה מנות ביום (3 תוספים לוקחים פעמיים ביום).
- separate_from ← זוגות שצריך הפרדה ביניהם, בשני הכיוונים, בדקות.
- avoid_food_drinks, drug_interactions, caution, confidence ← הערות למשתמש.

הלוח עוזר לתזמן, ולא קובע מינון. אין כאן הוראות מינון אישיות.
"""
from datetime import time
from itertools import product

import altair as alt
import pandas as pd
import streamlit as st

# ----------------------------------------------------------------- עוגנים ביום
ANCHOR_HE = {
    "before_bf": "לפני ארוחת הבוקר (30–60 דקות)",
    "bf": "עם ארוחת הבוקר",
    "pre_bf": "לפני ארוחת הבוקר",
    "lunch": "עם ארוחת הצהריים",
    "pre_lunch": "לפני ארוחת הצהריים",
    "dinner": "עם ארוחת הערב",
    "pre_dinner": "לפני ארוחת הערב",
    "big": "עם הארוחה הגדולה",
    "between": "בין הצהריים לערב, בלי ארוחה",
    "bed60": "כשעה לפני השינה",
    "bed45": "30–60 דקות לפני השינה",
    "workout": "אחרי האימון",
}

# לכל תוסף (לפי id בטבלה): רשימה של מנות, ולכל מנה רשימת עוגנים לפי סדר עדיפות.
# תורגם מהעמודות best_time ו-with_food. כשהכלל אומר "לא משנה", בחרנו את ארוחת הבוקר כי קל לזכור.
PLAN = {
    1: [["big", "lunch", "dinner", "bf"]],                 # D3: ארוחה גדולה עם שומן
    2: [["bf", "lunch"]],                                  # B12: בוקר
    3: [["bf", "lunch", "dinner"]],                        # C: עם הברזל אם יש, אחרת לא משנה
    4: [["bf", "lunch", "dinner"]],                        # מולטי-ויטמין: בוקר עם ארוחה
    5: [["bf", "lunch"]],
    6: [["bf", "lunch"]],
    7: [["bf", "lunch"]],
    8: [["big", "lunch", "dinner", "bf"]],                 # E
    9: [["big", "lunch", "dinner", "bf"]],                 # A
    10: [["big", "lunch", "dinner", "bf"]],                # K2
    11: [["bf", "lunch"]],
    12: [["before_bf", "between", "bed60"]],               # ברזל: בטן ריקה
    13: [["bed60", "dinner", "lunch"]],                    # מגנזיום: ערב לפני השינה
    14: [["lunch", "dinner", "bf"]],                       # סידן: צהריים או ערב עם ארוחה
    15: [["between", "dinner", "bed60", "lunch"]],         # אבץ: ערב או בין ארוחות
    16: [["bf", "lunch"]],
    17: [["bf", "lunch", "dinner"]],
    18: [["bf", "lunch"]],
    19: [["lunch", "bf", "dinner"]],
    20: [["big", "lunch", "dinner", "bf"]],                # אומגה 3
    21: [["big", "lunch", "dinner", "bf"]],
    22: [["bf", "lunch"]],                                 # פרוביוטיקה
    23: [["pre_lunch", "pre_dinner", "pre_bf"]],           # פסיליום: לפני ארוחה
    24: [["big", "lunch", "dinner", "bf"]],                # כורכום: עם שומן
    25: [["bed60", "dinner"]],                             # אשווגנדה: ערב
    26: [["pre_lunch", "pre_bf", "pre_dinner"]],           # ג'ינג'ר: לפני ארוחה
    27: [["lunch", "dinner", "bf"]],
    28: [["bf"]],                                          # ג'ינסנג: בוקר בלבד
    29: [["bf", "lunch"], ["dinner", "bed60"]],            # אכינצאה: פעמיים ביום
    30: [["bf", "lunch"], ["dinner", "bed60"]],            # סמבוק: פעמיים ביום
    31: [["bf", "lunch"]],
    32: [["bf", "lunch"], ["dinner", "bed60"]],            # גינקו: בוקר וערב
    33: [["workout", "bf"]],
    34: [["bf", "lunch"]],                                 # Q10: לא בערב
    35: [["bed45"]],                                       # מלטונין
    36: [["lunch", "bf", "dinner"]],
    37: [["workout", "bf", "lunch"]],                      # קריאטין
    38: [["workout", "between"]],                          # אבקת חלבון
    39: [["bed60", "bf"]],                                 # L-תיאנין
    40: [["bf", "dinner"]],                                # ויטמינים להריון
}

# שמות ב-separate_from שכתובים אחרת מהשם בעמודה supplement_he
ALIAS = {"סיבים (פסיליום)": "סיבים תזונתיים (פסיליום)"}
# שמות ב-separate_from שהם תרופות ולא תוספים: מוצגים כהערה בלבד
NOT_SUPPLEMENTS = {"אנטיביוטיקה", "נוגדי חומצה (אנטאצידים)"}
IRON_ID, VITC_ID = 12, 3


def fmt(m: float) -> str:
    m = int(round(m)) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def to_min(t: time) -> int:
    return t.hour * 60 + t.minute


def parse_pairs(rules: pd.DataFrame) -> list[tuple[str, str, int]]:
    """כל זוגות ההפרדה מהטבלה, בשמות של supplement_he. בודק שכל שם קיים בטבלה או ידוע כתרופה."""
    names = set(rules.supplement_he)
    pairs = []
    for _, r in rules[rules.separate_from.notna()].iterrows():
        for part in str(r.separate_from).split(";"):
            other, minutes = part.strip().rsplit(":", 1)
            other = ALIAS.get(other.strip(), other.strip())
            if other in NOT_SUPPLEMENTS:
                continue
            assert other in names, f"שם לא מוכר ב-separate_from: {other}"
            pairs.append((r.supplement_he, other, int(minutes)))
    return pairs


def anchors(day: dict) -> dict:
    """זמן בדקות לכל עוגן. הכול נמדד מתחילת היום, כך ששינה אחרי חצות היא מעל 1440."""
    a = {
        "bf": day["bf"], "lunch": day["lunch"], "dinner": day["dinner"],
        "before_bf": day["bf"] - 45, "pre_bf": day["bf"] - 30,
        "pre_lunch": day["lunch"] - 30, "pre_dinner": day["dinner"] - 30,
        "big": day[day["big"]], "between": (day["lunch"] + day["dinner"]) / 2,
        "bed60": day["sleep"] - 60, "bed45": day["sleep"] - 45,
    }
    if day["workout"] is not None:
        a["workout"] = day["workout"]
    return {k: min(max(v, day["wake"]), day["sleep"]) for k, v in a.items()}


def build_schedule(rules: pd.DataFrame, chosen: list[str], day: dict):
    """מחזיר (טבלת לוח, הערות).

    לתוספים שצריכים הפרדה זה מזה (בדרך כלל עד 7: ברזל, סידן, אבץ, מגנזיום, מולטי-ויטמין, ויטמינים להריון,
    פסיליום) בודקים את כל הצירופים של העוגנים שלהם, ובוחרים את הצירוף עם הכי מעט הפרות של כלל ההפרדה,
    ובשוויון את זה שהכי קרוב לעוגנים המועדפים. כל שאר התוספים מקבלים את העוגן הראשון שלהם.
    """
    by_name = rules.set_index("supplement_he")
    need = {}  # (a, b) -> דקות, בשני הכיוונים
    for a, b, m in parse_pairs(rules):
        if a in chosen and b in chosen:
            need[(a, b)] = max(m, need.get((a, b), 0))
            need[(b, a)] = need[(a, b)]
    constrained = {a for a, _ in need}
    anc = anchors(day)

    # כל מנה של כל תוסף = משבצת עם רשימת עוגנים אפשריים
    slots = []
    for s in sorted(chosen, key=lambda s: by_name.loc[s, "id"]):
        plan = PLAN[int(by_name.loc[s, "id"])]
        for i, cands in enumerate(plan):
            slots.append({"name": s, "dose": i + 1, "doses": len(plan),
                          "cands": [c for c in cands if c in anc] or ["bf"]})
    hard = [x for x in slots if x["name"] in constrained]
    easy = [x for x in slots if x["name"] not in constrained]

    def violations(picks):
        bad = []
        for i, (x, ci) in enumerate(zip(hard, picks)):
            for y, cj in zip(hard[i + 1:], picks[i + 1:]):
                m = need.get((x["name"], y["name"]))
                if m and abs(anc[x["cands"][ci]] - anc[y["cands"][cj]]) < m:
                    bad.append((x["name"], y["name"]))
        return bad

    best = min(product(*[range(len(x["cands"])) for x in hard]),
               key=lambda p: (len(violations(p)), sum(p)), default=())
    for x, ci in zip(hard, best):
        x["anchor"] = x["cands"][ci]
    for x in easy:
        x["anchor"] = x["cands"][0]
    iron = rules.loc[rules.id == IRON_ID, "supplement_he"].iloc[0]
    for x in easy:  # ויטמין C: "בבוקר יחד עם הברזל"
        if by_name.loc[x["name"], "id"] == VITC_ID and iron in chosen:
            x["anchor"] = next(h["anchor"] for h in hard + easy if h["name"] == iron)
    placed = hard + easy
    for x in placed:
        x["time"] = anc[x["anchor"]]

    notes = []
    for a, b in violations(best):
        notes.append(("error", f"לא נמצאה שעה שמפרידה בין **{a}** ל**{b}** לפחות {need[(a, b)] // 60} שעות. "
                               "כדאי להזיז ארוחה, לוותר על אחד מהם, או לבדוק עם רוקח או דיאטנית."))
    for x in hard:
        if x["anchor"] != x["cands"][0]:
            notes.append(("warning", f"**{x['name']}** הוזז מ{ANCHOR_HE[x['cands'][0]]} ל{ANCHOR_HE[x['anchor']]} "
                                     f"({fmt(x['time'])}), כדי לשמור הפרדה מתוסף אחר."))
    kept = []
    for (a, b), m in need.items():
        if a < b:
            gap = min(abs(x["time"] - y["time"]) for x in placed if x["name"] == a
                      for y in placed if y["name"] == b)
            if gap >= m:
                kept.append(f"- {a} ו{b}: {round(gap / 15) / 4:g} שעות ביניהם (הכלל: לפחות {m // 60})")
    if kept:
        notes.append(("success", "**הפרדות שנשמרו:**\n" + "\n".join(kept)))

    rows = []
    for p in sorted(placed, key=lambda p: p["time"]):
        r = by_name.loc[p["name"]]
        name = p["name"] if p["doses"] == 1 else f"{p['name']} (מנה {p['dose']} מתוך {p['doses']})"
        rows.append({"שעה": fmt(p["time"]), "minutes": p["time"], "תוסף": name, "supplement": p["name"],
                     "מתי": ANCHOR_HE[p["anchor"]], "אוכל": r.with_food, "הכלל בטבלה": r.best_time,
                     "רמת ביטחון": r.confidence})
    return pd.DataFrame(rows), notes


def timeline_chart(table: pd.DataFrame, day: dict) -> alt.Chart:
    meals = pd.DataFrame({
        "h": [day["wake"] / 60, day["bf"] / 60, day["lunch"] / 60, day["dinner"] / 60, day["sleep"] / 60],
        "label": ["wake", "breakfast", "lunch", "dinner", "sleep"],
    })
    if day["workout"] is not None:
        meals.loc[len(meals)] = [day["workout"] / 60, "workout"]
    t = table.assign(h=table.minutes / 60)
    x = alt.X("h:Q", title=None, scale=alt.Scale(domain=[day["wake"] / 60 - 0.5, day["sleep"] / 60 + 0.5]),
              axis=alt.Axis(labelExpr="floor(datum.value) % 24 + ':00'", tickMinStep=1, grid=False))
    rules_ = alt.Chart(meals).mark_rule(color="#9aa5ad", strokeDash=[4, 3]).encode(x=x)
    text = alt.Chart(meals).mark_text(dy=-6, color="#5c666d", fontSize=11, baseline="bottom").encode(
        x=x, y=alt.value(0), text="label")
    dots = alt.Chart(t).mark_circle(size=180, color="#2f6f8f", opacity=0.9).encode(
        x=x, y=alt.Y("תוסף:N", title=None, sort=alt.SortField("minutes")),
        tooltip=["שעה", "תוסף", "מתי", "אוכל"])
    return (rules_ + text + dots).properties(height=max(140, 34 * len(t) + 30))


def show_schedule_view(rules: pd.DataFrame):
    with st.sidebar:
        st.header("השעות שלך")
        wake = st.time_input("קמה/קם", time(7, 0), step=900)
        bf = st.time_input("ארוחת בוקר", time(7, 30), step=900)
        lunch = st.time_input("ארוחת צהריים", time(13, 0), step=900)
        dinner = st.time_input("ארוחת ערב", time(19, 30), step=900)
        sleep = st.time_input("הולכת/הולך לישון", time(23, 0), step=900)
        big = st.radio("הארוחה הגדולה (עם הכי הרבה שומן)", ["lunch", "dinner"], horizontal=True,
                       format_func={"lunch": "צהריים", "dinner": "ערב"}.get)
        has_workout = st.toggle("יש אימון היום")
        workout = st.time_input("סוף האימון", time(18, 0), step=900) if has_workout else None
        st.caption("השעות נשמרות רק בזמן שהדף פתוח.")

    w = to_min(wake)

    def rel(t):  # שעות אחרי חצות נספרות כהמשך של אותו יום
        m = to_min(t)
        return m + 1440 if m < w else m

    day = {"wake": w, "bf": rel(bf), "lunch": rel(lunch), "dinner": rel(dinner), "sleep": rel(sleep),
           "big": big, "workout": rel(workout) if workout else None}

    st.subheader("הלוח שלי: מתי לקחת כל תוסף")
    st.caption("בוחרים את התוספים שלוקחים, והלוח נבנה לפי השעות שלך בצד ולפי כללי התזמון של 40 התוספים "
               "בטבלה שלנו. הלוח מתזמן בלבד, ולא אומר כמה לקחת.")
    if not (w < day["bf"] < day["lunch"] < day["dinner"] < day["sleep"]):
        st.warning("סדר השעות לא הגיוני: צריך לקום, ואז ארוחת בוקר, צהריים, ערב ושינה, בסדר הזה.")
        st.stop()

    cats = sorted(rules.category.unique())
    options = [s for c in cats for s in rules[rules.category == c].sort_values("id").supplement_he]
    chosen = st.multiselect("התוספים שלי", options, default=["ויטמין D3", "ברזל", "סידן", "מגנזיום"],
                            placeholder="בחרו תוספים מהרשימה")
    if not chosen:
        st.info("בחרו תוסף אחד או יותר, והלוח ייבנה כאן.")
        return

    table, notes = build_schedule(rules, chosen, day)
    sel = rules[rules.supplement_he.isin(chosen)]

    k1, k2, k3 = st.columns(3)
    k1.metric("תוספים", len(chosen))
    k2.metric("זמני נטילה ביום", table["שעה"].nunique())
    k3.metric("הפרדות שנשמרו", sum(t.count("\n- ") for lvl, t in notes if lvl == "success"))

    st.altair_chart(timeline_chart(table, day), width="stretch",
                    alt="ציר זמן של היום: נקודה לכל תוסף בשעה שבה לוקחים אותו, וקווים לארוחות ולשינה")
    st.dataframe(table[["שעה", "תוסף", "מתי", "אוכל", "רמת ביטחון"]], hide_index=True,
                 width="stretch", alt="הלוח היומי: שעה, תוסף, ומתי ביחס לארוחות")
    st.download_button("הורדת הלוח (CSV)", table.drop(columns=["minutes", "supplement"])
                       .to_csv(index=False).encode("utf-8-sig"), "my_supplement_schedule.csv", "text/csv")

    # ----- הערות
    st.markdown("#### למה הלוח נראה כך")
    shown = False
    for lvl, text in notes:
        getattr(st, lvl)(text)
        shown = True
    if not shown:
        st.caption("אין בין התוספים שבחרת זוג שצריך הפרדה.")

    food = sel[sel.avoid_food_drinks.notna()]
    if len(food):
        st.markdown("#### ממה להרחיק")
        for _, r in food.iterrows():
            gap = f" לפחות {int(r.food_drinks_gap_minutes)} דקות" if pd.notna(r.food_drinks_gap_minutes) else ""
            st.markdown(f"- **{r.supplement_he}**: להרחיק{gap} מ{r.avoid_food_drinks}.")

    drugs = sel[sel.drug_interactions.notna()]
    if len(drugs):
        with st.expander(f"תרופות: {len(drugs)} מהתוספים שבחרת מתנגשים עם תרופות מסוימות"):
            for _, r in drugs.sort_values("severity").iterrows():
                gap = f" ({r.drug_gap})" if pd.notna(r.drug_gap) else ""
                st.markdown(f"- **{r.supplement_he}** · חומרה: {r.severity}. {r.drug_interactions}{gap}")
            st.caption("מי שנוטל/ת תרופה קבועה צריך/ה לבדוק את התזמון עם רוקח/ת.")

    weak = sel[sel.confidence == "מקובל"]
    if len(weak):
        st.caption("רמת ביטחון \"מקובל\" ל: " + ", ".join(weak.supplement_he)
                   + ". הכלל שלהם מבוסס על נוהג מקובל ולא על מקור רשמי.")
    with st.expander("מקורות לכללים של התוספים שבחרת"):
        st.dataframe(sel[["supplement_he", "best_time", "confidence", "source_main"]], hide_index=True,
                     column_config={"supplement_he": "תוסף", "best_time": "מתי לפי הטבלה",
                                    "confidence": "רמת ביטחון", "source_main": "מקור"})
    st.warning("הלוח הוא כלי עזר לתזמון ולא ייעוץ רפואי. הוא לא קובע מינון. לפני שמתחילים תוסף, "
               "ובמיוחד עם תרופות, הריון או מחלה כרונית, כדאי להתייעץ עם רופא, רוקח או דיאטנית.")
