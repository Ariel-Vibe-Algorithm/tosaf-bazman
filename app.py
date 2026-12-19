"""האפליקציה "תוסף בזמן". הרצה: streamlit run app.py

מבנה המסכים (לפי prototype/avital-prototype.html): סרגל קבוע למטה עם חמישה חלונות.
"היום" הוא המסך הראשי ואין בו גלילה. בחלונות "התוספים" ו"נתונים" יש תפריט, וכל נושא נפתח בחלון נפרד.
- nav.py: הסרגל, התפריטים והכותרות. style.css: העיצוב
- schedule_view.py: היום, התוספים, השעות שלי
- risk_view.py: בדיקת ויטמין D (המודל)
- data_view.py: נתונים ומחקרים
- memory.py: שמירת הלוח האישי בדפדפן
"""
from pathlib import Path

import pandas as pd
import streamlit as st

import data_view
import risk_view
import schedule_view
from memory import remember
from nav import TABS, go_to

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="תוסף בזמן", page_icon=str(ROOT / "assets" / "app_icon.png"), layout="centered")
st.markdown(f"<style>{(ROOT / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


@st.cache_data
def load_rules() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data" / "timing_rules.csv", encoding="utf-8-sig")


# Streamlit מוחק תשובות של שדות שלא מוצגים. ההשמה הזו שומרת אותן במעבר בין חלונות ובין שלבים
for k in [k for k in st.session_state if str(k).startswith(("s_", "r_"))]:
    st.session_state[k] = st.session_state[k]

state = st.session_state
tab, page = state.setdefault("tab", "home"), state.setdefault("page", None)
rules = load_rules()
schedule_view.setup()
remember(rules, schedule_view.REASONS)  # הלוח האישי נשמר בדפדפן

with st.container(key=f"win_{tab}_{page or 'main'}"):
    if tab == "home":
        schedule_view.show_home(rules)
    elif tab == "supps":
        schedule_view.show_supplements(rules, page)
    elif tab == "vitd":
        risk_view.show_risk_view()
    elif tab == "data":
        data_view.show_data(rules, page)
    else:
        schedule_view.show_profile()

with st.container(key="bottom_nav", horizontal=True):
    for key, (label, icon) in TABS.items():
        st.button(label, icon=f":material/{icon}:", key=f"nav_{key}", type="primary" if key == tab else "tertiary",
                  on_click=go_to, args=(key,))
