"""Check the Today groups and the saved history. No browser, a few seconds. From the repo root:
    python scripts/check_history.py
Ends with "כל הבדיקות עברו" or stops at the first failure.
"""
import json
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

logging.getLogger("streamlit").setLevel(logging.ERROR)
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import memory  # noqa: E402
import schedule_view as sv  # noqa: E402

rules = pd.read_csv(ROOT / "data" / "timing_rules.csv", encoding="utf-8-sig")
DAY = {"wake": 420, "bf": 450, "lunch": 780, "dinner": 1170, "sleep": 1380, "big": "lunch", "workout": None}
CHOSEN = ["ויטמין D3", "ברזל", "סידן", "מגנזיום"]


def check(ok: bool, text: str):
    print(("עבר   " if ok else "נכשל  ") + text)
    if not ok:
        sys.exit(1)


def app(**state) -> AppTest:
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    base = {"s_onboarded": True, "restored": True, "s_chosen": CHOSEN, "s_taken": [], "taken_date": date.today()}
    for k, v in {**base, **state}.items():
        at.session_state[k] = v
    return at.run()


def html(at) -> str:
    return " ".join(m.value for m in at.markdown)


# the names in the history must be the names of the schedule, for all 40 supplements
names = rules.supplement_he.tolist()
some = [n for n in names if rules.set_index("supplement_he").id[n] not in (12, 13, 14, 15)]  # fast: fewer combinations
table, _ = sv.build_schedule(rules, some, DAY)
check(sorted(sv.dose_names(rules, some)) == sorted(table["תוסף"]), "שמות המנות בהיסטוריה זהים לשמות בלוח")
check({sv.period(m, DAY) for m in range(420, 1381)} == {p for p, _, _ in sv.PARTS}, "כל שעה שייכת לאחד מארבעת חלקי היום")

at = app()
check(not at.exception, "מסך היום נפתח בלי שגיאה")
check(html(at).count('class="grp') >= 3, "המנות מקובצות לפי חלק היום")
iso = date.today().isoformat()
check(at.session_state["s_history"][iso] == {"all": CHOSEN, "taken": []}, "היום נרשם בהיסטוריה")
at = next(b for b in at.button if b.label == "לקחתי ברזל").click().run()
check(at.session_state["s_history"][iso]["taken"] == ["ברזל"], "סימון נכנס להיסטוריה מיד")
at = next(b for b in at.button if b.label == "ביטול הסימון של ברזל").click().run()
check(at.session_state["s_history"][iso]["taken"] == [], "ביטול סימון מתעדכן בהיסטוריה")

yesterday = date.today() - timedelta(days=1)
old = {yesterday.isoformat(): {"all": CHOSEN, "taken": ["ברזל"]}}
at = app(taken_date=yesterday, s_taken=["ברזל"], s_history=old)
check(at.session_state["s_history"][yesterday.isoformat()] == old[yesterday.isoformat()], "יום חדש לא משנה את אתמול")
check(at.session_state["s_history"][iso]["taken"] == [], "יום חדש מתחיל בלי סימונים")

at = app(tab="supps", page="history", s_history=old)
check(not at.exception and "אתמול" in html(at) and "לא סומן: ויטמין D3, סידן, מגנזיום" in html(at), "מסך ההיסטוריה מציג מה לא סומן")
at = at.button(key="clear_history").click().run()
check(list(at.session_state["s_history"]) == [iso], "מחיקת ההיסטוריה משאירה רק את היום")
at = app(tab="profile", s_history=old)
at = at.button(key="reset").click().run()
check(yesterday.isoformat() in at.session_state["s_history"], "איפוס הלוח לא מוחק את ההיסטוריה")

many = {(date.today() - timedelta(days=i)).isoformat(): {"all": ["א"], "taken": ["א"]} for i in range(45)}
kept = memory.unpack(json.dumps({"s_history": many}), set(names), [])["s_history"]
check(len(kept) == memory.HISTORY_DAYS and iso in kept, f"נשמרים {memory.HISTORY_DAYS} הימים האחרונים")
broken = {"לא תאריך": {"all": ["א"], "taken": []}, iso: {"all": ["א"], "taken": ["ב"]}, "2026-01-01": 5}
check(memory.unpack(json.dumps({"s_history": broken}), set(names), [])["s_history"] == {iso: {"all": ["א"], "taken": []}},
      "רישום פגום לא נטען")

print("\nכל הבדיקות עברו")
