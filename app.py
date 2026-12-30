"""האפליקציה "תוסף בזמן". הרצה: streamlit run app.py

מבנה המסכים (לפי prototype/avital-prototype.html): סרגל קבוע למטה עם חמישה חלונות.
"היום" הוא המסך הראשי, והמנות בו מקובצות לפי חלק היום. בחלונות "התוספים" ו"נתונים" יש תפריט, וכל נושא נפתח בחלון נפרד.
- nav.py: הסרגל, התפריטים והכותרות. style.css: העיצוב
- schedule_view.py: היום, התוספים, השעות שלי
- risk_view.py: בדיקת ויטמין D (המודל)
- data_view.py: נתונים ומחקרים
- memory.py: שמירת הלוח האישי בדפדפן
- onboarding.py: מסכי הפתיחה (שאלה אחת בכל מסך), בפעם הראשונה בלבד
- deficiency.py: הנורה במסך "היום" (ייתכן שחסר ויטמין D, ברזל או ויטמין C) והדף שלה
- theme.py: הטוקנים של העיצוב (DESIGN.md). icons.py: האייקונים. ui.py: אבני הבניין
- ds_view.py: מסך מערכת העיצוב המוסתר (?screen=design-system)
"""
from pathlib import Path

import pandas as pd
import streamlit as st

import data_view
import deficiency
import onboarding
import risk_view
import schedule_view
import theme
from memory import remember
import icons
from nav import TABS, go_to

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="תוסף בזמן", page_icon=str(ROOT / "assets" / "app_icon.png"), layout="centered")
st.markdown(f"<style>{theme.css()}{(ROOT / 'style.css').read_text(encoding='utf-8')}"
            f"{icons.button_css({**{f'nav_{k}': icon for k, (_, icon) in TABS.items()}, 'ic_pick_first': 'add', 'ic_ds_empty': 'add', 'ic_add_supps': 'add'})}"
            f"{icons.button_css({f'ic_back_{n}': 'back' for n in onboarding.STEPS})}"
            f"[class*='st-key-dose_taken'] button {{--ic: url({icons.uri('check')});}}</style>", unsafe_allow_html=True)


@st.cache_data
def load_rules() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data" / "timing_rules.csv", encoding="utf-8-sig")


# Streamlit מוחק תשובות של שדות שלא מוצגים. ההשמה הזו שומרת אותן במעבר בין חלונות ובין שלבים
for k in [k for k in st.session_state if str(k).startswith(("s_", "r_"))]:
    st.session_state[k] = st.session_state[k]

state = st.session_state
tab, page = state.setdefault("tab", "home"), state.setdefault("page", None)
rules = load_rules()
if st.query_params.get("screen") == "design-system":  # מסך מוסתר לבדיקת העיצוב
    import ds_view
    ds_view.show()
    st.stop()
schedule_view.setup()
schedule_view.record_day(rules)  # לפני השמירה, כדי שהסימון האחרון ייכנס להיסטוריה
remember(rules, schedule_view.REASONS)  # הלוח האישי נשמר בדפדפן

if not state.get("s_onboarded"):  # בפעם הראשונה: מסכי הפתיחה, בלי סרגל הלשוניות
    with st.container(key="win_onboarding"):
        onboarding.show(rules)
    st.stop()

with st.container(key=f"win_{tab}_{page or 'main'}"):
    if tab == "home" and str(page).startswith("def_"):
        deficiency.show_detail(page[4:])
    elif tab == "home":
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
    for key, (label, _) in TABS.items():
        st.button(label, key=f"nav_{key}", type="primary" if key == tab else "tertiary", on_click=go_to, args=(key,))
