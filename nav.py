"""הניווט: חמשת החלונות בסרגל למטה, תפריט בתוך חלון, וכותרת עם כפתור חזרה."""
import streamlit as st

TABS = {  # מפתח: (שם, אייקון)
    "home": ("היום", "home"),
    "supps": ("התוספים", "medication"),
    "vitd": ("ויטמין D", "sunny"),
    "data": ("נתונים", "bar_chart"),
    "profile": ("השעות שלי", "schedule"),
}


# צבע לפי סוג התוסף (הצבעים עצמם ב-style.css, מחלקות c0 עד c6), ואייקון לפי הסוג או לפי התוסף
KINDS = {"ויטמין": (0, "medication"), "מינרל": (1, "diamond"), "חומצות שומן": (2, "water_drop"),
         "מערכת עיכול": (3, "gastroenterology"), "ספורט": (4, "fitness_center"), "צמחי מרפא": (5, "eco"),
         "תוספים נוספים": (6, "science")}
ICONS = {1: "sunny", 12: "bloodtype", 13: "bedtime", 14: "orthopedics", 35: "bedtime"}  # לפי id ב-timing_rules.csv


def look(supp_id: int, category: str) -> tuple[int, str]:
    """(מספר הצבע, שם האייקון) של תוסף."""
    color, icon = KINDS.get(category, (6, "medication"))
    return color, ICONS.get(supp_id, icon)


def go_to(tab: str, page: str | None = None):
    st.session_state["tab"], st.session_state["page"] = tab, page
    st.session_state["just"] = None


def title(text: str, sub: str = "", back_to: str | None = None):
    """כותרת של חלון. back_to = החלון שאליו חוזרים."""
    if back_to:
        st.button("חזרה", icon=":material/arrow_forward:", key="back", type="tertiary", on_click=go_to, args=(back_to,))
    st.markdown(f'<div class="win-title">{text}</div>' + (f'<div class="win-sub">{sub}</div>' if sub else ""),
                unsafe_allow_html=True)


def menu(tab: str, items: dict):
    """תפריט: אריח לכל נושא. items = {עמוד: (שם, הסבר קצר, אייקון)}."""
    with st.container(key="menu", horizontal=True):
        for page, (name, desc, icon) in items.items():
            st.button(f"**{name}** {desc}", icon=f":material/{icon}:", key=f"open_{page}", width="stretch",
                      on_click=go_to, args=(tab, page))
