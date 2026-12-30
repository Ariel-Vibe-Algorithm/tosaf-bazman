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

import deficiency
import icons
import theme
import ui
from data_view import supplement_card
from memory import HISTORY_DAYS
from nav import go_to, menu, title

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

    style = theme.svg_style({"track": ("stroke", "fill"), "sleep": ("stroke", "systemIndigo"),
                             "muted": ("fill", "secondaryLabel"), "tick": ("stroke", "secondaryLabel"),
                             "dot": ("fill", "tint"), "dotdone": ("fill", "systemGreen"), "on": ("fill", "onTint"),
                             "hour": ("fill", "label")})
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 340 340" width="340" height="340" text-anchor="middle">{style}',
         f'<circle class="track" cx="{c}" cy="{c}" r="105" fill="none" stroke-width="16"/>']
    span = (day["wake"] - day["sleep"]) % 1440
    if span:
        (x1, y1), (x2, y2) = xy(day["sleep"], 105), xy(day["wake"], 105)
        p.append(f'<path d="M {x1:.1f} {y1:.1f} A 105 105 0 {int(span > 720)} 1 {x2:.1f} {y2:.1f}" '
                 f'class="sleep" fill="none" stroke-width="16"/>')
    for h in (0, 6, 12, 18):
        x, y = xy(h * 60, 84)
        p.append(f'<text x="{x:.1f}" y="{y + 4:.1f}" font-size="12" class="muted">{h:02d}</text>')
    marks = [(day["bf"], "בוקר"), (day["lunch"], "צהריים"), (day["dinner"], "ערב")]
    if day["workout"] is not None:
        marks.append((day["workout"], "אימון"))
    for m, label in marks:
        (x1, y1), (x2, y2), (x, y) = xy(m, 97), xy(m, 113), xy(m, 60)
        p.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="tick" stroke-width="3"/>'
                 f'<text x="{x:.1f}" y="{y + 4:.1f}" font-size="12" class="muted">{label}</text>')
    for hour, doses in table.groupby("שעה", sort=False):
        m = doses.minutes.iloc[0]
        done = doses["תוסף"].isin(taken).all()
        (x, y), (tx, ty) = xy(m, 105), xy(m, 142)
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" class="{"dotdone" if done else "dot"}"/>'
                 f'<text x="{x:.1f}" y="{y + 5:.1f}" font-size="14" font-weight="700" class="on">{"✓" if done else len(doses)}</text>'
                 f'<text x="{tx:.1f}" y="{ty + 4:.1f}" font-size="13" font-weight="700" class="hour">{hour}</text>')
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
ICON = "data:image/svg+xml;base64," + b64encode((Path(__file__).resolve().parent / "assets" / "app_icon.svg").read_bytes()).decode()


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


def dose_names(rules: pd.DataFrame, chosen: list) -> list[str]:
    """שמות המנות של היום, בדיוק כמו בעמודה "תוסף" של build_schedule."""
    ids = rules.set_index("supplement_he").id
    out = []
    for s in chosen:
        n = len(PLAN[int(ids[s])])
        out += [s] if n == 1 else [f"{s} (מנה {i} מתוך {n})" for i in range(1, n + 1)]
    return out


def record_day(rules: pd.DataFrame):
    """מעדכן את היום הנוכחי בהיסטוריה: מה תוכנן ומה סומן. הימים הקודמים לא משתנים.
    פועל רק אחרי שהלוח השמור נטען מהדפדפן, כדי שברירות המחדל לא יירשמו כאילו נבחרו."""
    s = st.session_state
    if not (s.get("restored") and s.get("s_onboarded")):
        return
    doses, today = dose_names(rules, s["s_chosen"]), s["taken_date"].isoformat()
    past = {d: rec for d, rec in s.get("s_history", {}).items() if d != today}
    if doses:
        past[today] = {"all": doses, "taken": [x for x in doses if x in s["s_taken"]]}
    s["s_history"] = dict(sorted(past.items())[-HISTORY_DAYS:])


def clear_history():
    st.session_state["s_history"] = {}


def reset():
    """חזרה להתחלה: מוחק את הבחירות, השעות והסימונים של היום. ההיסטוריה נמחקת רק מהמסך שלה."""
    for k in [k for k in st.session_state if (str(k).startswith("s_") and k != "s_history") or k == "taken_date"]:
        del st.session_state[k]
    setup()


def redo_onboarding():
    """פותח שוב את מסכי הפתיחה, עם התשובות הקיימות."""
    st.session_state["s_onboarded"] = False
    st.session_state["ob_step"] = 1


def _day_minutes() -> dict:
    """שעות היום בדקות מתחילת היום (הקימה). שעה לפני הקימה נספרת כהמשך של אותו יום, אחרי חצות."""
    s = st.session_state
    w = to_min(s["s_wake"])

    def rel(t):
        m = to_min(t)
        return m + 1440 if m < w else m

    return {"wake": w, "bf": rel(s["s_bf"]), "lunch": rel(s["s_lunch"]), "dinner": rel(s["s_dinner"]),
            "sleep": rel(s["s_sleep"]), "big": s["s_big"],
            "workout": rel(s["s_workout"]) if s["s_has_workout"] else None}


def meals_problem() -> str | None:
    """מה לא מסתדר בארוחות, או None. ארוחת בוקר מותרת בשעת הקימה עצמה."""
    d = _day_minutes()
    if not d["bf"] < d["lunch"] < d["dinner"]:
        return "הארוחות צריכות להיות בסדר הזה אחרי הקימה: בוקר, צהריים, ערב."
    return None


def day_problem() -> str | None:
    """מה לא מסתדר בשעות היום, או None. אפשר לישון ולאכול אחרי חצות, ואפשר לעבוד במשמרות."""
    d = _day_minutes()
    if meals_problem():
        return meals_problem()
    if d["sleep"] <= d["dinner"]:
        return "שעת השינה צריכה להיות אחרי ארוחת הערב."
    return None


def workout_problem() -> str | None:
    """אימון בזמן השינה, או None."""
    d = _day_minutes()
    if d["workout"] is not None and not d["wake"] <= d["workout"] <= d["sleep"]:
        return "שעת האימון יוצאת בזמן השינה. צריך שעה בין הקימה לשינה."
    return None


def get_day() -> dict | None:
    """שעות היום בדקות. None אם הסדר שלהן לא הגיוני (ההסבר ב-day_problem)."""
    return None if day_problem() else _day_minutes()


def ready(rules: pd.DataFrame):
    """(הלוח, ההערות, השעות), או None אחרי שהוצגה הודעה מה חסר."""
    chosen, day = st.session_state["s_chosen"], get_day()
    if not chosen:
        ui.empty_state("med.capsule", "עדיין אין תוספים בלוח", "בוחרים אותם פעם אחת, והלוח של כל יום נבנה לבד.",
                       "הוספת תוספים", key="ic_pick_first", on_click=go_to, args=("supps", "list"))
        return None
    if day is None:
        st.warning(day_problem())
        st.button("תיקון השעות", type="primary", width="stretch", on_click=go_to, args=("profile",))
        return None
    table, notes = build_schedule(rules, chosen, day)
    doses = table["תוסף"].tolist()
    st.session_state["s_taken"] = [x for x in st.session_state["s_taken"] if x in doses]
    return table, notes, day


def period(m: float, day: dict) -> str:
    """לאיזה חלק ביום שייכת מנה (הכותרות של הקבוצות במסך היום)."""
    if m >= day["sleep"] - 90:
        return "לפני השינה"
    return "בוקר" if m < 12 * 60 else "צהריים" if m < 17 * 60 else "ערב"


def dose_sections(table: pd.DataFrame, day: dict, taken: list, late: set, prefix: str):
    """המנות של היום, בקבוצות לפי חלק היום (DESIGN.md 7.1). כל שורה היא כפתור: לחיצה מסמנת שלקחת או מבטלת."""
    for part, rows in table.groupby(table.minutes.map(lambda m: period(m, day)), sort=False):
        with ui.section(f"{prefix}_{part}", part):
            for i, d in rows.iterrows():
                name, done = d["תוסף"], d["תוסף"] in taken
                is_late = name in late
                reason = st.session_state.get(f"s_reason_{d['id']}")
                ui.row(name, f"{d['שעה']} · {d['מתי']}" + (f" · {reason}" if reason else ""),
                       icon_name=icons.supplement(d["id"], d["category"]), tone=theme.CATEGORY_TONES.get(d["category"], "tint"),
                       trailing="check", checked=done, state_label="נלקח" if done else "באיחור" if is_late else "",
                       key=f"{prefix}_dose{'_late' if is_late else ''}_{i}", on_click=toggle, args=(name,))


def status(table: pd.DataFrame, day: dict):
    """(המנה הבאה או None, המנות שהשעה שלהן עברה לפני יותר מחצי שעה ולא סומנו)."""
    t = now()
    m = t.hour * 60 + t.minute
    waiting = table[~table["תוסף"].isin(st.session_state["s_taken"])]
    late = set(waiting[waiting.minutes < m - 30]["תוסף"])
    return (waiting.iloc[0] if len(waiting) else None), late


# ================================================================= חלון: היום (הסגנון החדש, ui-warm)
DAY_NAMES = ["יום ב׳", "יום ג׳", "יום ד׳", "יום ה׳", "יום ו׳", "שבת", "יום א׳"]  # לפי weekday() של פייתון: שני = 0
# חלקי היום: (השם שמחזירה period, מפתח לצבע ולאייקון, שם קצר לכרטיס הקטן)
PARTS = [("בוקר", "morning", "בוקר"), ("צהריים", "noon", "צהריים"), ("ערב", "evening", "ערב"),
         ("לפני השינה", "bedtime", "שינה")]


def greeting_text(hour: int) -> str:
    return "בוקר טוב" if 5 <= hour < 12 else "צהריים טובים" if hour < 17 else "ערב טוב" if hour < 21 else "לילה טוב"


def until(minutes: float) -> str:
    """כמה זמן נשאר עד המנה, בקצרה: "בעוד 2 ש׳ 23 ד׳"."""
    m = int(round(minutes))
    if m <= 0:
        return "עכשיו"
    h, m = divmod(m, 60)
    return "בעוד " + " ".join(x for x in (f"{h} ש׳" if h else "", f"{m} ד׳" if m else "") if x)


def show_home(rules: pd.DataFrame):
    setup()
    t = now()
    ui.app_header(ICON, f"{DAY_NAMES[t.weekday()]}, {t.day} ב{MONTHS_HE[t.month - 1]}")
    got = ready(rules)
    if got is None:
        deficiency.today_card()  # גם בלי תוספים בלוח: בדיוק להם הנורה חשובה
        return
    table, notes, day = got
    taken = st.session_state["s_taken"]
    nxt, late = status(table, day)
    m_now = t.hour * 60 + t.minute
    left = len(table) - int(table["תוסף"].isin(taken).sum())
    ui.page_title(greeting_text(t.hour))  # כמה נשארו כתוב בכרטיס הגדול, אז אין שורת הסבר

    if nxt is not None:
        ui.summary_card(len(table) - left, len(table), "הבא בתור:", nxt["תוסף"], nxt["שעה"])
    else:
        ui.summary_card(len(table) - left, len(table), "כל הכבוד, סיימת להיום")
    parts = table.minutes.map(lambda m: period(m, day))
    ui.period_cards([(short, k, int(table[parts == n]["תוסף"].isin(taken).sum()), int((parts == n).sum()))
                     for n, k, short in PARTS])
    deficiency.today_card()

    if any(lvl == "error" for lvl, _ in notes):  # התנגשות שלא נפתרה חייבת להופיע במסך הראשי
        with ui.section("conflict"):
            ui.row("יש תוספים שלא הצלחנו להפריד ביניהם", "פרטים בהפרדות ואזהרות", icon_name="warning",
                   tone="error", key="conflict", on_click=go_to, args=("supps", "alerts"))

    ui.section_head("התוספים של היום", "הוספה", key="add_supps", on_click=go_to, args=("supps", "list"))
    for part, key, _ in PARTS:  # קבוצות לפי חלק היום (החלטת הצוות 30/12/2026, DESIGN.md 7.1)
        rows = table[parts == part]
        if rows.empty:
            continue
        ui.group_head(part, key)
        for i, d in rows.iterrows():
            name = d["תוסף"]
            state = ("taken" if name in taken else "missed" if name in late
                     else "next" if nxt is not None and name == nxt["תוסף"] else "wait")
            reason = st.session_state.get(f"s_reason_{d['id']}")
            ui.dose_item(str(i), name, d["מתי"] + (f" · {reason}" if reason else ""), d["שעה"], state,
                         chip=until(d.minutes - m_now) if state == "next" else "", on_click=toggle, args=(name,))
    st.caption("לוחצים על העיגול אחרי שלוקחים, ולחיצה נוספת מבטלת. הלוח מתזמן בלבד, ולא אומר כמה לקחת.")


# ================================================================= חלון: התוספים
PAGES = {
    "list": ("הרשימה שלי", "מה לוקחים, ולמה", "checklist"),
    "day": ("הלוח המלא", "כל המנות של היום", "calendar_today"),
    "history": ("היסטוריה", "מה סומן בימים קודמים", "history"),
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
    if page == "history":
        show_history()
        return
    got = ready(rules)
    if got is None:
        return
    table, notes, day = got
    if page == "day":
        nxt, late = status(table, day)
        st.caption("לוחצים על תוסף כדי לסמן שלקחת, ולחיצה נוספת מבטלת.")
        dose_sections(table, day, st.session_state["s_taken"], late, "day")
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


def show_history():
    """הימים הקודמים: עמודה לכל יום בשבוע האחרון, ומתחת מה לא סומן בכל יום. נשמר רק בדפדפן."""
    hist, today = st.session_state.get("s_history", {}), now().date()
    if not hist:
        ui.empty_state("clock", "עדיין אין היסטוריה", "כל יום שבו פותחים את האפליקציה נשמר כאן, עם מה שסומן בו.")
        return

    def counts(d):
        rec = hist.get(d.isoformat(), {"all": [], "taken": []})
        return len(rec["taken"]), len(rec["all"])

    week = [today - timedelta(days=i) for i in range(6, -1, -1)]
    ui.week_chart(sum(counts(d)[0] for d in week), sum(counts(d)[1] for d in week),
                  [("היום" if d == today else DAY_NAMES[d.weekday()].removeprefix("יום "), DAYS_HE[d.weekday()], *counts(d))
                   for d in week])

    def line(iso):
        d, rec = datetime.fromisoformat(iso).date(), hist[iso]
        left = [x for x in rec["all"] if x not in rec["taken"]]
        name = {0: "היום", 1: "אתמול"}.get((today - d).days, f"{DAYS_HE[d.weekday()]}, {d.day} ב{MONTHS_HE[d.month - 1]}")
        note = "הכול סומן" if not left else ("עוד לא סומן: " if d == today else "לא סומן: ") + ", ".join(left)
        return name, len(rec["taken"]), len(rec["all"]), note

    days = sorted(hist, reverse=True)
    ui.history_days([line(d) for d in days if d >= week[0].isoformat()])
    older = [line(d) for d in days if d < week[0].isoformat()]
    if older:
        with st.expander("ימים קודמים"):
            ui.history_days(older)
    st.caption(f"נשמר רק במכשיר הזה, עד {HISTORY_DAYS} ימים. יום שבו האפליקציה לא נפתחה מופיע בלי רישום.")
    with st.popover("מחיקת ההיסטוריה", width="stretch"):
        st.markdown("כל הימים הקודמים יימחקו מהמכשיר, ואי אפשר לשחזר אותם.")
        st.button("למחוק את ההיסטוריה", key="clear_history", width="stretch", on_click=clear_history)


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
        tile = ui.icon_tile(icons.supplement(int(ids[s]), cats[s]), theme.CATEGORY_TONES.get(cats[s], "tint"))
        reason = st.session_state.get(f"s_reason_{ids[s]}")
        rows += (f'<div class="supp">{tile}<div><div class="supp-name">{escape(s)}</div>'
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
    deficiency.setup()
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
        st.warning(day_problem())
    elif workout_problem():
        st.warning(workout_problem())
    else:
        st.button("ללוח שלי", type="primary", width="stretch", on_click=go_to, args=("home",))
    st.markdown("**קצת עליך** (לבדיקה אם ייתכן שחסר לך ויטמין D, ברזל או ויטמין C)")
    deficiency.about_fields()
    st.caption("הלוח, הסימונים, ההיסטוריה וארבע התשובות האלה נשמרים רק במכשיר הזה.")
    st.button("לעבור שוב על שאלות הפתיחה", type="tertiary", key="redo_onboarding", on_click=redo_onboarding)
    st.button("איפוס הלוח והשעות", type="tertiary", icon=":material/restart_alt:", key="reset", on_click=reset)
    with st.expander("על האפליקציה"):
        st.markdown("פרויקט סטודנטים באוניברסיטת אריאל. האפליקציה עוזרת לתזמן תוספים ולא קובעת מינון. "
                    "לפני שמתחילים תוסף, ובמיוחד עם תרופות, הריון או מחלה כרונית, כדאי להתייעץ עם רופא, רוקח או "
                    "דיאטנית.")
