"""מסך מערכת העיצוב (מוסתר): כל הטוקנים, סגנונות הטקסט, האייקונים ואבני הבניין, כדי לבדוק אותם בבהיר ובכהה.

נפתח בכתובת ?screen=design-system. לא מופיע בסרגל הלשוניות.
"""
import streamlit as st

import theme
import ui
from icons import ICONS


def show():
    ui.large_title("Design System", "מוסתר · לבדיקה בלבד")

    st.markdown('<div class="ds-h">צבעים</div>', unsafe_allow_html=True)
    sw = "".join(f'<div class="ds-sw"><div><i style="background:{lt}"></i><i style="background:{dk}"></i></div>{name}</div>'
                 for name, (lt, dk) in theme.COLORS.items())
    st.markdown(f'<div class="ds-grid">{sw}</div>', unsafe_allow_html=True)
    st.caption("בכל דוגמה: בהיר משמאל, כהה מימין. הקטגוריות: " +
               ", ".join(f"{c} = {t}" for c, t in theme.CATEGORY_TONES.items()))

    st.markdown('<div class="ds-h">טקסט</div>', unsafe_allow_html=True)
    rows = "".join(f'<div class="ds-type"><span style="font:var(--text-{n})">ויטמין D3 · 2 מתוך 4</span>'
                   f'<small>{n} {s}/{lh} {w}</small></div>' for n, (s, lh, w) in theme.TEXT.items())
    st.markdown(f"<div>{rows}</div>", unsafe_allow_html=True)

    st.markdown('<div class="ds-h">רווחים ופינות</div>', unsafe_allow_html=True)
    st.markdown("".join(f'<div class="ds-space"><i style="width:var(--space-{s})"></i>{s}</div>' for s in theme.SPACE)
                + '<div class="ds-radius">' + "".join(f'<div style="border-radius:var(--radius-{n})" title="{n}"></div>'
                                                      for n in theme.RADIUS) + "</div>", unsafe_allow_html=True)

    st.markdown('<div class="ds-h">אייקונים</div>', unsafe_allow_html=True)
    tones = list(theme.CATEGORY_TONES.values())
    st.markdown('<div class="ds-icons">' + "".join(
        f'<div>{ui.icon_tile(name, tones[i % len(tones)])}{name}</div>' for i, name in enumerate(ICONS)) + "</div>",
        unsafe_allow_html=True)

    st.markdown('<div class="ds-h">אבני בניין</div>', unsafe_allow_html=True)
    with ui.section("ds_rows", "שורות", "שורה עם חץ פותחת משהו. שורה עם עיגול מסמנת שלקחת."):
        ui.row("הרשימה שלי", "מה לוקחים, ולמה", icon_name="list", key="ds_chev")
        ui.row("ויטמין D3", "13:00 · עם הארוחה הגדולה", icon_name="supp.1", tone="systemOrange", trailing="check",
               key="ds_check")
        ui.row("ברזל", "07:00 · לפני ארוחת הבוקר", icon_name="supp.12", tone="systemTeal", trailing="check", checked=True,
               state_label="נלקח", key="ds_checked")
    with ui.section("ds_static", "שורות לקריאה בלבד"):
        st.markdown(ui.static_rows([
            {"title": "קימה", "icon_name": "clock", "tone": "systemIndigo", "value": "07:00"},
            {"title": "ארוחת צהריים", "subtitle": "הארוחה הגדולה", "icon_name": "meal", "tone": "systemOrange",
             "value": "13:00"}]), unsafe_allow_html=True)
    st.markdown('<div class="sec-head">טבעת התקדמות</div>', unsafe_allow_html=True)
    st.markdown('<div style="display:flex;justify-content:space-around">' + ui.progress_ring(0, 4, size="sm")
                + ui.progress_ring(2, 4, size="sm") + ui.progress_ring(4, 4, size="sm") + "</div>", unsafe_allow_html=True)
    st.markdown('<div class="sec-head">כפתורים</div>', unsafe_allow_html=True)
    ui.primary_button("כפתור ראשי", key="ds_primary")
    ui.secondary_button("כפתור משני", key="ds_secondary")
    if ui.secondary_button("פתיחת חלון מלמטה (sheet)", key="ds_sheet"):
        demo_sheet()
    st.markdown('<div class="sec-head">מסך ריק</div>', unsafe_allow_html=True)
    ui.empty_state("empty", "עדיין לא נבחרו תוספים", "בוחרים אותם פעם אחת, והלוח נבנה לבד.", "בחירת תוספים",
                   key="ds_empty")
    st.markdown('<div class="sec-head">רכיבים של Streamlit</div>', unsafe_allow_html=True)
    st.toggle("מתג", value=True, key="ds_toggle")
    st.radio("בחירה", ["צהריים", "ערב"], horizontal=True, key="ds_radio")
    st.segmented_control("נושא", ["הפרדות", "אוכל", "תרופות"], default="הפרדות", key="ds_seg")
    st.time_input("שעה", key="ds_time")
    st.metric("נבדקים", "9,626")


@ui.sheet("הוספת תוסף")
def demo_sheet():
    st.text_input("שם התוסף", key="ds_sheet_name")
    st.toggle("עם אוכל", key="ds_sheet_food")
    ui.primary_button("שמירה", key="ds_sheet_save")
