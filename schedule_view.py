"""תצוגת "הלוח שלי": בונה לוח יומי לנטילת תוספים לפי שעות היום של המשתמש.

הכללים מגיעים מ-data/timing_rules.csv:
- מתי לקחת (best_time) ← תורגם כאן לרשימת "עוגנים" לכל תוסף (ארוחת בוקר, ארוחה גדולה, לפני השינה...),
  לפי סדר עדיפות. אם העוגן הראשון מתנגש עם תוסף שצריך הפרדה ממנו, עוברים לעוגן הבא.
- doses_per_day ← כמה מנות ביום (3 תוספים לוקחים פעמיים ביום).
- separate_from ← זוגות שצריך הפרדה ביניהם, בשני הכיוונים, בדקות.
- avoid_food_drinks, drug_interactions, caution, confidence ← הערות למשתמש.

הלוח עוזר לתזמן, ולא קובע מינון. אין כאן הוראות מינון אישיות.
"""
import math
from datetime import date, datetime, time, timedelta
from html import escape
from itertools import product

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


REASONS = ["חוסר בבדיקת דם", "ביצועים", "שינה", "שמירה כללית"]  # לפי README, "מה האפליקציה תציג"
DEFAULTS = {
    "s_chosen": ["ויטמין D3", "ברזל", "סידן", "מגנזיום"],
    "s_wake": time(7, 0), "s_bf": time(7, 30), "s_lunch": time(13, 0), "s_dinner": time(19, 30),
    "s_sleep": time(23, 0), "s_big": "lunch", "s_has_workout": False, "s_workout": time(18, 0),
}


def next_card(row, left: int) -> str:
    """כרטיס "המנה הבאה" (העיצוב של אביטל). ה-CSS נמצא ב-app.py."""
    if row is None:
        return ('<div class="next-card"><div class="next-label">סיימת להיום</div>'
                '<div class="next-main"><span>כל המנות סומנו</span></div></div>')
    more = f" · נשארו {left} מנות" if left > 1 else " · המנה האחרונה להיום"
    return (f'<div class="next-card"><div class="next-label">המנה הבאה{more}</div>'
            f'<div class="next-main"><span>{escape(row["תוסף"])}</span><span class="next-time">{row["שעה"]}</span></div>'
            f'<div class="day-how">{escape(row["מתי"])} · אוכל: {escape(str(row["אוכל"]))}</div></div>')


def day_rows(table: pd.DataFrame, taken: list, next_dose, reasons: dict) -> str:
    """לוח הזמנים: שורה לכל מנה, עם המצב שלה (נלקח, הבא, בהמשך)."""
    out = []
    for _, d in table.iterrows():
        name = d["תוסף"]
        cls, state = (("is-done", "✓ נלקח") if name in taken else
                      ("is-next", "הבא") if name == next_dose else ("", "בהמשך"))
        reason = reasons.get(d["supplement"])
        how = escape(d["מתי"]) + (f" · סיבה: {escape(reason)}" if reason else "")
        out.append(f'<div class="day-row {cls}"><span class="day-time">{d["שעה"]}</span><span class="day-dot"></span>'
                   f'<span class="day-copy"><span class="day-name">{escape(name)}</span><br>'
                   f'<span class="day-how">{how}</span></span><span class="day-state">{state}</span></div>')
    return "".join(out)


def clock_svg(table: pd.DataFrame, day: dict, taken: list) -> str:
    """שעון של 24 שעות: חצות למעלה, עם כיוון השעון. קשת = שינה, קווים = ארוחות, עיגולים = זמני נטילה."""
    c = 170

    def xy(minutes, r):
        a = 2 * math.pi * (minutes % 1440) / 1440
        return c + r * math.sin(a), c - r * math.cos(a)

    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 340 340" width="340" height="340" '
         f'font-family="Arial, sans-serif" text-anchor="middle">',
         f'<circle cx="{c}" cy="{c}" r="105" fill="none" stroke="#E8ECE9" stroke-width="16"/>']
    span = (day["wake"] - day["sleep"]) % 1440
    if span:
        (x1, y1), (x2, y2) = xy(day["sleep"], 105), xy(day["wake"], 105)
        p.append(f'<path d="M {x1:.1f} {y1:.1f} A 105 105 0 {int(span > 720)} 1 {x2:.1f} {y2:.1f}" '
                 f'fill="none" stroke="#B9C9D6" stroke-width="16"/>')
    for h in (0, 6, 12, 18):
        x, y = xy(h * 60, 84)
        p.append(f'<text x="{x:.1f}" y="{y + 4:.1f}" font-size="12" fill="#5F6865">{h:02d}</text>')
    marks = [(day["bf"], "בוקר"), (day["lunch"], "צהריים"), (day["dinner"], "ערב")]
    if day["workout"] is not None:
        marks.append((day["workout"], "אימון"))
    for m, label in marks:
        (x1, y1), (x2, y2), (x, y) = xy(m, 97), xy(m, 113), xy(m, 60)
        p.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#5F6865" stroke-width="3"/>'
                 f'<text x="{x:.1f}" y="{y + 4:.1f}" font-size="12" fill="#5F6865">{label}</text>')
    for hour, doses in table.groupby("שעה", sort=False):
        m = doses.minutes.iloc[0]
        done = doses["תוסף"].isin(taken).all()
        (x, y), (tx, ty) = xy(m, 105), xy(m, 142)
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" fill="{"#FFFFFF" if done else "#147C70"}" '
                 f'stroke="#147C70" stroke-width="2"/>'
                 f'<text x="{x:.1f}" y="{y + 5:.1f}" font-size="14" font-weight="700" '
                 f'fill="{"#147C70" if done else "#FFFFFF"}">{"✓" if done else len(doses)}</text>'
                 f'<text x="{tx:.1f}" y="{ty + 4:.1f}" font-size="13" font-weight="700" fill="#171B1A">{hour}</text>')
    return "".join(p) + "</svg>"


def calendar_file(table: pd.DataFrame) -> bytes:
    """קובץ יומן (ICS): אירוע יומי חוזר עם התראה לכל זמן נטילה. כך יש תזכורות גם כשהאפליקציה סגורה."""
    def fold(line):  # התקן דורש שורות של עד 75 בתים. ממשיכים בשורה חדשה שמתחילה ברווח
        parts, cur = [], ""
        for ch in line:
            if len((cur + ch).encode("utf-8")) > 70:
                parts.append(cur)
                cur = " "
            cur += ch
        return "\r\n".join(parts + [cur])

    def clean(text):
        return text.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\;")

    today = date.today()
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//TosafBazman//HE"]
    for hour, doses in table.groupby("שעה", sort=False):
        m = int(round(doses.minutes.iloc[0]))
        start = datetime.combine(today, time(0, 0)) + timedelta(minutes=m)
        title = clean("לקחת: " + ", ".join(doses["תוסף"]))
        lines += ["BEGIN:VEVENT", f"UID:{today:%Y%m%d}-{m}@tosaf-bazman", f"DTSTAMP:{today:%Y%m%d}T000000Z",
                  f"DTSTART:{start:%Y%m%dT%H%M%S}", "DURATION:PT10M", "RRULE:FREQ=DAILY", f"SUMMARY:{title}",
                  "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{title}", "TRIGGER:PT0M", "END:VALARM", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return ("\r\n".join(fold(x) for x in lines) + "\r\n").encode("utf-8")


def take(dose: str):
    """הכפתור "לקחתי": מוסיף את המנה לרשימת המנות שסומנו היום."""
    st.session_state["s_taken"] = [*st.session_state.get("s_taken", []), dose]


def show_schedule_view(rules: pd.DataFrame):
    state = st.session_state
    for key, value in DEFAULTS.items():
        state.setdefault(key, value)
    if state.get("taken_date") != date.today():  # יום חדש: מתחילים לסמן מחדש
        state["taken_date"], state["s_taken"] = date.today(), []

    st.header("היום שלי")
    cats = sorted(rules.category.unique())
    options = [s for c in cats for s in rules[rules.category == c].sort_values("id").supplement_he]
    ids = rules.set_index("supplement_he").id
    with st.expander("התוספים והשעות שלי: כאן משנים"):
        chosen = st.multiselect("**אילו תוספים לוקחים?**", options, key="s_chosen",
                                placeholder="בחרו תוספים מהרשימה")
        st.caption("בהתחלה מסומנים ארבעה תוספים לדוגמה. אפשר להסיר אותם ולבחור אחרים מתוך 40.")
        reasons = {}
        if chosen:
            st.markdown("**למה לוקחים כל תוסף?** (לא חובה, ולא משנה את השעות)")
            cols = st.columns(2)
            for i, s in enumerate(chosen):
                reasons[s] = cols[i % 2].selectbox(s, REASONS, index=None, key=f"s_reason_{ids[s]}",
                                                   placeholder="בחירת סיבה")
        st.markdown("**מה השעות שלך היום?**")
        t1, t2, t3, t4, t5 = st.columns(5)
        wake = t1.time_input("קימה", key="s_wake", step=900)
        bf = t2.time_input("ארוחת בוקר", key="s_bf", step=900)
        lunch = t3.time_input("ארוחת צהריים", key="s_lunch", step=900)
        dinner = t4.time_input("ארוחת ערב", key="s_dinner", step=900)
        sleep = t5.time_input("שינה", key="s_sleep", step=900)
        o1, o2 = st.columns(2)
        big = o1.radio("הארוחה הגדולה (עם הכי הרבה שומן)", ["lunch", "dinner"], horizontal=True, key="s_big",
                       format_func={"lunch": "צהריים", "dinner": "ערב"}.get)
        has_workout = o2.toggle("יש אימון היום", key="s_has_workout")
        workout = o2.time_input("סוף האימון", key="s_workout", step=900) if has_workout else None
        st.caption("הבחירות והסימונים נשמרים רק בזמן שהדף פתוח.")

    w = to_min(wake)

    def rel(t):  # שעות אחרי חצות נספרות כהמשך של אותו יום
        m = to_min(t)
        return m + 1440 if m < w else m

    day = {"wake": w, "bf": rel(bf), "lunch": rel(lunch), "dinner": rel(dinner), "sleep": rel(sleep),
           "big": big, "workout": rel(workout) if workout else None}

    if not (w < day["bf"] < day["lunch"] < day["dinner"] < day["sleep"]):
        st.warning("סדר השעות לא הגיוני: צריך לקום, ואז ארוחת בוקר, צהריים, ערב ושינה, בסדר הזה.")
        st.stop()

    if not chosen:
        st.info("בחרו תוסף אחד או יותר, והלוח ייבנה כאן.")
        return

    table, notes = build_schedule(rules, chosen, day)
    sel = rules[rules.supplement_he.isin(chosen)]
    for lvl, text in notes:  # התנגשות שלא נפתרה חייבת להופיע לפני הלוח ולא מתחתיו
        if lvl == "error":
            st.error(text)

    doses = table["תוסף"].tolist()
    state["s_taken"] = [x for x in state["s_taken"] if x in doses]  # תוסף שהוסר מהרשימה יורד גם מהסימונים
    taken = state["s_taken"]
    waiting = table[~table["תוסף"].isin(taken)]
    nxt = waiting.iloc[0] if len(waiting) else None

    main, side = st.columns([3, 2], gap="large")
    with main:
        st.markdown(next_card(nxt, len(waiting)), unsafe_allow_html=True)
        if nxt is not None:
            st.button("✓ לקחתי", type="primary", width="stretch", on_click=take, args=(nxt["תוסף"],))
        st.progress(len(taken) / len(doses), text=f"ההתקדמות שלך היום: {len(taken)} מתוך {len(doses)} מנות")
        st.markdown("#### לוח זמנים")
        st.markdown(day_rows(table, taken, None if nxt is None else nxt["תוסף"], reasons), unsafe_allow_html=True)
        st.caption("הלוח מתזמן בלבד, ולא אומר כמה לקחת.")
        with st.expander("טעות בסימון? לקחת מנה אחרת?"):
            st.pills("מה כבר נלקח היום", doses, selection_mode="multi", key="s_taken")
    with side:
        st.markdown("#### היום שלך ב-24 שעות")
        st.image(clock_svg(table, day, taken), width=340)
        st.caption("העיגולים הם זמני הנטילה, והמספר הוא כמה תוספים לוקחים אז. החלק הכחול הוא שינה.")
        st.download_button("הוספת תזכורות ליומן", calendar_file(table), "tosaf_bazman.ics", "text/calendar",
                           width="stretch")
        st.caption("פותחים את הקובץ בטלפון, והוא מוסיף ליומן אירוע יומי עם התראה לכל זמן נטילה. "
                   "ביומן של Google כדאי לבדוק אחרי הייבוא שההתראות פעילות. אם משנים את הלוח, צריך להוריד קובץ חדש.")

    with st.expander("הלוח כטבלה, עם רמת הביטחון של כל כלל"):
        st.dataframe(table[["שעה", "תוסף", "מתי", "אוכל", "רמת ביטחון"]], hide_index=True,
                     width="stretch", alt="הלוח היומי: שעה, תוסף, ומתי ביחס לארוחות")
        st.download_button("הורדת הלוח (CSV)", table.drop(columns=["minutes", "supplement"])
                           .to_csv(index=False).encode("utf-8-sig"), "my_supplement_schedule.csv", "text/csv")

    # ----- הערות
    st.markdown("#### למה הלוח נראה כך")
    for lvl, text in notes:
        if lvl != "error":
            getattr(st, lvl)(text)
    if not notes:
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
