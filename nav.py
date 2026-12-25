"""הניווט: חמשת החלונות בסרגל למטה, תפריט בתוך חלון, וכותרת עם כפתור חזרה."""
import streamlit as st

import icons

TABS = {  # מפתח: (שם, שם האייקון ב-icons.py)
    "home": ("היום", "tab.today"),
    "supps": ("התוספים", "tab.supplements"),
    "vitd": ("ויטמין D", "tab.vitamin_d"),
    "data": ("נתונים", "tab.data"),
    "profile": ("השעות שלי", "tab.settings"),
}


def go_to(tab: str, page: str | None = None):
    st.session_state["tab"], st.session_state["page"] = tab, page
    st.session_state["just"] = None


def title(text: str, sub: str = "", back_to: str | None = None):
    """כותרת של חלון. back_to = החלון שאליו חוזרים."""
    if back_to:
        st.button(TABS[back_to][0], icon=icons.icon("back"), key="back", type="tertiary", on_click=go_to, args=(back_to,))
    st.markdown(f'<div class="win-title">{text}</div>' + (f'<div class="win-sub">{sub}</div>' if sub else ""),
                unsafe_allow_html=True)


def menu(tab: str, items: dict):
    """תפריט: אריח לכל נושא. items = {עמוד: (שם, הסבר קצר, אייקון)}."""
    with st.container(key="menu", horizontal=True):
        for page, (name, desc, icon) in items.items():
            st.button(f"**{name}** {desc}", icon=f":material/{icon}:", key=f"open_{page}", width="stretch",
                      on_click=go_to, args=(tab, page))
