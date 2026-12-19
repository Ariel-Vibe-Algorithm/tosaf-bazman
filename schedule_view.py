"""החלונות "היום", "התוספים" ו"השעות שלי": בונה לוח יומי לנטילת תוספים לפי שעות היום של המשתמש.

הכללים מגיעים מ-data/timing_rules.csv:
- מתי לקחת (best_time) ← תורגם כאן לרשימת "עוגנים" לכל תוסף (ארוחת בוקר, ארוחה גדולה, לפני השינה...),
  לפי סדר עדיפות. אם העוגן הראשון מתנגש עם תוסף שצריך הפרדה ממנו, עוברים לעוגן הבא.
- doses_per_day ← כמה מנות ביום (3 תוספים לוקחים פעמיים ביום).
- separate_from ← זוגות שצריך הפרדה ביניהם, בשני הכיוונים, בדקות.
- avoid_food_drinks, drug_interactions, caution, confidence ← הערות למשתמש.

הלוח עוזר לתזמן, ולא קובע מינון. אין כאן הוראות מינון אישיות.
"""
import math
from base64 import b64encode
from datetime import datetime, time, timedelta, timezone
from html import escape
from itertools import product
from pathlib import Path

import pandas as pd
import streamlit as st

from data_view import supplement_card
from nav import go_to, look, menu, title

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
        rows.append({"שעה": fmt(p["time"]), "minutes": p["time"], "תוסף": name, "supplement": p["name"], "id": int(r["id"]), "category": r["category"],
                     "מתי": ANCHOR_HE[p["anchor"]], "אוכל": r.with_food, "הכלל בטבלה": r.best_time,
                     "רמת ביטחון": r.confidence})
    return pd.DataFrame(rows), notes


REASONS = ["חוסר בבדיקת דם", "ביצועים", "שינה", "שמירה כללית"]  # לפי README, "מה האפליקציה תציג"
DEFAULTS = {
    "s_chosen": ["ויטמין D3", "ברזל", "סידן", "מגנזיום"],
    "s_wake": time(7, 0), "s_bf": time(7, 30), "s_lunch": time(13, 0), "s_dinner": time(19, 30),
    "s_sleep": time(23, 0), "s_big": "lunch", "s_has_workout": False, "s_workout": time(18, 0),
}


def clock_svg(table: pd.DataFrame, day: dict, taken: list) -> str:
    """שעון של 24 שעות: חצות למעלה, עם כיוון השעון. קשת = שינה, קווים = ארוחות, עיגולים = זמני נטילה."""
    c = 170

    def xy(minutes, r):
        a = 2 * math.pi * (minutes % 1440) / 1440
        return c + r * math.sin(a), c - r * math.cos(a)

    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 340 340" width="340" height="340" '
         f'font-family="Rubik, Arial, sans-serif" text-anchor="middle">',
         f'<circle cx="{c}" cy="{c}" r="105" fill="none" stroke="#222D2A" stroke-width="16"/>']
    span = (day["wake"] - day["sleep"]) % 1440
    if span:
        (x1, y1), (x2, y2) = xy(day["sleep"], 105), xy(day["wake"], 105)
        p.append(f'<path d="M {x1:.1f} {y1:.1f} A 105 105 0 {int(span > 720)} 1 {x2:.1f} {y2:.1f}" '
                 f'fill="none" stroke="#5B7C99" stroke-width="16"/>')
    for h in (0, 6, 12, 18):
        x, y = xy(h * 60, 84)
        p.append(f'<text x="{x:.1f}" y="{y + 4:.1f}" font-size="12" fill="#A3B3AE">{h:02d}</text>')
    marks = [(day["bf"], "בוקר"), (day["lunch"], "צהריים"), (day["dinner"], "ערב")]
    if day["workout"] is not None:
        marks.append((day["workout"], "אימון"))
    for m, label in marks:
        (x1, y1), (x2, y2), (x, y) = xy(m, 97), xy(m, 113), xy(m, 60)
        p.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#A3B3AE" stroke-width="3"/>'
                 f'<text x="{x:.1f}" y="{y + 4:.1f}" font-size="12" fill="#A3B3AE">{label}</text>')
    for hour, doses in table.groupby("שעה", sort=False):
        m = doses.minutes.iloc[0]
        done = doses["תוסף"].isin(taken).all()
        (x, y), (tx, ty) = xy(m, 105), xy(m, 142)
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" fill="{"#0D1211" if done else "#56D8B8"}" '
                 f'stroke="#56D8B8" stroke-width="2"/>'
                 f'<text x="{x:.1f}" y="{y + 5:.1f}" font-size="14" font-weight="700" '
                 f'fill="{"#56D8B8" if done else "#06231D"}">{"✓" if done else len(doses)}</text>'
                 f'<text x="{tx:.1f}" y="{ty + 4:.1f}" font-size="13" font-weight="700" fill="#F2F6F4">{hour}</text>')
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
        return text.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")

    today = now().date()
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


DAYS_HE = ["יום שני", "יום שלישי", "יום רביעי", "יום חמישי", "יום שישי", "שבת", "יום ראשון"]
MONTHS_HE = ["ינואר", "פברואר", "מרץ", "אפריל", "מאי", "יוני", "יולי", "אוגוסט", "ספטמבר", "אוקטובר", "נובמבר", "דצמבר"]
HOME_ROWS = 5  # כמה מנות מוצגות במסך הראשי
LOGO = "data:image/svg+xml;base64," + b64encode((Path(__file__).resolve().parent / "assets" / "logo.svg").read_bytes()).decode()


def now() -> datetime:
    """השעה אצל המשתמש. כשהאפליקציה רצה על שרת, השעון של השרת יכול להיות שונה."""
    offset = st.context.timezone_offset
    if offset is None:
        return datetime.now()
    return (datetime.now(timezone.utc) + timedelta(minutes=-offset)).replace(tzinfo=None)


def toggle(dose: str):
    """מסמן מנה שנלקחה, או מבטל את הסימון."""
    taken = st.session_state.get("s_taken", [])
    st.session_state["s_taken"] = [x for x in taken if x != dose] if dose in taken else [*taken, dose]
    st.session_state["just"] = dose  # כדי שרק הסימון החדש יקבל אנימציה


def setup():
    """ברירות מחדל, ואיפוס הסימונים ביום חדש."""
    state, today = st.session_state, now().date()
    for key, value in DEFAULTS.items():
        state.setdefault(key, value)
    if state.get("taken_date") != today:
        state["taken_date"], state["s_taken"] = today, []


def reset():
    """חזרה להתחלה: מוחק את הבחירות, השעות והסימונים."""
    for k in [k for k in st.session_state if str(k).startswith("s_") or k == "taken_date"]:
        del st.session_state[k]
    setup()


def get_day() -> dict | None:
    """שעות היום בדקות. None אם הסדר שלהן לא הגיוני."""
    s = st.session_state
    w = to_min(s["s_wake"])

    def rel(t):  # שעות אחרי חצות נספרות כהמשך של אותו יום
        m = to_min(t)
        return m + 1440 if m < w else m

    day = {"wake": w, "bf": rel(s["s_bf"]), "lunch": rel(s["s_lunch"]), "dinner": rel(s["s_dinner"]),
           "sleep": rel(s["s_sleep"]), "big": s["s_big"],
           "workout": rel(s["s_workout"]) if s["s_has_workout"] else None}
    return day if w < day["bf"] < day["lunch"] < day["dinner"] < day["sleep"] else None


def ready(rules: pd.DataFrame):
    """(הלוח, ההערות, השעות), או None אחרי שהוצגה הודעה מה חסר."""
    chosen, day = st.session_state["s_chosen"], get_day()
    if not chosen:
        st.info("עדיין לא נבחרו תוספים. בוחרים אותם פעם אחת, והלוח נבנה לבד.")
        st.button("בחירת תוספים", type="primary", width="stretch", on_click=go_to, args=("supps", "list"))
        return None
    if day is None:
        st.warning("סדר השעות לא הגיוני: צריך לקום, ואז ארוחת בוקר, צהריים, ערב ושינה, בסדר הזה.")
        st.button("תיקון השעות", type="primary", width="stretch", on_click=go_to, args=("profile",))
        return None
    table, notes = build_schedule(rules, chosen, day)
    doses = table["תוסף"].tolist()
    st.session_state["s_taken"] = [x for x in st.session_state["s_taken"] if x in doses]
    return table, notes, day


def dose_axis(table: pd.DataFrame, taken: list, late: set, next_dose):
    """ציר שעות: שורה לכל מנה, ועיגול לסימון. כל השורה היא כפתור. העיצוב של העיגול והציר ב-style.css."""
    with st.container(key="axis"):
        prev = None
        for i, d in table.iterrows():
            name, hour, done = d["תוסף"], d["שעה"], d["תוסף"] in taken
            color, icon = look(d["id"], d["category"])
            kind = ("pop" if name == st.session_state.get("just") else "done") if done else "next" if name == next_dose else "todo"
            reason = st.session_state.get(f"s_reason_{d['id']}")
            with st.container(key=f"dose_{kind}_c{color}_{i}", horizontal=True):
                cls = " late" if name in late else ""
                st.markdown(f'<div class="at{cls}"><time>{hour if hour != prev else ""}</time><i></i></div>', unsafe_allow_html=True)
                st.button(f"**{name}** {d['מתי']}" + (f" · {reason}" if reason else ""), icon=f":material/{icon}:",
                          width="stretch", key=f"mark_{kind}_{i}", on_click=toggle, args=(name,))
            prev = hour


def status(table: pd.DataFrame, day: dict):
    """(המנה הבאה או None, המנות שהשעה שלהן עברה לפני יותר מחצי שעה ולא סומנו)."""
    t = now()
    m = t.hour * 60 + t.minute
    waiting = table[~table["תוסף"].isin(st.session_state["s_taken"])]
    late = set(waiting[waiting.minutes < m - 30]["תוסף"])
    return (waiting.iloc[0] if len(waiting) else None), late


def ring_src(table: pd.DataFrame, taken: list, next_dose) -> str:
    """טבעת ההתקדמות: חלק לכל מנה, מהבוקר (למעלה) עם כיוון השעון. המנה הבאה בגוון ביניים."""
    n, r, c = len(table), 88, 100
    gap = 0 if n == 1 else min(16, 150 / n)  # רווח במעלות בין החלקים. הקצוות העגולים תופסים חלק ממנו

    def xy(deg):
        a = math.radians(deg - 90)
        return f"{c + r * math.cos(a):.2f} {c + r * math.sin(a):.2f}"

    parts = []
    for i, name in enumerate(table["תוסף"]):
        color = "#56D8B8" if name in taken else "#3F6F64" if name == next_dose else "#25302D"
        if n == 1:
            parts.append(f'<circle cx="{c}" cy="{c}" r="{r}" stroke="{color}"/>')
        else:
            a, b = 360 * i / n + gap / 2, 360 * (i + 1) / n - gap / 2
            parts.append(f'<path d="M{xy(a)} A{r} {r} 0 {int(b - a > 180)} 1 {xy(b)}" stroke="{color}"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" fill="none" stroke-width="{13 if n <= 14 else 10}" '
           f'stroke-linecap="{"round" if n <= 14 else "butt"}">{"".join(parts)}</svg>')
    return "data:image/svg+xml;base64," + b64encode(svg.encode()).decode()


# ================================================================= חלון: היום (המסך הראשי, בלי גלילה)
def show_home(rules: pd.DataFrame):
    setup()
    t = now()
    st.markdown(f'<div class="brand"><b><img src="{LOGO}" alt="">תוסף בזמן</b>'
                f'<span>{DAYS_HE[t.weekday()]}, {t.day} ב{MONTHS_HE[t.month - 1]}</span></div>', unsafe_allow_html=True)
    got = ready(rules)
    if got is None:
        return
    table, notes, day = got
    taken = st.session_state["s_taken"]
    nxt, late = status(table, day)

    st.markdown(f'<div class="score"><img src="{ring_src(table, taken, None if nxt is None else nxt["תוסף"])}" alt="">'
                f'<div class="in"><div class="num">{len(taken)}<span>/{len(table)}</span></div>'
                '<div class="cap">נלקחו היום</div></div></div>', unsafe_allow_html=True)

    if any(lvl == "error" for lvl, _ in notes):  # התנגשות שלא נפתרה חייבת להופיע במסך הראשי
        st.button("יש תוספים שלא הצלחנו להפריד ביניהם", icon=":material/warning:", width="stretch", key="conflict",
                  on_click=go_to, args=("supps", "alerts"))

    # עד 5 מנות סביב המנה הבאה, כדי שלא תהיה גלילה
    at = len(table) if nxt is None else table["תוסף"].tolist().index(nxt["תוסף"])
    first = max(0, min(at - 1, len(table) - HOME_ROWS))
    dose_axis(table.iloc[first:first + HOME_ROWS], taken, late, None if nxt is None else nxt["תוסף"])
    if len(table) > HOME_ROWS:
        st.button(f"כל {len(table)} המנות", type="tertiary", key="to_full", on_click=go_to, args=("supps", "day"))


# ================================================================= חלון: התוספים
PAGES = {
    "list": ("הרשימה שלי", "מה לוקחים, ולמה", "checklist"),
    "day": ("הלוח המלא", "כל המנות של היום", "calendar_today"),
    "clock": ("שעון היום", "היום שלך במבט אחד", "schedule"),
    "alerts": ("הפרדות ואזהרות", "מה לא לקחת יחד", "warning"),
    "remind": ("תזכורות", "הלוח ביומן שלך", "notifications"),
    "guide": ("מדריך התוספים", "40 כרטיסי מידע", "menu_book"),
}


def show_supplements(rules: pd.DataFrame, page: str | None):
    setup()
    if page is None:
        title("התוספים")
        menu("supps", PAGES)
        return
    title(PAGES[page][0], back_to="supps")
    if page == "guide":
        supplement_card(rules)
        return
    if page == "list":
        show_list(rules)
        return
    got = ready(rules)
    if got is None:
        return
    table, notes, day = got
    if page == "day":
        nxt, late = status(table, day)
        st.caption("לוחצים על תוסף כדי לסמן שלקחת, ולחיצה נוספת מבטלת.")
        dose_axis(table, st.session_state["s_taken"], late, None if nxt is None else nxt["תוסף"])
        st.caption("הלוח מתזמן בלבד, ולא אומר כמה לקחת.")
    elif page == "clock":
        st.image(clock_svg(table, day, st.session_state["s_taken"]), width="stretch")
        st.caption("העיגולים הם זמני הנטילה, והמספר הוא כמה תוספים לוקחים אז. החלק הכחול הוא שינה.")
    elif page == "alerts":
        show_alerts(rules[rules.supplement_he.isin(st.session_state["s_chosen"])], notes)
    elif page == "remind":
        st.markdown("מורידים את הקובץ ופותחים אותו בטלפון. הוא מוסיף ליומן אירוע יומי עם התראה לכל זמן נטילה.")
        st.download_button("הוספת תזכורות ליומן", calendar_file(table), "tosaf_bazman.ics", "text/calendar",
                           type="primary", width="stretch")
        st.caption("ביומן של Google כדאי לבדוק אחרי הייבוא שההתראות פעילות. אם משנים את הלוח, צריך להוריד קובץ חדש.")
        st.download_button("הורדת הלוח כטבלה (CSV)", table.drop(columns=["minutes", "supplement", "id", "category"])
                           .to_csv(index=False).encode("utf-8-sig"), "my_supplement_schedule.csv", "text/csv",
                           width="stretch")


def show_list(rules: pd.DataFrame):
    options = [s for c in sorted(rules.category.unique())
               for s in rules[rules.category == c].sort_values("id").supplement_he]
    ids = rules.set_index("supplement_he").id
    chosen = st.session_state["s_chosen"]
    with st.popover("הוספה או הסרה", icon=":material/add:", width="stretch"):
        st.multiselect("אילו תוספים לוקחים?", options, key="s_chosen", placeholder="חיפוש תוסף")
        st.caption("בהתחלה מסומנים ארבעה תוספים לדוגמה. אפשר לבחור מתוך 40.")
    cats = rules.set_index("supplement_he").category
    rows = ""
    for s in chosen:
        color, icon = look(int(ids[s]), cats[s])
        reason = st.session_state.get(f"s_reason_{ids[s]}")
        rows += (f'<div class="supp"><span class="tile c{color}">{icon}</span><div><div class="supp-name">{escape(s)}</div>'
                 f'<div class="supp-cat">{escape(reason or cats[s])}</div></div></div>')
    st.markdown(f'<div class="supps">{rows}</div>', unsafe_allow_html=True)
    if chosen:
        with st.expander("למה לוקחים כל תוסף? (לא חובה)"):
            for s in chosen:
                st.selectbox(s, REASONS, index=None, key=f"s_reason_{ids[s]}", placeholder="בחירת סיבה")
            st.caption("הסיבה מופיעה בלוח, ולא משנה את השעות.")
        st.button("ללוח שלי", type="primary", width="stretch", on_click=go_to, args=("home",))


def show_alerts(sel: pd.DataFrame, notes: list):
    """ארבעה נושאים, ורואים אחד בכל פעם."""
    for lvl, text in notes:  # התנגשות שלא נפתרה מופיעה תמיד ראשונה
        if lvl == "error":
            st.error(text)
    topic = st.segmented_control("נושא", ["הפרדות", "אוכל", "תרופות", "מקורות"], default="הפרדות", key="alert_topic",
                                 label_visibility="collapsed") or "הפרדות"
    if topic == "הפרדות":
        for lvl, text in notes:
            if lvl != "error":
                getattr(st, lvl)(text)
        if not notes:
            st.caption("אין בין התוספים שבחרת זוג שצריך הפרדה.")
    elif topic == "אוכל":
        food = sel[sel.avoid_food_drinks.notna()]
        for _, r in food.iterrows():
            gap = f" לפחות {int(r.food_drinks_gap_minutes)} דקות" if pd.notna(r.food_drinks_gap_minutes) else ""
            st.markdown(f"- **{r.supplement_he}**: להרחיק{gap} מ{r.avoid_food_drinks}.")
        if food.empty:
            st.caption("אין לתוספים שבחרת מאכל או משקה שצריך להרחיק.")
    elif topic == "תרופות":
        for _, r in sel[sel.drug_interactions.notna()].sort_values("severity").iterrows():
            gap = f" ({r.drug_gap})" if pd.notna(r.drug_gap) else ""
            st.markdown(f"- **{r.supplement_he}** · חומרה: {r.severity}. {r.drug_interactions}{gap}")
        st.warning("מי שנוטלים תרופה קבועה צריכים לבדוק את התזמון עם רופא או רוקח. כך גם בהריון או במחלה כרונית.")
    else:
        for _, r in sel.iterrows():
            st.markdown(f"- **{r.supplement_he}**: {r.best_time}. רמת ביטחון: {r.confidence}. מקור: {r.source_main}")
        st.caption("מבוסס = כתוב במקור רשמי. חלקי = חלק מהמקור וחלק נוהג מקובל. מקובל = נוהג מקובל בלבד.")


# ================================================================= חלון: השעות שלי
def show_profile():
    setup()
    title("השעות שלי", "הלוח נבנה לפי השעות האלה.")
    a, b = st.columns(2)
    a.time_input("קימה", key="s_wake", step=900)
    b.time_input("ארוחת בוקר", key="s_bf", step=900)
    a.time_input("ארוחת צהריים", key="s_lunch", step=900)
    b.time_input("ארוחת ערב", key="s_dinner", step=900)
    a.time_input("שינה", key="s_sleep", step=900)
    if b.toggle("יש אימון היום", key="s_has_workout"):
        b.time_input("סוף האימון", key="s_workout", step=900)
    st.radio("הארוחה הגדולה (עם הכי הרבה שומן)", ["lunch", "dinner"], horizontal=True, key="s_big",
             format_func={"lunch": "צהריים", "dinner": "ערב"}.get)
    if get_day() is None:
        st.warning("סדר השעות לא הגיוני: צריך לקום, ואז ארוחת בוקר, צהריים, ערב ושינה, בסדר הזה.")
    else:
        st.button("ללוח שלי", type="primary", width="stretch", on_click=go_to, args=("home",))
    st.caption("הלוח והסימונים נשמרים רק במכשיר הזה.")
    st.button("איפוס הלוח והשעות", type="tertiary", icon=":material/restart_alt:", key="reset", on_click=reset)
    with st.expander("על האפליקציה"):
        st.markdown("פרויקט סטודנטים באוניברסיטת אריאל. האפליקציה עוזרת לתזמן תוספים ולא קובעת מינון. "
                    "לפני שמתחילים תוסף, ובמיוחד עם תרופות, הריון או מחלה כרונית, כדאי להתייעץ עם רופא, רוקח או "
                    "דיאטנית.")
