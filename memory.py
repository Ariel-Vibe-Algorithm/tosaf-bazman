"""שמירת הלוח האישי בדפדפן של המשתמש (localStorage), כדי שרענון או סגירה לא ימחקו אותו.

נשמר רק במכשיר עצמו, ושום דבר לא נשלח לשרת לשמירה: התוספים שנבחרו, הסיבות, השעות, הסימונים של היום
והסימונים של הימים הקודמים (s_history, עד HISTORY_DAYS ימים).
גם גיל, מין, גובה ומשקל מ"קצת עליך" (s_age...), בשביל הנורה במסך "היום" (החלטת המשתמש 30/12/2026).
התשובות לטופס של חלון ויטמין D (r_...) לא נשמרות.
"""
import json
from datetime import date, time

import pandas as pd
import streamlit as st

KEY = "tosaf_bazman_v1"
HISTORY_DAYS = 30  # כמה ימים אחורה נשמרים במסך ההיסטוריה
ABOUT_RANGE = {"s_age": (18, 80), "s_height": (120, 220), "s_weight": (35, 250)}  # כמו deficiency.LIMITS
TIMES = ("s_wake", "s_bf", "s_lunch", "s_dinner", "s_sleep", "s_workout")

_browser = st.components.v2.component("tosaf_memory", js="""
export default function({ data, setStateValue }) {
  const { key, save } = data;
  try {
    if (save) localStorage.setItem(key, save);
    else setStateValue("loaded", localStorage.getItem(key) || "{}");
  } catch (e) { if (!save) setStateValue("loaded", "{}"); }  // דפדפן שחוסם שמירה: ממשיכים בלי
}""")


def _pack() -> str:
    s = st.session_state
    keep = {k: v for k, v in s.items() if str(k).startswith("s_")}
    keep = {k: v.strftime("%H:%M") if isinstance(v, time) else v for k, v in keep.items()}
    return json.dumps({**keep, "taken_date": s["taken_date"].isoformat()}, ensure_ascii=False, sort_keys=True)


def clean_history(raw) -> dict:
    """{תאריך: {"all": המנות שתוכננו, "taken": מה שסומן}}. יום לא תקין נזרק, ונשארים רק הימים האחרונים."""
    out = {}
    for day, rec in (raw.items() if isinstance(raw, dict) else ()):
        try:
            date.fromisoformat(day)
            doses = [x for x in rec["all"] if isinstance(x, str)]
            taken = [x for x in rec["taken"] if x in doses]
        except (TypeError, ValueError, KeyError):
            continue
        if doses:
            out[day] = {"all": doses, "taken": taken}
    return dict(sorted(out.items())[-HISTORY_DAYS:])


def unpack(text: str, names: set, reasons: list) -> dict:
    """מה ששמור, אחרי בדיקה. ערך לא תקין (למשל תוסף שהוסר מהטבלה) פשוט לא נטען."""
    try:
        raw = json.loads(text)
        raw = raw if isinstance(raw, dict) else {}
    except ValueError:
        return {}
    out = {}
    for k, v in raw.items():
        try:
            if k in TIMES:
                out[k] = time.fromisoformat(v)
            elif k == "taken_date":
                out[k] = date.fromisoformat(v)
            elif k == "s_chosen":
                out[k] = [x for x in v if x in names]
            elif k == "s_taken":
                out[k] = [x for x in v if isinstance(x, str)]
            elif k == "s_history":
                out[k] = clean_history(v)
            elif k in ABOUT_RANGE:
                lo, hi = ABOUT_RANGE[k]
                if isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi:
                    out[k] = v
            elif k == "s_sex" and v in ("female", "male"):
                out[k] = v
            elif (k == "s_big" and v in ("lunch", "dinner")) or (k in ("s_has_workout", "s_onboarded") and isinstance(v, bool)) \
                    or (k.startswith("s_reason_") and v in reasons):
                out[k] = v
        except (TypeError, ValueError):
            continue
    return out


def started(state) -> bool:
    """האם המשתמש כבר התחיל לענות בביקור הזה (עבר את מסך הפתיחה, דילג עליו או עבר לחלון אחר).
    הזיכרון של הדפדפן מגיע רגע אחרי הטעינה, ובשרת איטי הוא יכול להגיע אחרי שכבר ענו על שאלה."""
    return bool(state.get("ob_step")) or bool(state.get("s_onboarded")) or state.get("tab", "home") != "home"


def remember(rules: pd.DataFrame, reasons: list):
    """קוראים פעם אחת בכל הרצה, לפני כל השדות. בפעם הראשונה טוען, ואחר כך שומר כל שינוי."""
    state = st.session_state

    def load():
        if not state.get("restored"):
            if not started(state):  # רק אם המשתמש עוד לא התחיל לענות. אחרת מה ששמור היה דורס את התשובות
                state.update(unpack(state["memory"].get("loaded") or "{}", set(rules.supplement_he), reasons))
            state["restored"] = True

    with st.container(key="memory_box" if state.get("restored") else "memory_wait"):
        _browser(key="memory", data={"key": KEY, "save": _pack() if state.get("restored") else None},
                 on_loaded_change=load)
