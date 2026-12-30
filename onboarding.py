"""מסכי הפתיחה: בפעם הראשונה שואלים שאלה אחת בכל מסך, ובסוף הלוח מוכן.

מסך פתיחה, ואז: אילו תוספים, קצת עליך (גיל, מין, גובה, משקל, בשביל הנורה), מתי קמים, מתי אוכלים, איזו ארוחה הכי גדולה, מתי ישנים, האם יש אימון, וסיכום.
כל התשובות נשמרות באותם מפתחות של הלוח (s_chosen, s_wake...), כך שאפשר לשנות הכול אחר כך ב"השעות שלי"
וב"התוספים". אחרי הסיכום s_onboarded = True, ומסכי הפתיחה לא חוזרים (נשמר בדפדפן עם שאר הלוח).
"""
from base64 import b64encode
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

import deficiency
import icons
import schedule_view as sv
import ui

STEPS = ["supps", "about", "wake", "meals", "big", "sleep", "workout", "done"]
POPULAR = ["ויטמין D3", "ברזל", "מגנזיום", "סידן", "אומגה 3 (שמן דגים)", "ויטמין B12", "ויטמין C", "מולטי-ויטמין"]
ART = Path(__file__).resolve().parent / "assets" / "app_icon.svg"


def go(step: int):
    st.session_state["ob_step"] = step


def start():
    """מתחילים מלוח ריק, אלא אם כבר יש לוח שמור שבחרו בעצמם."""
    if st.session_state.get("s_chosen") == sv.DEFAULTS["s_chosen"]:
        st.session_state["s_chosen"] = []
    go(1)


def finish(tab: str = "home"):
    st.session_state["s_onboarded"] = True
    st.session_state["ob_step"] = 0
    st.session_state["tab"], st.session_state["page"] = tab, None


def sync_popular():
    s = st.session_state
    s["s_chosen"] = s["ob_pop"] + [x for x in s["s_chosen"] if x not in POPULAR]


def sync_more():
    s = st.session_state
    s["s_chosen"] = [x for x in s["s_chosen"] if x in POPULAR] + s["ob_more"]


def welcome():
    """מסך פתיחה: תצוגה מקדימה של הלוח, משפט אחד, וכפתור."""
    logo = "data:image/svg+xml;base64," + b64encode(ART.read_bytes()).decode()
    preview = (
        '<div class="stage" aria-hidden="true"><div class="blob b1"></div><div class="blob b2"></div><div class="blob b3"></div>'
        f'<div class="mock"><div class="apphead"><div class="brand"><img src="{logo}" alt=""><b>תוסף בזמן</b></div></div>'
        f'<div class="hero sm"><div class="hero-txt"><b class="hero-num">3<small>/4</small></b>'
        f'<span class="hero-cap">נלקחו היום</span></div><div class="hero-ring">{ui.ring(.75, "w", 120, 11)}'
        f'{icons.kit("med.capsule")}</div></div>'
        + "".join(f'<div class="dose mini"><span class="dose-tile">{icons.kit("med.capsule")}</span><div class="dose-txt">'
                  f'<div class="dose-top"><b>{n}</b><time>{t}</time></div><span>{w}</span></div><i class="tick {c}"></i></div>'
                  for n, t, w, c in [("ויטמין D3", "13:00", "עם הארוחה הגדולה", "on"), ("מגנזיום", "22:00", "לפני השינה", "")])
        + "</div></div>")
    st.markdown(preview + '<div class="wtitle" role="heading" aria-level="1">התוספים שלך,<br>בזמן הנכון</div>'
                '<div class="wsub">עונים על כמה שאלות קצרות, והלוח של כל יום נבנה לבד: מה לקחת, מתי, ומה לא לקחת יחד.</div>',
                unsafe_allow_html=True)
    with st.container(key="stepfoot"):
        st.button("בואו נתחיל", key="ob_start", type="primary", width="stretch", on_click=start)
        st.button("דילוג: להציג לוח לדוגמה", key="ob_skip", type="tertiary", width="stretch", on_click=finish)


def show(rules: pd.DataFrame):
    s = st.session_state
    sv.setup()
    step = s.setdefault("ob_step", 0)
    if step == 0:
        welcome()
        return
    name = STEPS[step - 1]
    ui.step_header(step, len(STEPS), name, on_back=go, args=(step - 1,))
    ok = True

    if name == "supps":
        ui.step_title("אילו תוספים לוקחים?", "בוחרים מהנפוצים, או מחפשים בכל 40. אפשר לשנות בכל רגע.")
        s.setdefault("ob_pop", [x for x in s["s_chosen"] if x in POPULAR])
        others = [x for c in sorted(rules.category.unique()) for x in rules[rules.category == c].sort_values("id").supplement_he
                  if x not in POPULAR]
        s.setdefault("ob_more", [x for x in s["s_chosen"] if x in others])
        st.pills("הנפוצים", POPULAR, selection_mode="multi", key="ob_pop", on_change=sync_popular)
        st.multiselect("תוספים נוספים", others, key="ob_more", on_change=sync_more, placeholder="חיפוש תוסף")
        n = len(s["s_chosen"])
        st.caption(f"נבחרו {n} תוספים." if n else "לא לוקחים תוספים? אפשר להמשיך גם בלי, ולהוסיף אחר כך.")

    elif name == "about":
        deficiency.setup()
        ui.step_title("קצת עליך", "כדי לבדוק אם ייתכן שחסר לך ויטמין D, ברזל או ויטמין C. נשמר רק במכשיר הזה. "
                      "אפשר לדלג ולענות אחר כך ב\"השעות שלי\".")
        with st.container(key="timecard"):
            deficiency.about_fields()

    elif name == "wake":
        ui.step_title("מתי קמים בבוקר?", "בשעה הזו מתחיל היום שלך בלוח.")
        with st.container(key="timecard"):
            st.time_input("שעת קימה", key="s_wake", step=900)

    elif name == "meals":
        ui.step_title("מתי אוכלים?", "הרבה תוספים נספגים טוב יותר עם אוכל, ואחרים דווקא על קיבה ריקה.")
        with st.container(key="timecard"):
            st.time_input("ארוחת בוקר", key="s_bf", step=900)
            st.time_input("ארוחת צהריים", key="s_lunch", step=900)
            st.time_input("ארוחת ערב", key="s_dinner", step=900)
        problem = sv.meals_problem()
        ok = problem is None
        if not ok:
            st.warning(problem)

    elif name == "big":
        ui.step_title("איזו ארוחה הכי גדולה?", "הארוחה עם הכי הרבה שומן. ויטמין D, למשל, נספג איתה טוב יותר.")
        ui.choice("הארוחה הגדולה", ["lunch", "dinner"], "s_big", {"lunch": "ארוחת צהריים", "dinner": "ארוחת ערב"},
                  ["time.noon", "time.evening"])

    elif name == "sleep":
        ui.step_title("מתי הולכים לישון?", "תוספים כמו מגנזיום ומלטונין מתוזמנים לפני השינה.")
        with st.container(key="timecard"):
            st.time_input("שעת שינה", key="s_sleep", step=900)
        problem = sv.day_problem()
        ok = problem is None
        if not ok:
            st.warning(problem)

    elif name == "workout":
        ui.step_title("יש אימון היום?", "קריאטין ואבקת חלבון מתוזמנים סביב האימון. אפשר לשנות כל יום.")
        ui.choice("אימון", [False, True], "s_has_workout", {False: "לא היום", True: "כן, יש אימון"}, ["rest", "workout"])
        if s["s_has_workout"]:
            with st.container(key="timecard"):
                st.time_input("מתי האימון נגמר?", key="s_workout", step=900)
            problem = sv.workout_problem()
            ok = problem is None
            if not ok:
                st.warning(problem)

    else:  # done
        summary(rules)
        return

    ui.step_footer("המשך", key=f"ob_next_{name}", disabled=not ok, on_click=go, args=(step + 1,))


def summary(rules: pd.DataFrame):
    """הלוח מוכן: כמה מנות, מתי הראשונה, והמנות של היום בקצרה."""
    s = st.session_state
    day = sv.get_day()
    if day is None:  # לא אמור לקרות (כל שלב בודק את השעות), אבל אם קרה: אומרים מה ומחזירים לשלב הנכון
        problem = sv.day_problem()
        ui.step_title("צריך לתקן שעה אחת", problem)
        step = STEPS.index("meals" if sv.meals_problem() else "sleep") + 1
        ui.step_footer("לתיקון השעה", key="ob_fix_hours", on_click=go, args=(step,))
        return
    if not s["s_chosen"]:
        ui.step_title("השעות שלך שמורות", "לא בחרת תוספים, וזה בסדר. כשיהיה תוסף, מוסיפים אותו ב\"התוספים\" "
                      "והלוח נבנה לבד לפי השעות שלך. בינתיים אפשר לבדוק אם כדאי לבדוק ויטמין D.")
        st.button("להוספת תוספים", key="ob_add_supps", type="tertiary", width="stretch", on_click=go, args=(1,))
        ui.step_footer("לבדיקת ויטמין D", key="ob_finish_vitd", on_click=finish, args=("vitd",))
        return
    table, notes = sv.build_schedule(rules, s["s_chosen"], day)
    errors = [t for lvl, t in notes if lvl == "error"]
    ui.step_title("הלוח שלך מוכן", f"{len(table)} מנות ביום, מ-{table['שעה'].iloc[0]} עד {table['שעה'].iloc[-1]}.")
    rows = "".join(f'<li><time>{h}</time><span>{escape(", ".join(g["תוסף"]))}</span></li>'
                   for h, g in table.groupby("שעה", sort=False))
    st.markdown(f'<div class="plan"><ol>{rows}</ol></div>', unsafe_allow_html=True)
    if errors:
        st.warning("יש תוספים שלא הצלחנו להפריד ביניהם. הפרטים ב\"התוספים\" > \"הפרדות ואזהרות\".")
    st.caption("הלוח מתזמן בלבד, ולא אומר כמה לקחת. כלי לימודי, לא ייעוץ רפואי.")
    ui.step_footer("ללוח שלי", key="ob_finish", on_click=finish)
